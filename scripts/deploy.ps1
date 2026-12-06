param (
    [string]$TargetBranch = ""
)

$ErrorActionPreference = "stop"

# 1. Pre Checks

# 1-0 Run Pre-flight Checks (Docker & Daemon status)
& .\scripts\checks\docker.ps1
if (-not $? -or $LASTEXITCODE -ne 0) { exit 1 }

# 1-1 Configure Docker Desktop Autostart
& .\scripts\setup\docker_autostart.ps1
if (-not $?) { throw "Setup Docker Desktop autostart failed."}

# 1-2 Run Network Port Availaility Checks
& .\scripts\checks\ports.ps1
if (-not $? -or $LASTEXITCODE -ne 0) { exit 1 }

# 2. Setup System

# 2-0 Sync Repository with Origin
& .\scripts\setup\git_sync.ps1 -TargetBranch $TargetBranch
if (-not $?) { throw "Repository synchronization failed."}

# 2-1 Validate or Create Environment (.env)
& .\scripts\setup\env.ps1
if (-not $?) { throw "Environment setup failed."}

# 2-2. Setup Local Hosts File (airpart.local)
& .\scripts\setup\hosts.ps1
if (-not $? -or $LASTEXITCODE -ne 0) { exit 1 }

# 3. Backup

# 3-0 Create Rollback Tags for Existing Docker Images
docker tag ghcr.io/airpart/airpart-backend:latest ghcr.io/airpart/airpart-backend:rollback 2>$null
docker tag ghcr.io/airpart/airpart-frontend:latest ghcr.io/airpart/airpart-frontend:rollback 2>$null

# 3-1 Pre-Deployment Database Backup
& .\scripts\setup\backup.ps1 -Action backup
if (-not $? -or $LASTEXITCODE -ne 0) {
    Write-Error "Database Backup failed. Aborting deployment safely."
    exit 1
}

# 4. Main Deployment Flow & Verification
try {
    Write-Host "Starting Docker containers..." -ForegroundColor Cyan
    docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw "Docker compose failed to build or start." }

    Write-Host "Running collectstatic..." -ForegroundColor Cyan
    docker compose exec backend python manage.py collectstatic --no-input
    if ($LASTEXITCODE -ne 0) { throw "Collectstatic failed." }

    Start-Sleep -Seconds 3
    $backendStatus = docker inspect -f '{{.State.Running}}' airpart-backend
    if ($backendStatus -ne "true") { throw "Backend container crashed after startup." }

    & .\scripts\checks\health.ps1
    if ($LASTEXITCODE -ne 0) { throw "Post-deployment health checks failed." }

    Write-Host "Deployment completed successfuly! Access the app at http://airpart.local" -ForegroundColor Cyan
    Start-Process "http://airpart.local"
}
catch {
    Write-Host "`n[CRITICAL ERROR] Deployment failed: $_" -ForegroundColor Red
    Write-Host "Initiating automatic rollback to previous state..." -ForegroundColor Yellow

    docker tag ghcr.io/airpart/airpart-backend:rollback ghcr.io/airpart/airpart-backend:latest 2>$null
    docker tag ghcr.io/airpart/airpart-frontend:rollback ghcr.io/airpart/airpart-frontend:latest 2>$null
    docker compose up -d --no-build

    & .\scripts\setup\backup.ps1 -Action rollback

    Write-Host "Rollback completed. System restored to previous working version." -ForegroundColor Cyan
    exit 1
}


