<#
.SYNOPSIS
Zero-SmartScreen one-command installer for AstroSage on Windows 10/11 (x64).
Run in PowerShell:
  irm https://raw.githubusercontent.com/RitvikChunamari/AstroSage/main/install-windows.ps1 | iex
#>
$ErrorActionPreference = "Stop"
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12

$Repo = if ($env:ASTROSAGE_REPO) { $env:ASTROSAGE_REPO } else { "RitvikChunamari/AstroSage" }
$Tag = if ($env:ASTROSAGE_TAG) { $env:ASTROSAGE_TAG } else { "v1.0.0" }
$BaseUrl = if ($env:ASTROSAGE_RELEASE_URL) { $env:ASTROSAGE_RELEASE_URL.TrimEnd('/') } else { "https://github.com/$Repo/releases/download/$Tag" }
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\AstroSage"
$CacheDir = Join-Path $env:LOCALAPPDATA "AstroSage\SetupCache"
$ModelBlobName = "sha256-4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"

Write-Host "============================================================"
Write-Host "  AstroSage One-Command Installer for Windows (x64)"
Write-Host "============================================================"
Write-Host "Install target: $InstallRoot"

New-Item -ItemType Directory -Path $CacheDir -Force | Out-Null

# Download to file first so PowerShell 5.1 never returns byte[] for application/octet-stream assets.
$sumsPath = Join-Path $CacheDir "SHA256SUMS-Windows-x64.txt"
Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/SHA256SUMS-Windows-x64.txt" -OutFile $sumsPath
$sumsText = Get-Content -LiteralPath $sumsPath -Raw -Encoding UTF8

$hashes = @{}
foreach ($line in ($sumsText -split "`r?`n")) {
  if ($line -match '^\s*([0-9a-fA-F]{64})\s+(.+?)\s*$') {
    $hashes[$matches[2].Trim()] = $matches[1].ToLowerInvariant()
  }
}

$requiredNames = @("astrosage-win64-app.zip", "astrosage-llm-8b.part-00", "astrosage-llm-8b.part-01", "astrosage-llm-8b.part-02", $ModelBlobName)
foreach ($req in $requiredNames) {
  if (-not $hashes.ContainsKey($req)) {
    throw "Missing checksum for $req in SHA256SUMS-Windows-x64.txt"
  }
}

$manifestObj = @{
  appName        = "AstroSage"
  version        = "1.0.0"
  releaseBaseUrl = $BaseUrl
  repo           = $Repo
  tag            = $Tag
  appZip         = @{ name = "astrosage-win64-app.zip"; sha256 = $hashes["astrosage-win64-app.zip"]; size = 0 }
  modelBlobName  = $ModelBlobName
  modelSha256    = $hashes[$ModelBlobName]
  modelSize      = 4920734880
  modelParts     = @(
    @{ name = "astrosage-llm-8b.part-00"; sha256 = $hashes["astrosage-llm-8b.part-00"]; size = 0 },
    @{ name = "astrosage-llm-8b.part-01"; sha256 = $hashes["astrosage-llm-8b.part-01"]; size = 0 },
    @{ name = "astrosage-llm-8b.part-02"; sha256 = $hashes["astrosage-llm-8b.part-02"]; size = 0 }
  )
}

$manifestPath = Join-Path $CacheDir "windows-manifest.json"
$manifestObj | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $manifestPath -Encoding UTF8

$fetchScriptPath = Join-Path $CacheDir "fetch-payload.ps1"
Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/$Repo/main/AstroSage-Web-S2S/desktop/fetch-payload.ps1" -OutFile $fetchScriptPath

& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $fetchScriptPath `
  -InstallDir $InstallRoot `
  -ExeDir (Join-Path $env:USERPROFILE "Downloads") `
  -ManifestPath $manifestPath
if ($LASTEXITCODE -ne 0) {
  throw "AstroSage Windows installation failed (exit $LASTEXITCODE). Check $env:LOCALAPPDATA\AstroSage\install.log"
}

$wsh = New-Object -ComObject WScript.Shell
$appExe = Join-Path $InstallRoot "AstroSage.exe"
$desktopLnk = $wsh.CreateShortcut((Join-Path ([Environment]::GetFolderPath("Desktop")) "AstroSage.lnk"))
$desktopLnk.TargetPath = $appExe
$desktopLnk.WorkingDirectory = $InstallRoot
$desktopLnk.IconLocation = "$appExe,0"
$desktopLnk.Save()

$startDir = Join-Path ([Environment]::GetFolderPath("Programs")) "AstroSage"
New-Item -ItemType Directory -Path $startDir -Force | Out-Null
$startLnk = $wsh.CreateShortcut((Join-Path $startDir "AstroSage.lnk"))
$startLnk.TargetPath = $appExe
$startLnk.WorkingDirectory = $InstallRoot
$startLnk.IconLocation = "$appExe,0"
$startLnk.Save()

Remove-Item -LiteralPath $sumsPath, $manifestPath, $fetchScriptPath -Force -ErrorAction SilentlyContinue
Write-Host ""
Write-Host "AstroSage installed cleanly into $InstallRoot!"
Write-Host "Launching AstroSage..."
Start-Process -FilePath $appExe -WorkingDirectory $InstallRoot
