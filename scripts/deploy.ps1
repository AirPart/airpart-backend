param (
    [string]$TargetBranch = ""
)

$ErrorActionPreference = "Stop"

# Load Shared Runner Library
. "$PSScriptRoot\lib\runner.ps1"

# 1. Pre-flight & System Checks
Invoke-DeployStep -Description "Check Docker Engine & Compose" -Action {
    & "$PSScriptRoot\docker\check.ps1"
}

Invoke-DeployStep -Description "Configure Docker Desktop Autostart" -ContinueOnError -Action {
    & "$PSScriptRoot\docker\autostart.ps1"
}

Invoke-DeployStep -Description "Check Network Port Availability" -Action {
    & "$PSScriptRoot\checks\ports.ps1"
}

# 2. Environment & Repository Setup
Invoke-DeployStep -Description "Sync Git Repository" -Action {
    & "$PSScriptRoot\setup\git_sync.ps1" -TargetBranch $TargetBranch
}

Invoke-DeployStep -Description "Validate Environment Configuration" -Action {
    & "$PSScriptRoot\setup\env.ps1"
}

Invoke-DeployStep -Description "Configure Hosts File (airpart.local)" -Action {
    & "$PSScriptRoot\setup\hosts.ps1"
}

# 3. Pre-Deployment Backup & Rollback Prep
Invoke-DeployStep -Description "Tag Existing Images for Rollback" -ContinueOnError -Action {
    docker tag ghcr.io/airpart/airpart-backend:latest ghcr.io/airpart/airpart-backend:rollback 2>$null
    docker tag ghcr.io/airpart/airpart-frontend:latest ghcr.io/airpart/airpart-frontend:rollback 2>$null
}

Invoke-DeployStep -Description "Perform Database Backup" -Action {
    & "$PSScriptRoot\setup\backup.ps1" -Action backup
}

# 4. Container Deployment & Migrations
Invoke-DeployStep -Description "Build and Start Docker Containers" -Action {
    docker compose up -d --build
}

Invoke-DeployStep -Description "Execute Django Database Migrations" -Action {
    docker compose exec -T backend python manage.py migrate --noinput
}

Invoke-DeployStep -Description "Collect Django Static Files" -Action {
    docker compose exec -T backend python manage.py collectstatic --noinput
}

# 5. Post-Deployment Verification (Smoke Tests)
Invoke-DeployStep -Description "Run System Health Checks" -Action {
    & "$PSScriptRoot\checks\health.ps1"
}

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host " Airpart ERP Deployment Completed Successfully!" -ForegroundColor Green
Write-Host "========================================================`n" -ForegroundColor Green