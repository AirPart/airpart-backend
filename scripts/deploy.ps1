# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process

# 1. Pre Checks

# 1-1. Run Pre-flight Checks (Docker & Daemon status)
& .\scripts\checks\docker.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }


# 1-2. Run Pre-flight Checks (Docker & Daemon status)
& .\scripts\checks\ports.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

# 2. Setup System

# 2-1. Setup Hosts File (airpart.local)
& .\scripts\setup-hosts.ps1
if ($LASTEXITCODE -ne 0) { Exit $LASTEXITCODE }

# 3. Run Docker Compose
Write-Host "Starting Docker containers..." -ForegroundColor Cyan
docker compose up -d --build
# Collenct Statics files in container
docker compose exec backend python manage.py collectstatic --no-input

Write-Host "Deployment completed successfuly! Access the app at http:airpart.local" -ForegroundColor Cyan