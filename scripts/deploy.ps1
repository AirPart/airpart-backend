param (
    [string]$TargetBranch = "",
    [switch]$DryRun,
    [switch]$SkipChecks,
    [switch]$SkipBackup,
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

# Load Shared Runner Library
. "$PSScriptRoot\lib\runner.ps1"

# Pass global DryRun preference to runner context if needed
if ($DryRun) {
    Write-Host "[INFO] Dry-Run mode is ENABLED. No actual system changes will be applied." -ForegroundColor Yellow
}

# 1. Pre-flight & System Checks
if (-not $SkipChecks) {
    Invoke-DeployStep -Description "Check Docker Engine & Compose" -DryRun:$DryRun -Action {
        & "$PSScriptRoot\docker\check.ps1"
    }

    Invoke-DeployStep -Description "Configure Docker Desktop Autostart" -ContinueOnError -DryRun:$DryRun -Action {
        & "$PSScriptRoot\docker\autostart.ps1"
    }

    Invoke-DeployStep -Description "Check Network Port Availability" -DryRun:$DryRun -Action {
        & "$PSScriptRoot\checks\ports.ps1"
    }
} else {
    Write-Host "[INFO] Skipping pre-flight system checks as requested (-SkipChecks)." -ForegroundColor Cyan
}

# 2. Environment & Repository Setup
Invoke-DeployStep -Description "Sync Git Repository" -DryRun:$DryRun -Action {
    & "$PSScriptRoot\setup\git_sync.ps1" -TargetBranch $TargetBranch
}

Invoke-DeployStep -Description "Validate Environment Configuration" -DryRun:$DryRun -Action {
    & "$PSScriptRoot\setup\env.ps1"
}

Invoke-DeployStep -Description "Configure Hosts File (airpart.local)" -DryRun:$DryRun -Action {
    & "$PSScriptRoot\setup\hosts.ps1"
}

# 3. Pre-Deployment Backup & Rollback Prep
Invoke-DeployStep -Description "Tag Existing Images for Rollback" -ContinueOnError -DryRun:$DryRun -Action {
    docker tag ghcr.io/airpart/airpart-backend:latest ghcr.io/airpart/airpart-backend:rollback 2>$null
    docker tag ghcr.io/airpart/airpart-frontend:latest ghcr.io/airpart/airpart-frontend:rollback 2>$null
}

if (-not $SkipBackup) {
    Invoke-DeployStep -Description "Perform Database Backup" -DryRun:$DryRun -Action {
        & "$PSScriptRoot\setup\backup.ps1" -Action backup
    }
} else {
    Write-Host "[INFO] Skipping database backup as requested (-SkipBackup)." -ForegroundColor Cyan
}

# 4. Container Deployment & Migrations
if (-not $SkipBuild) {
    Invoke-DeployStep -Description "Build and Start Docker Containers" -DryRun:$DryRun -Action {
        docker compose up -d --build
    }
} else {
    Invoke-DeployStep -Description "Start Docker Containers (Skipping Build)" -DryRun:$DryRun -Action {
        docker compose up -d
    }
}

Invoke-DeployStep -Description "Execute Django Database Migrations" -DryRun:$DryRun -Action {
    docker compose exec -T backend python manage.py migrate --noinput
}

Invoke-DeployStep -Description "Collect Django Static Files" -DryRun:$DryRun -Action {
    docker compose exec -T backend python manage.py collectstatic --noinput
}

# 5. Post-Deployment Verification (Smoke Tests)
if (-not $SkipChecks) {
    Invoke-DeployStep -Description "Run System Health Checks" -DryRun:$DryRun -Action {
        & "$PSScriptRoot\checks\health.ps1"
    }
} else {
    Write-Host "[INFO] Skipping health checks due to -SkipChecks flag." -ForegroundColor Cyan
}

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host " Airpart ERP Deployment Completed Successfully!" -ForegroundColor Green
Write-Host "========================================================`n" -ForegroundColor Green