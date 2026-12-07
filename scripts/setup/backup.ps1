param(
    [string]$Action = "backup"
)

# 1. Load BACKUP_DIR from .env if available
$envFile = "$PSScriptRoot\..\..\.env"
$backupDir = ""

if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        $line = $_.Trim()
        if ($line -match "^BACKUP_DIR\s*=\s*(.*)$") {
            $backupDir = $matches[1].Trim('"', "'")
        }
    }
}

# 2. Fallback to local .\backups if not specified in .env
if ([string]::IsNullOrWhiteSpace($backupDir)) {
    $backupDir = "$PSScriptRoot\..\..\backups"
}

# 3. Ensure backup target directory exists
if (-not (Test-Path $backupDir)) {
    try {
        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        Write-Host "Created backup directory at: $backupDir" -ForegroundColor Gray
    } catch {
        throw "Failed to create backup directory at '$backupDir': $_"
    }
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupFile = Join-Path -Path $backupDir -ChildPath "airpart_db_$timestamp.sql"
$pointerFile = Join-Path -Path $backupDir -ChildPath ".latest_backup"

if ($Action -eq "backup") {
    Write-Host "Creating pre-deployment database backup..." -ForegroundColor Yellow

    $dbRunning = docker ps --filter "name=airpart-db" --filter "status=running" --format "{{.Names}}"
    if ($dbRunning) {
        docker exec airpart-db pg_dump -U airpart airpart > $backupFile
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Backup created successfully at $backupFile" -ForegroundColor Green
            $backupFile | Out-File $pointerFile -Encoding utf8
        } else {
            Write-Host "Warning: Database backup failed, but proceeding..." -ForegroundColor Red
        }
    } else {
        Write-Host "Database container is not running yet. Skipping initial backup." -ForegroundColor DarkYellow
    }
}
elseif ($Action -eq "rollback") {
    Write-Host "Initiating emergency database rollback..." -ForegroundColor Red
    if (Test-Path $pointerFile) {
        $latestBackup = (Get-Content $pointerFile -Raw).Trim()
        if (Test-Path $latestBackup) {
            Write-Host "Restoring database from: $latestBackup" -ForegroundColor Yellow
            Get-Content $latestBackup | docker exec -i airpart-db psql -U airpart -d airpart
            Write-Host "Database rollback completed." -ForegroundColor Green
        } else {
            Write-Host "Error: Latest backup file not found on disk!" -ForegroundColor Red
        }
    } else {
        Write-Host "No backup record found for rollback." -ForegroundColor Red
    }
}