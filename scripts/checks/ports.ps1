$ErrorActionPreference = "Stop"

Write-Host "--- Checking Network Port Availability ---" -ForegroundColor Cyan

# Ports required by Airpart services:
# 80: Nginx frontend
# 8000: Django backend API (if mapped)
$requiredPorts = @(80, 8000)
$externalConflicts = @()

# Known Docker-related process names in Windows / WSL2
$dockerProcessNames = @("com.docker.backend", "wslrelay", "docker-proxy", "dockerd", "vmsrvc")

foreach ($port in $requiredPorts) {
    Write-Host "Checking port $port..." -NoNewline
    
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    
    if ($listeners) {
        $firstListener = $listeners | Select-Object -First 1
        $processId = $firstListener.OwningProcess
        $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
        $processName = if ($process) { $process.ProcessName } else { "Unknown" }
        
        # Check if the process belongs to Docker / WSL
        $isDockerOwned = $dockerProcessNames -contains $processName
        
        if ($isDockerOwned) {
            Write-Host " [IN USE BY DOCKER]" -ForegroundColor Yellow
            Write-Host "  -> Port $port is currently used by existing Docker containers. Compose will replace them." -ForegroundColor Gray
        } else {
            Write-Host " [CONFLICT DETECTED]" -ForegroundColor Red
            Write-Warning "Port $port is locked by a non-Docker process: $processName (PID: $processId)"
            
            if ($port -eq 80 -and ($processName -eq "System" -or $processName -eq "svchost")) {
                Write-Warning "Hint: Windows IIS/HTTP.sys may be holding port 80."
                Write-Warning "Run in Admin PowerShell to stop it: Stop-Service -Name W3SVC -Force"
            }
            $externalConflicts += $port
        }
    } else {
        Write-Host " [AVAILABLE]" -ForegroundColor Green
    }
}

if ($externalConflicts.Count -gt 0) {
    Write-Error "Deployment aborted: External application conflict on port(s): $($externalConflicts -join ', ')."
    Write-Warning "Please terminate conflicting processes before continuing the sprint deployment."
    Exit 1
}

Write-Host "Port validation passed. Ready for deployment!" -ForegroundColor Green
Exit 0