param(
    [Parameter(Mandatory = $true)]
    [string]$Server,

    [string]$User = "ec2-user",

    [string]$KeyPath,

    [string]$RemoteDir = "/home/ec2-user/Backend",

    [string]$ServiceName = "smartir_backend",

    [switch]$SkipRestart
)

$ErrorActionPreference = "Stop"

$sshExe = "C:\Windows\System32\OpenSSH\ssh.exe"
$scpExe = "C:\Windows\System32\OpenSSH\scp.exe"

if (-not (Test-Path $sshExe)) {
    throw "Cannot find ssh executable at: $sshExe"
}

if (-not (Test-Path $scpExe)) {
    throw "Cannot find scp executable at: $scpExe"
}

if ($KeyPath -and -not (Test-Path $KeyPath)) {
    throw "Key file not found: $KeyPath"
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = (Resolve-Path (Join-Path $scriptDir "..\..")).Path

if (-not (Test-Path (Join-Path $backendDir "app.py"))) {
    throw "Invalid backend directory: $backendDir"
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$stagingDir = Join-Path $env:TEMP "smartir_backend_stage_$timestamp"
$archivePath = Join-Path $env:TEMP "smartir_backend_$timestamp.tar.gz"
$remoteArchive = "/tmp/smartir_backend_$timestamp.tar.gz"

$sshArgs = @(
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=NUL"
)
$scpArgs = @(
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=NUL"
)

if ($KeyPath) {
    $sshArgs += @("-i", $KeyPath)
    $scpArgs += @("-i", $KeyPath)
}

try {
    Write-Host "[1/4] Stage backend files..."
    New-Item -ItemType Directory -Path $stagingDir -Force | Out-Null

    $excludeDirs = @("venv", "__pycache__", ".git", ".idea", ".vscode")
    $excludeFiles = @("smartir.db", "*.pyc")
    $robocopyArgs = @(
        $backendDir,
        $stagingDir,
        "/E",
        "/R:1",
        "/W:1",
        "/NFL",
        "/NDL",
        "/NJH",
        "/NJS",
        "/XD"
    ) + $excludeDirs + @("/XF") + $excludeFiles

    & robocopy @robocopyArgs | Out-Null
    if ($LASTEXITCODE -gt 7) {
        throw "robocopy failed with exit code $LASTEXITCODE"
    }

    if (-not (Test-Path (Join-Path $stagingDir "firmware_files"))) {
        Write-Warning "firmware_files directory was not found in staged backend."
    }

    Write-Host "[2/4] Create deploy archive..."
    if (Test-Path $archivePath) {
        Remove-Item -Force $archivePath
    }
    & tar -czf $archivePath -C $stagingDir .
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $archivePath)) {
        throw "Failed to create archive: $archivePath"
    }

    Write-Host "[3/4] Upload archive to EC2..."
    $scpDest = "{0}@{1}:{2}" -f $User, $Server, $remoteArchive
    & $scpExe @scpArgs $archivePath $scpDest
    if ($LASTEXITCODE -ne 0) {
        throw "scp upload failed"
    }

    Write-Host "[4/4] Extract on EC2 and restart service..."
    $remoteCommands = @(
        "set -euo pipefail",
        "mkdir -p '$RemoteDir'",
        "tar -xzf '$remoteArchive' -C '$RemoteDir'",
        "rm -f '$remoteArchive'"
    )

    if (-not $SkipRestart) {
        $remoteCommands += "sudo systemctl restart '$ServiceName'"
        $remoteCommands += "sudo systemctl --no-pager --full status '$ServiceName' | head -n 30"
    }

    $remoteScript = $remoteCommands -join "; "
    & $sshExe @sshArgs ("{0}@{1}" -f $User, $Server) $remoteScript
    if ($LASTEXITCODE -ne 0) {
        throw "remote update command failed"
    }

    Write-Host ""
    Write-Host "Deploy success: backend updated on $Server"
    if ($SkipRestart) {
        Write-Host "Service restart skipped. Run manually: sudo systemctl restart $ServiceName"
    }
}
finally {
    if (Test-Path $stagingDir) {
        Remove-Item -Path $stagingDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path $archivePath) {
        Remove-Item -Path $archivePath -Force -ErrorAction SilentlyContinue
    }
}
