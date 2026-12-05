# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
param (
    [string]$TargetBranch = ""
)
# 1. Pre Checks

# 1-0. Run Pre-flight Checks (Docker & Daemon status)
& .\scripts\checks\docker.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

# 1-1 Stup docker startup
& .\scripts\setup\docker_autostart.ps1
if ($LASTEXITCODE -ne 0) { throw "Setup docker autostart failed."}


# 1-2. Run Pre-flight Checks (Docker & Daemon status)
& .\scripts\checks\ports.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

# 2. Setup System

# 2-0 Sync Repository with Origin
& .\scripts\setup\git_sync.ps1 -TargetBranch $TargetBranch
if ($LASTEXITCODE -ne 0) { throw "Repository synchronization failed."}

# 2-1 Validate or create .env
& .\scripts\setup\env.ps1
if ($LASTEXITCODE -ne 0) { throw "Environment setup failed."}

# 2-2. Setup Hosts File (airpart.local)
& .\scripts\setup\hosts.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

docker tag ghcr.io/airpart/airpart-backend:latest ghcr.io/airpart/airpart-backend:rollback 2>$null
docker tag ghcr.io/airpart/airpart-frontend:latest ghcr.io/airpart/airpart-frontend:rollback 2>$null

# 2-3 Backup from postgres
& .\scripts\setup\backup.ps1 -Action backup
if ($LASTEXITCODE -ne 0) {
    Write-Error "Backup failed. Aborting deployment safely."
    exit 1
}

# Main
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


