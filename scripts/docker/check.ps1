Write-Host "--- Performing System Checks ---" -ForegroundColor Cyan

# 1. Check if Docker CLI is installed and in PATH
$dockerCmd = Get-Command "docker" -ErrorAction SilentlyContinue
if (-not $dockerCmd) {
    $defaultDockerPath = "C:\Program Files\Docker\Docker\resources\bin"
    if (Test-Path "$defaultDockerPath\docker.exe") {
        $env:Path += ";$defaultDockerPath"
        Write-Host "Found Docker in default directory. Added to current session PATH." -ForegroundColor Yellow
    } else {
        Write-Error "Docker CLI is not installed or not found in system PATH."
        Write-Warning "Please install Docker Desktop: https://www.docker.com/products/docker-desktop/"
        exit 1
    }
}

# 2. Check if Docker Compose plugin is available
$null = docker compose version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker Compose is not accessible."
    Write-Warning "Please verify your Docker Desktop installation."
    exit 1
}

# 3. Check if Docker Engine / Daemon is actually ready
Write-Host "Checking Docker Engine status..." -ForegroundColor Gray
$null = docker version --format '{{.Server.Version}}' 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker Desktop daemon is not responding."
    Write-Warning "Docker Desktop might be starting up or the Engine is stopped."
    Write-Warning "Ensure Docker Desktop is running in the Windows system tray."
    exit 1
}

Write-Host "System check passed! Docker Engine and Compose are active." -ForegroundColor Green
exit 0