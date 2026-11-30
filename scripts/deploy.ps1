# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process

# 1. Run Pre-flight Checks (Docker & Daemon status)
& .\scripts\check-docker.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

# 2. Setup Hosts File (airpart.local)
& .\scripts\setup-hosts.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

# 3. Run Docker Compose
Write-Host "Starting Docker containers..." -ForegroundColor Cyan
docker compose up -d --build

Write-Host "Deployment completed successfuly! Access the app at http:airpart.local" -ForegroundColor Cyan