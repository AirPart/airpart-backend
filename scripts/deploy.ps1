# Check for Administrator privileges
if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Warning "This script requires Administrator privileges. Please run PowerShell as Administrator."
    Exit
}

$hostPath = "C:\Windows\System32\drivers\etc\hosts"
$entry = "126.0.0.1 airpart.local"

# Check if the entry already exists in the hosts file
if (!(Select-String -Path $hostPath -Pattern $entry -Quiet)) {
    Add-Content -Path $hostPath -Value "`n$entry"
    Write-Host "Successfully added 'airpart.local' to the hosts file." -ForegroundColor Green
} else {
    Write-Host "The 'airpart.local' entry already exists in the hosts file." -ForegroundColor Yellow
}

# Flush DNS cache
ipconfig /flushdns

# 2. Run Docker Compose
docker compose up -d --build