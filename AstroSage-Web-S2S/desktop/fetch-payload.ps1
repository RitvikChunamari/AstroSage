<#
.SYNOPSIS
Installs AstroSage runtime and offline 8B astronomy brain on Windows 10/11 (x64).

Supports three automatic modes in order:
  1. Local ISO payload (_payload\app.zip + _payload\models\blobs\<MODEL_BLOB>)
  2. Local pre-downloaded GitHub assets alongside the installer .exe or in Downloads/Desktop
  3. One-click HTTPS download from GitHub Releases with live progress, retries, and SHA-256 verification
#>
param(
  [Parameter(Mandatory = $true)][string]$InstallDir,
  [Parameter(Mandatory = $true)][string]$ExeDir,
  [Parameter(Mandatory = $true)][string]$ManifestPath,
  [Parameter(Mandatory = $false)][string]$ErrorLogPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# Enable TLS 1.2 + TLS 1.3 for Windows PowerShell 5.1 HTTPS compatibility
try {
  [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12 -bor 12288
} catch {
  [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12
}

$LogDir = Join-Path $env:LOCALAPPDATA "AstroSage"
New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
$InstallLogFile = Join-Path $LogDir "install.log"

function Write-Log([string]$Message) {
  $stamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
  Write-Host $Message
  try {
    Add-Content -LiteralPath $InstallLogFile -Value "[$stamp] $Message" -Encoding UTF8
  } catch {}
}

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

function Invoke-NativeTool([string]$FilePath, [string[]]$ArgumentList, [int]$TimeoutMs = 3600000) {
  # Run native executables via Process API so stderr output never triggers PowerShell 5.1 NativeCommandError.
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $FilePath
  $escaped = foreach ($arg in $ArgumentList) {
    if ($arg -match '[\s"]') {
      '"' + ($arg -replace '(\\*)"', '$1$1\"' -replace '(\\+)$', '$1$1') + '"'
    } else {
      $arg
    }
  }
  $psi.Arguments = ($escaped -join ' ')
  $psi.UseShellExecute = $false
  $psi.CreateNoWindow = $true
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError = $true

  $proc = New-Object System.Diagnostics.Process
  $proc.StartInfo = $psi
  [void]$proc.Start()
  $stdoutTask = $proc.StandardOutput.ReadToEndAsync()
  $stderrTask = $proc.StandardError.ReadToEndAsync()
  if (-not $proc.WaitForExit($TimeoutMs)) {
    try { $proc.Kill() } catch {}
    return @{ ExitCode = -1; StdOut = ""; StdErr = "Timed out waiting for $FilePath" }
  }
  return @{
    ExitCode = $proc.ExitCode
    StdOut   = $stdoutTask.GetAwaiter().GetResult()
    StdErr   = $stderrTask.GetAwaiter().GetResult()
  }
}

function Stop-InstalledProcesses([string]$TargetRoot) {
  $normRoot = (Normalize-Dir $TargetRoot).ToLowerInvariant()
  foreach ($procName in @("AstroSage", "ollama", "llama-server", "python", "pythonw")) {
    try {
      Get-Process -Name $procName -ErrorAction SilentlyContinue | ForEach-Object {
        $pPath = $null
        try { $pPath = $_.Path } catch {}
        if ($procName -eq "AstroSage" -or ($pPath -and $pPath.ToLowerInvariant().StartsWith($normRoot))) {
          Write-Log "Closing running process $($_.Name) (PID $($_.Id))..."
          try { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue } catch {}
        }
      }
    } catch {}
  }
  Start-Sleep -Milliseconds 400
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
    "resources\app.asar",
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
    Write-Log "Extracting AstroSage application and runtime (tar.exe)..."
    $res = Invoke-NativeTool -FilePath $tarCmd.Source -ArgumentList @("-xf", $ZipPath, "-C", $DestDir)
    if ($res.ExitCode -eq 0 -and (Test-Path -LiteralPath (Join-Path $DestDir "AstroSage.exe"))) {
      return
    }
    Write-Log "tar.exe extraction returned $($res.ExitCode); falling back to .NET ZipFile..."
  }

  Write-Log "Extracting AstroSage application and runtime (.NET ZipFile)..."
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $archive = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
  try {
    $fullDest = [System.IO.Path]::GetFullPath($DestDir)
    if (-not $fullDest.EndsWith('\')) {
      $fullDest = "$fullDest\"
    }
    $totalEntries = [Math]::Max(1, $archive.Entries.Count)
    $done = 0
    $lastPct = -10
    foreach ($entry in $archive.Entries) {
      $done++
      $pct = [int][Math]::Floor(($done * 100.0) / $totalEntries)
      if ($pct -ge $lastPct + 20) {
        $lastPct = $pct
        Write-Log "Extracting files: $pct% ($done / $totalEntries)"
      }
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

function Download-WithHttpClient([string]$Url, [string]$DestPath, [string]$Label, [Int64]$ExpectedSize) {
  Add-Type -AssemblyName System.Net.Http
  $handler = New-Object System.Net.Http.HttpClientHandler
  $handler.AllowAutoRedirect = $true
  $client = New-Object System.Net.Http.HttpClient($handler)
  $client.Timeout = [TimeSpan]::FromMinutes(60)
  $client.DefaultRequestHeaders.UserAgent.ParseAdd("AstroSage-Setup/1.0.0")
  try {
    $response = $client.GetAsync($Url, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    if (-not $response.IsSuccessStatusCode) {
      throw "HTTP $([int]$response.StatusCode) ($($response.ReasonPhrase)) for $Url"
    }
    $contentLen = $response.Content.Headers.ContentLength
    $totalBytes = if ($contentLen -and $contentLen -gt 0) { [Int64]$contentLen } elseif ($ExpectedSize -gt 0) { $ExpectedSize } else { 0 }
    $inStream = $response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
    $outStream = [System.IO.File]::Open($DestPath, [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try {
      $buffer = New-Object byte[] (1024 * 1024)
      [Int64]$downloaded = 0
      $lastPct = -10
      while (($read = $inStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
        $outStream.Write($buffer, 0, $read)
        $downloaded += $read
        if ($totalBytes -gt 0) {
          $pct = [int][Math]::Floor(($downloaded * 100.0) / $totalBytes)
          if ($pct -ge $lastPct + 10) {
            $lastPct = $pct
            $dlMb = [Math]::Round($downloaded / 1MB)
            $totMb = [Math]::Round($totalBytes / 1MB)
            Write-Log "$Label - $pct% ($dlMb / $totMb MB)"
          }
        }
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

function Find-LocalVerifiedCandidate([string]$FileName, [string]$ExpectedSha, [Int64]$ExpectedSize, [string]$ExeDirPath) {
  $searchDirs = @($ExeDirPath)
  $downloadsDir = Join-Path $env:USERPROFILE "Downloads"
  $desktopDir = Join-Path $env:USERPROFILE "Desktop"
  foreach ($d in @($downloadsDir, $desktopDir)) {
    if ($d -and (Test-Path -LiteralPath $d) -and ($searchDirs -notcontains $d)) {
      $searchDirs += $d
    }
  }

  $stem = [System.IO.Path]::GetFileNameWithoutExtension($FileName)
  $ext = [System.IO.Path]::GetExtension($FileName)
  foreach ($dir in $searchDirs) {
    $exact = Join-Path $dir $FileName
    $candidates = @()
    if (Test-Path -LiteralPath $exact) { $candidates += (Get-Item -LiteralPath $exact) }
    try {
      $dupes = Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -ne $FileName -and $_.Name.StartsWith($stem, [System.StringComparison]::OrdinalIgnoreCase) -and $_.Extension -ieq $ext
      }
      if ($dupes) { $candidates += $dupes }
    } catch {}

    foreach ($cand in $candidates) {
      if ($ExpectedSize -gt 0 -and $cand.Length -ne $ExpectedSize) {
        continue
      }
      Write-Log "Verifying local $($cand.FullName)..."
      if ((Get-LowerSha256 $cand.FullName) -eq $ExpectedSha) {
        return $cand.FullName
      }
      Write-Log "Local $($cand.Name) checksum mismatch; checking next source..."
    }
  }
  return $null
}

function Resolve-VerifiedAsset(
  [string]$FileName,
  [string]$ExpectedSha256,
  [Int64]$ExpectedSize,
  [string]$ExeDirPath,
  [string]$CacheDirPath,
  [string]$BaseUrl,
  [string]$RepoName,
  [string]$TagName,
  [string]$Label
) {
  $expected = $ExpectedSha256.ToLowerInvariant()
  $localMatch = Find-LocalVerifiedCandidate -FileName $FileName -ExpectedSha $expected -ExpectedSize $ExpectedSize -ExeDirPath $ExeDirPath
  if ($localMatch) {
    Write-Log "Using verified local $FileName."
    return @{ Path = $localMatch; FromCache = $false }
  }

  New-Item -ItemType Directory -Path $CacheDirPath -Force | Out-Null
  $cached = Join-Path $CacheDirPath $FileName
  if (Test-Path -LiteralPath $cached) {
    Write-Log "Checking cached $FileName..."
    if ((Get-LowerSha256 $cached) -eq $expected) {
      Write-Log "Using previously downloaded $FileName."
      return @{ Path = $cached; FromCache = $true }
    }
    Remove-Item -LiteralPath $cached -Force
  }

  $tmpDownload = "$cached.downloading"
  $url = "$($BaseUrl.TrimEnd('/'))/$FileName"
  $downloaded = $false
  $lastError = ""

  for ($attempt = 1; $attempt -le 3 -and -not $downloaded; $attempt++) {
    if (Test-Path -LiteralPath $tmpDownload) {
      Remove-Item -LiteralPath $tmpDownload -Force -ErrorAction SilentlyContinue
    }
    Write-Log "$Label ($FileName, attempt $attempt/3)..."
    try {
      Download-WithHttpClient -Url $url -DestPath $tmpDownload -Label $Label -ExpectedSize $ExpectedSize
      if (Test-Path -LiteralPath $tmpDownload) {
        $downloaded = $true
      }
    } catch {
      $lastError = $_.Exception.Message
      Write-Log "HTTPS client download failed: $lastError"
      if ($attempt -lt 3) {
        Start-Sleep -Seconds (3 * $attempt)
      }
    }
  }

  if (-not $downloaded) {
    $curlCmd = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($curlCmd) {
      Write-Log "Retrying $FileName with curl.exe..."
      $res = Invoke-NativeTool -FilePath $curlCmd.Source -ArgumentList @(
        "-fL", "--retry", "3", "--retry-delay", "3", "--connect-timeout", "30",
        "--silent", "--show-error", "-o", $tmpDownload, $url
      )
      if ($res.ExitCode -eq 0 -and (Test-Path -LiteralPath $tmpDownload)) {
        $downloaded = $true
      } else {
        $lastError = "curl exit $($res.ExitCode): $($res.StdErr.Trim())"
        Write-Log $lastError
        Remove-Item -LiteralPath $tmpDownload -Force -ErrorAction SilentlyContinue
      }
    }
  }

  if (-not $downloaded) {
    $ghCmd = Get-Command gh.exe -ErrorAction SilentlyContinue
    if ($ghCmd) {
      Write-Log "Attempting authenticated GitHub CLI download for $FileName..."
      $res = Invoke-NativeTool -FilePath $ghCmd.Source -ArgumentList @(
        "release", "download", $TagName, "-R", $RepoName, "-p", $FileName, "-O", $tmpDownload, "--clobber"
      )
      if ($res.ExitCode -eq 0 -and (Test-Path -LiteralPath $tmpDownload)) {
        $downloaded = $true
      } else {
        $lastError = "gh exit $($res.ExitCode): $($res.StdErr.Trim())"
        Write-Log $lastError
        Remove-Item -LiteralPath $tmpDownload -Force -ErrorAction SilentlyContinue
      }
    }
  }

  if (-not $downloaded) {
    throw "Could not download $FileName from $url ($lastError). Check your internet connection or firewall, or download the release assets into your Downloads folder and run Setup again."
  }

  Write-Log "Verifying SHA-256 checksum for $FileName..."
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
    try { Set-ItemProperty -LiteralPath $DestPath -Name IsReadOnly -Value $false } catch {}
    Remove-Item -LiteralPath $DestPath -Force
  }
  Move-Item -LiteralPath $tmpDest -Destination $DestPath -Force
}

try {
  Write-Log "=== AstroSage Windows Setup started ==="
  if (-not (Test-Path -LiteralPath $ManifestPath)) {
    throw "Installer manifest missing at $ManifestPath."
  }
  $manifest = Get-Content -LiteralPath $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json

  $InstallRoot = Normalize-Dir $InstallDir
  $ExeRoot = Normalize-Dir $ExeDir
  $ModelBlobName = [string]$manifest.modelBlobName
  $ExpectedModelSha = ([string]$manifest.modelSha256).ToLowerInvariant()
  $ReleaseBaseUrl = [string]$manifest.releaseBaseUrl
  $RepoName = [string]$manifest.repo
  $TagName = [string]$manifest.tag

  $ModelDestBlob = Join-Path $InstallRoot "resources\runtime\models\blobs\$ModelBlobName"
  $ManifestDest = Join-Path $InstallRoot "resources\runtime\models\manifests\registry.ollama.ai\library\astrosage\8b"

  Stop-InstalledProcesses $InstallRoot

  $LocalPayloadZip = Join-Path $ExeRoot "_payload\app.zip"
  $LocalPayloadBlob = Join-Path $ExeRoot "_payload\models\blobs\$ModelBlobName"
  $LocalPayloadModels = Join-Path $ExeRoot "_payload\models"

  if ((Test-Path -LiteralPath $LocalPayloadZip) -and (Test-Path -LiteralPath $LocalPayloadBlob)) {
    Write-Log "Installing from local offline setup media..."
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
      Write-Log "Existing offline astronomy model already verified."
    } else {
      Write-Log "Copying offline astronomy model (~4.6 GB)..."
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
    Write-Log "Downloading and verifying AstroSage components once (~5.7 GB total) so it runs 100% offline afterward..."
    $CacheDir = Join-Path $env:LOCALAPPDATA "AstroSage\SetupCache"
    $NeedModelDownload = $true
    if ((Test-Path -LiteralPath $ModelDestBlob) -and ((Get-LowerSha256 $ModelDestBlob) -eq $ExpectedModelSha)) {
      $NeedModelDownload = $false
    }

    $MinRequiredBytes = if ($NeedModelDownload) { 11GB } else { 4GB }
    Assert-FreeDiskSpace $InstallRoot $MinRequiredBytes

    $appAsset = Resolve-VerifiedAsset `
      -FileName ([string]$manifest.appZip.name) `
      -ExpectedSha256 ([string]$manifest.appZip.sha256) `
      -ExpectedSize ([Int64]$manifest.appZip.size) `
      -ExeDirPath $ExeRoot `
      -CacheDirPath $CacheDir `
      -BaseUrl $ReleaseBaseUrl `
      -RepoName $RepoName `
      -TagName $TagName `
      -Label "[1/4] AstroSage app and voice runtime (~1.1 GB)"

    Expand-ZipClean $appAsset.Path $InstallRoot
    if ($appAsset.FromCache -and (Test-Path -LiteralPath $appAsset.Path)) {
      Remove-Item -LiteralPath $appAsset.Path -Force
    }

    if (-not $NeedModelDownload) {
      Write-Log "Existing offline astronomy model verified; skipping model download."
    } else {
      $partAssets = @()
      $partIdx = 0
      $totalParts = @($manifest.modelParts).Count
      foreach ($mp in $manifest.modelParts) {
        $partIdx++
        $stepNum = $partIdx + 1
        $partAsset = Resolve-VerifiedAsset `
          -FileName ([string]$mp.name) `
          -ExpectedSha256 ([string]$mp.sha256) `
          -ExpectedSize ([Int64]$mp.size) `
          -ExeDirPath $ExeRoot `
          -CacheDirPath $CacheDir `
          -BaseUrl $ReleaseBaseUrl `
          -RepoName $RepoName `
          -TagName $TagName `
          -Label "[$stepNum/$($totalParts + 1)] Offline astronomy model part $partIdx of $totalParts"
        $partAssets += $partAsset
      }

      Write-Log "Assembling offline astronomy model (~4.6 GB)..."
      $partPaths = @($partAssets | ForEach-Object { $_.Path })
      Join-FileParts $partPaths $ModelDestBlob

      Write-Log "Verifying assembled offline astronomy model..."
      if ((Get-LowerSha256 $ModelDestBlob) -ne $ExpectedModelSha) {
        throw "Assembled astronomy model failed SHA-256 verification. Re-run Setup to repair."
      }

      foreach ($partAsset in $partAssets) {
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
  if (-not (Test-Path -LiteralPath (Join-Path $InstallRoot "resources\runtime\python\msvcp140.dll"))) {
    Write-Log "Warning: bundled msvcp140.dll not found alongside python.exe."
  }
  if (-not (Test-Path -LiteralPath $ManifestDest) -or -not (Test-Path -LiteralPath $ModelDestBlob)) {
    throw "Offline astronomy model files are incomplete in $InstallRoot."
  }

  Write-Log "AstroSage files installed and verified cleanly."
  exit 0
} catch {
  $errText = $_.Exception.Message
  Write-Log "ERROR: $errText"
  if ($ErrorLogPath) {
    try {
      Set-Content -LiteralPath $ErrorLogPath -Value $errText -Encoding UTF8
    } catch {}
  }
  exit 1
}
