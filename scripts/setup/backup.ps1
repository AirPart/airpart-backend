param(
    [string]$Action = "backup"
)

$BackupDir = ".\backups"
if (!(Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
}

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = "$BackupDir\airpart_db_$Timestamp.sql"

if ($Action -eq "backup") {
    Write-Host "Creating pre-deployment database backup..." -ForegroundColor Yellow
    
    $dbRunning = docker ps --filter "name=airpart-db" --filter "status=running" --format "{{.Names}}"
    if ($dbRunning) {
        docker exec airpart-db pg_dump -U airpart airpart > $BackupFile
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Backup created successfully at $BackupFile" -ForegroundColor Green
            $BackupFile | Out-File "$BackupDir\.latest_backup" -Encoding utf8
        } else {
            Write-Host "Warning: Database backup failed, but proceeding..." -ForegroundColor Red
        }
    } else {
        Write-Host "Database container is not running yet. Skipping initial backup." -ForegroundColor DarkYellow
    }
}
elseif ($Action -eq "rollback") {
    Write-Host "Initiating emergency database rollback..." -ForegroundColor Red
    if (Test-Path "$BackupDir\.latest_backup") {
        $LatestBackup = Get-Content "$BackupDir\.latest_backup" -Raw
        $LatestBackup = $LatestBackup.Trim()
        if (Test-Path $LatestBackup) {
            Write-Host "Restoring database from: $LatestBackup" -ForegroundColor Yellow
            Get-Content $LatestBackup | docker exec -i airpart-db psql -U airpart -d airpart
            Write-Host "Database rollback completed." -ForegroundColor Green
        } else {
            Write-Host "Error: Latest backup file not found on disk!" -ForegroundColor Red
        }
    } else {
        Write-Host "No backup record found for rollback." -ForegroundColor Red
    }
}