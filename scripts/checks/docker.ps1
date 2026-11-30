Write-Host "--- Performing System Checks ---" -ForegroundColor Cyan

# 1. Check if Docker CLI is installed and in PATH
$dockerCmd = Get-Command "docker" -ErrorAction SilentlyContinue
if (-not $dockerCmd) {
    # Check default installation path on Windows just in case PATH is not refreshed
    $defaultDockerPath = "C:\Program Files\Docker\Docker\resources\bin"
    if (Test-Path "$defaultDockerPath\docker.exe") {
        $env:Path += ";$defaultDockerPath"
        Write-Host "Found Docker in default directory. Added to current session PATH." -ForegroundColor Yellow
    } else {
        Write-Error "Docker CLI is not installed or not found in system PATH."
        Write-Warning "Please install Docker Desktop: https://www.docker.com/products/docker-desktop/"
        Exit 1
    }
}

# 2. Check if Docker Compose plugin is available
$composeCheck = docker compose version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker Compose is not accessible."
    Write-Warning "Please verify your Docker Desktop installation."
    Exit 1
}

# 3. Check if Docker Engine / Daemon is actually ready (communicating with WSL2 / Engine)
Write-Host "Checking Docker Engine status..." -ForegroundColor Gray
$null = docker version --format '{{.Server.Version}}' 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Error "Docker Desktop daemon is not responding."
    Write-Warning "Docker Desktop might be starting up or the Engine is stopped."
    Write-Warning "Please check Docker Desktop icon in the system tray and ensure it says 'Docker Desktop is running'."
    Exit 1
}

Write-Host "System check passed! Docker Engine and Compose are active." -ForegroundColor Green
Exit 0