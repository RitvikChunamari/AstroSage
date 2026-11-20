<#
.SYNOPSIS
Installs AstroSage runtime and offline 8B astronomy brain on Windows 10/11 (x64).

Supports three automatic modes in order:
  1. Local ISO payload (_payload\app.zip + _payload\models\blobs\<MODEL_BLOB>)
  2. Local pre-downloaded GitHub assets alongside the installer .exe
  3. One-click HTTPS download from GitHub Releases with SHA-256 verification
#>
param(
  [Parameter(Mandatory = $true)][string]$InstallDir,
  [Parameter(Mandatory = $true)][string]$ExeDir,
  [Parameter(Mandatory = $true)][string]$ReleaseBaseUrl,
  [Parameter(Mandatory = $true)][string]$AppZipSha256,
  [Parameter(Mandatory = $true)][string]$Part0Sha256,
  [Parameter(Mandatory = $true)][string]$Part1Sha256,
  [Parameter(Mandatory = $true)][string]$Part2Sha256,
  [Parameter(Mandatory = $true)][string]$ModelBlobName,
  [Parameter(Mandatory = $true)][string]$ModelSha256
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Normalize-Dir([string]$PathValue) {
  $trimmed = $PathValue.Trim()
  if ($trimmed -match '^[A-Za-z]:$') {
    return "$trimmed\"
  }
  return $trimmed.TrimEnd('\', '/')
}

function Get-LowerSha256([string]$FilePath) {
  return (Get-FileHash -LiteralPath $FilePath -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Assert-FreeDiskSpace([string]$TargetPath, [Int64]$MinBytes) {
  $root = [System.IO.Path]::GetPathRoot([System.IO.Path]::GetFullPath($TargetPath))
  $drive = [System.IO.DriveInfo]::new($root)
  if ($drive.AvailableFreeSpace -lt $MinBytes) {
    $needGb = [Math]::Ceiling($MinBytes / 1GB)
    $freeGb = [Math]::Round($drive.AvailableFreeSpace / 1GB, 1)
    throw "Not enough free disk space on drive $root ($freeGb GB free, at least $needGb GB required). Free up space and run Setup again."
  }
}

function Expand-ZipClean([string]$ZipPath, [string]$DestDir) {
  New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
  $cleanTargets = @(
    "AstroSage.exe",
    "chrome_100_percent.pak",
    "chrome_200_percent.pak",
    "resources.pak",
    "snapshot_blob.bin",
    "v8_context_snapshot.bin",
    "icudtl.dat",
    "ffmpeg.dll",
    "libEGL.dll",
    "libGLESv2.dll",
    "vk_swiftshader.dll",
    "vulkan-1.dll",
    "d3dcompiler_47.dll",
    "locales",
    "resources\app",
    "resources\runtime\backend",
    "resources\runtime\frontend",
    "resources\runtime\python",
    "resources\runtime\ollama",
    "resources\runtime\whisper",
    "resources\runtime\notices"
  )
  foreach ($rel in $cleanTargets) {
    $candidate = Join-Path $DestDir $rel
    if (Test-Path -LiteralPath $candidate) {
      Remove-Item -LiteralPath $candidate -Recurse -Force
    }
  }

  $tarCmd = Get-Command tar.exe -ErrorAction SilentlyContinue
  if ($tarCmd) {
    Write-Host "Extracting AstroSage application and runtime..."
    & $tarCmd.Source -xf $ZipPath -C $DestDir
    if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath (Join-Path $DestDir "AstroSage.exe"))) {
      return
    }
    Write-Host "tar.exe extraction returned $LASTEXITCODE; falling back to .NET ZipFile..."
  }

  Write-Host "Extracting AstroSage application and runtime (.NET)..."
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $archive = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
  try {
    $fullDest = [System.IO.Path]::GetFullPath($DestDir)
    if (-not $fullDest.EndsWith('\')) {
      $fullDest = "$fullDest\"
    }
    foreach ($entry in $archive.Entries) {
      $relName = $entry.FullName.Replace('/', '\')
      if ([string]::IsNullOrEmpty($relName) -or $relName.EndsWith('\')) {
        continue
      }
      $targetPath = [System.IO.Path]::GetFullPath((Join-Path $fullDest $relName))
      if (-not $targetPath.StartsWith($fullDest, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Unsafe archive entry path: $($entry.FullName)"
      }
      $parentDir = [System.IO.Path]::GetDirectoryName($targetPath)
      if (-not (Test-Path -LiteralPath $parentDir)) {
        New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
      }
      [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $targetPath, $true)
    }
  } finally {
    $archive.Dispose()
  }
}

function Download-WithHttpClient([string]$Url, [string]$DestPath) {
  Add-Type -AssemblyName System.Net.Http
  [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12
  $handler = New-Object System.Net.Http.HttpClientHandler
  $handler.AllowAutoRedirect = $true
  $client = New-Object System.Net.Http.HttpClient($handler)
  $client.Timeout = [TimeSpan]::FromMinutes(60)
  try {
    $response = $client.GetAsync($Url, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    $null = $response.EnsureSuccessStatusCode()
    $inStream = $response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
    $outStream = [System.IO.File]::Open($DestPath, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try {
      $buffer = New-Object byte[] (1024 * 1024)
      while (($read = $inStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
        $outStream.Write($buffer, 0, $read)
      }
    } finally {
      $outStream.Dispose()
      $inStream.Dispose()
    }
  } finally {
    $client.Dispose()
    $handler.Dispose()
  }
}

function Resolve-VerifiedAsset(
  [string]$FileName,
  [string]$ExpectedSha256,
  [string]$ExeDirPath,
  [string]$CacheDirPath,
  [string]$BaseUrl,
  [string]$Label
) {
  $expected = $ExpectedSha256.ToLowerInvariant()
  $localCandidates = @((Join-Path $ExeDirPath $FileName))
  $downloadsDir = Join-Path $env:USERPROFILE "Downloads"
  if (Test-Path -LiteralPath $downloadsDir) {
    $localCandidates += (Join-Path $downloadsDir $FileName)
  }
  foreach ($candidate in $localCandidates) {
    if (Test-Path -LiteralPath $candidate) {
      Write-Host "Verifying local $FileName..."
      if ((Get-LowerSha256 $candidate) -eq $expected) {
        return @{ Path = $candidate; FromCache = $false }
      }
      Write-Host "Local $candidate checksum mismatch; checking next source..."
    }
  }

  New-Item -ItemType Directory -Path $CacheDirPath -Force | Out-Null
  $cached = Join-Path $CacheDirPath $FileName
  if (Test-Path -LiteralPath $cached) {
    Write-Host "Checking cached $FileName..."
    if ((Get-LowerSha256 $cached) -eq $expected) {
      Write-Host "Using previously downloaded $FileName."
      return @{ Path = $cached; FromCache = $true }
    }
    Remove-Item -LiteralPath $cached -Force
  }

  $tmpDownload = "$cached.downloading"
  if (Test-Path -LiteralPath $tmpDownload) {
    Remove-Item -LiteralPath $tmpDownload -Force
  }

  $url = "$($BaseUrl.TrimEnd('/'))/$FileName"
  Write-Host "$Label ($FileName)..."
  $curlCmd = Get-Command curl.exe -ErrorAction SilentlyContinue
  $downloaded = $false
  if ($curlCmd) {
    & $curlCmd.Source -fL --retry 3 --retry-delay 3 --connect-timeout 30 --silent --show-error -o $tmpDownload $url
    if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $tmpDownload)) {
      $downloaded = $true
    } else {
      Write-Host "Direct download unavailable (curl exit $LASTEXITCODE); retrying with .NET HTTPS client..."
      if (Test-Path -LiteralPath $tmpDownload) {
        Remove-Item -LiteralPath $tmpDownload -Force
      }
    }
  }

  if (-not $downloaded) {
    try {
      Download-WithHttpClient $url $tmpDownload
      $downloaded = $true
    } catch {
      $ghCmd = Get-Command gh.exe -ErrorAction SilentlyContinue
      if ($ghCmd) {
        Write-Host "Attempting authenticated GitHub CLI release download for $FileName..."
        & $ghCmd.Source release download v1.0.0 -R RitvikChunamari/AstroSage -p $FileName -O $tmpDownload --clobber
        if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $tmpDownload)) {
          $downloaded = $true
        }
      }
      if (-not $downloaded) {
        throw "Could not download $FileName from $url. If the GitHub repository is Private, sign into GitHub in your browser, download astrosage-win64-app.zip and astrosage-llm-8b.part-00..02 from the v1.0.0 release page into the same folder as Install-AstroSage-Windows-x64.exe (or your Downloads folder), and run Setup again. ($($_.Exception.Message))"
      }
    }
  }

  Write-Host "Verifying SHA-256 checksum for $FileName..."
  $actual = Get-LowerSha256 $tmpDownload
  if ($actual -ne $expected) {
    Remove-Item -LiteralPath $tmpDownload -Force -ErrorAction SilentlyContinue
    throw "Download verification failed for $FileName (expected $expected, got $actual). Please check your network and re-run Setup."
  }
  Move-Item -LiteralPath $tmpDownload -Destination $cached -Force
  return @{ Path = $cached; FromCache = $true }
}

function Join-FileParts([string[]]$PartPaths, [string]$DestPath) {
  $parentDir = [System.IO.Path]::GetDirectoryName($DestPath)
  if (-not (Test-Path -LiteralPath $parentDir)) {
    New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
  }
  $tmpDest = "$DestPath.assembling"
  if (Test-Path -LiteralPath $tmpDest) {
    Remove-Item -LiteralPath $tmpDest -Force
  }
  $buffer = New-Object byte[] (4 * 1024 * 1024)
  $outStream = [System.IO.File]::Open($tmpDest, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try {
    foreach ($part in $PartPaths) {
      $inStream = [System.IO.File]::OpenRead($part)
      try {
        while (($read = $inStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
          $outStream.Write($buffer, 0, $read)
        }
      } finally {
        $inStream.Dispose()
      }
    }
  } finally {
    $outStream.Dispose()
  }
  if (Test-Path -LiteralPath $DestPath) {
    Remove-Item -LiteralPath $DestPath -Force
  }
  Move-Item -LiteralPath $tmpDest -Destination $DestPath -Force
}

$InstallRoot = Normalize-Dir $InstallDir
$ExeRoot = Normalize-Dir $ExeDir
$ModelDestBlob = Join-Path $InstallRoot "resources\runtime\models\blobs\$ModelBlobName"
$ManifestDest = Join-Path $InstallRoot "resources\runtime\models\manifests\registry.ollama.ai\library\astrosage\8b"
$ExpectedModelSha = $ModelSha256.ToLowerInvariant()

$LocalPayloadZip = Join-Path $ExeRoot "_payload\app.zip"
$LocalPayloadBlob = Join-Path $ExeRoot "_payload\models\blobs\$ModelBlobName"
$LocalPayloadModels = Join-Path $ExeRoot "_payload\models"

if ((Test-Path -LiteralPath $LocalPayloadZip) -and (Test-Path -LiteralPath $LocalPayloadBlob)) {
  Write-Host "Installing from local offline setup media..."
  Assert-FreeDiskSpace $InstallRoot (7GB)
  Expand-ZipClean $LocalPayloadZip $InstallRoot
  if (-not (Test-Path -LiteralPath $ManifestDest)) {
    $localManifest = Join-Path $LocalPayloadModels "manifests\registry.ollama.ai\library\astrosage\8b"
    if (Test-Path -LiteralPath $localManifest) {
      New-Item -ItemType Directory -Path ([System.IO.Path]::GetDirectoryName($ManifestDest)) -Force | Out-Null
      Copy-Item -LiteralPath $localManifest -Destination $ManifestDest -Force
    }
  }
  if ((Test-Path -LiteralPath $ModelDestBlob) -and ((Get-LowerSha256 $ModelDestBlob) -eq $ExpectedModelSha)) {
    Write-Host "Existing offline astronomy model already verified."
  } else {
    Write-Host "Copying offline astronomy model (~4.6 GB)..."
    New-Item -ItemType Directory -Path ([System.IO.Path]::GetDirectoryName($ModelDestBlob)) -Force | Out-Null
    if (Test-Path -LiteralPath $ModelDestBlob) {
      try { Set-ItemProperty -LiteralPath $ModelDestBlob -Name IsReadOnly -Value $false } catch {}
    }
    Copy-Item -LiteralPath $LocalPayloadBlob -Destination $ModelDestBlob -Force
    try { Set-ItemProperty -LiteralPath $ModelDestBlob -Name IsReadOnly -Value $false } catch {}
    if ((Get-LowerSha256 $ModelDestBlob) -ne $ExpectedModelSha) {
      throw "Copied offline astronomy model failed integrity verification."
    }
  }
} else {
  Write-Host "Downloading and verifying AstroSage components once (~5.7 GB total) so it runs 100% offline afterward..."
  $CacheDir = Join-Path $env:LOCALAPPDATA "AstroSage\SetupCache"
  $NeedModelDownload = $true
  if ((Test-Path -LiteralPath $ModelDestBlob) -and ((Get-LowerSha256 $ModelDestBlob) -eq $ExpectedModelSha)) {
    $NeedModelDownload = $false
  }

  $MinRequiredBytes = if ($NeedModelDownload) { 12GB } else { 4GB }
  Assert-FreeDiskSpace $InstallRoot $MinRequiredBytes

  $appAsset = Resolve-VerifiedAsset `
    -FileName "astrosage-win64-app.zip" `
    -ExpectedSha256 $AppZipSha256 `
    -ExeDirPath $ExeRoot `
    -CacheDirPath $CacheDir `
    -BaseUrl $ReleaseBaseUrl `
    -Label "[1/4] Downloading AstroSage app and voice runtime (~1.1 GB)"

  Expand-ZipClean $appAsset.Path $InstallRoot
  if ($appAsset.FromCache -and (Test-Path -LiteralPath $appAsset.Path)) {
    Remove-Item -LiteralPath $appAsset.Path -Force
  }

  if (-not $NeedModelDownload) {
    Write-Host "Existing offline astronomy model verified; skipping model download."
  } else {
    $p0 = Resolve-VerifiedAsset `
      -FileName "astrosage-llm-8b.part-00" `
      -ExpectedSha256 $Part0Sha256 `
      -ExeDirPath $ExeRoot `
      -CacheDirPath $CacheDir `
      -BaseUrl $ReleaseBaseUrl `
      -Label "[2/4] Downloading offline astronomy model part 1 of 3 (~1.7 GB)"

    $p1 = Resolve-VerifiedAsset `
      -FileName "astrosage-llm-8b.part-01" `
      -ExpectedSha256 $Part1Sha256 `
      -ExeDirPath $ExeRoot `
      -CacheDirPath $CacheDir `
      -BaseUrl $ReleaseBaseUrl `
      -Label "[3/4] Downloading offline astronomy model part 2 of 3 (~1.7 GB)"

    $p2 = Resolve-VerifiedAsset `
      -FileName "astrosage-llm-8b.part-02" `
      -ExpectedSha256 $Part2Sha256 `
      -ExeDirPath $ExeRoot `
      -CacheDirPath $CacheDir `
      -BaseUrl $ReleaseBaseUrl `
      -Label "[4/4] Downloading offline astronomy model part 3 of 3 (~1.2 GB)"

    Write-Host "Assembling offline astronomy model..."
    Join-FileParts @($p0.Path, $p1.Path, $p2.Path) $ModelDestBlob

    Write-Host "Verifying assembled offline astronomy model..."
    if ((Get-LowerSha256 $ModelDestBlob) -ne $ExpectedModelSha) {
      throw "Assembled astronomy model failed SHA-256 verification. Re-run Setup to repair."
    }

    foreach ($partAsset in @($p0, $p1, $p2)) {
      if ($partAsset.FromCache -and (Test-Path -LiteralPath $partAsset.Path)) {
        Remove-Item -LiteralPath $partAsset.Path -Force
      }
    }
  }

  if ((Test-Path -LiteralPath $CacheDir) -and (@(Get-ChildItem -LiteralPath $CacheDir -Force).Count -eq 0)) {
    Remove-Item -LiteralPath $CacheDir -Force
  }
}

if (-not (Test-Path -LiteralPath (Join-Path $InstallRoot "AstroSage.exe"))) {
  throw "AstroSage.exe was not found in $InstallRoot after extraction."
}
if (-not (Test-Path -LiteralPath $ManifestDest) -or -not (Test-Path -LiteralPath $ModelDestBlob)) {
  throw "Offline astronomy model files are incomplete in $InstallRoot."
}

Write-Host "AstroSage files installed and verified cleanly."
