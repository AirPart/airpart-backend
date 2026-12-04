$hostsPath = "$env:windir\System32\drivers\etc\hosts"
$entry = "127.0.0.1 airpart.local"

# 1. Check if the entry already exists (Read-only check, does NOT require Admin)
if (Test-Path $hostsPath) {
    $content = Get-Content -Path $hostsPath -Raw -ErrorAction SilentlyContinue
    if ($content -match "127\.0\.0\.1\s+airpart\.local") {
        Write-Host "[OK] Host 'airpart.local' already configured in hosts file." -ForegroundColor Green
        exit 0
    }
}

# 2. If missing, check for Administrator privileges
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

if (-not $isAdmin) {
    Write-Host "Elevating privileges to add 'airpart.local' to hosts file..." -ForegroundColor Yellow
    # Trigger Windows UAC popup only for this specific task
    $script = "Add-Content -Path '$hostsPath' -Value '`n$entry' -Force"
    Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -Command $script" -Wait
    
    # Re-verify after elevation attempt
    $content = Get-Content -Path $hostsPath -Raw -ErrorAction SilentlyContinue
    if ($content -match "127\.0\.0\.1\s+airpart\.local") {
        Write-Host "Host 'airpart.local' added successfully." -ForegroundColor Green
        exit 0
    } else {
        Write-Host "WARNING: Could not update hosts file. Please run as Administrator once." -ForegroundColor Red
        exit 1
    }
} else {
    Add-Content -Path $hostsPath -Value "`n$entry" -Force
    Write-Host "Host 'airpart.local' added successfully." -ForegroundColor Green
    exit 0
}