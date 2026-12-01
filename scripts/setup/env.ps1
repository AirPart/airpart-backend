[CmdletBinding()]
param (
    [string]$EnvExamplePath = ".\.env.example",
    [string]$EnvPath = ".\.env"
)

$ErrorActionPreference = "Stop"

Write-Host "--- Environment File Validation & Setup ---" -ForegroundColor Cyan

if (-not (Test-Path $EnvPath)) {
    Write-Host "[INFO] The .env file does not exist." -ForegroundColor Yellow

    if (-not (Test-Path $EnvExamplePath)) {
        Write-Host "[ERROR] $EnvExamplePath was not found! Cannot generate .env automatically." -ForegroundColor Red
        exit 1
    }

    Write-Host "[INFO] Generating .env from $EnvExamplePath..." -ForegroundColor Cyan
    
    $exampleLines = Get-Content $EnvExamplePath
    $newEnvLines = @()

    foreach ($line in $exampleLines) {
        $trimmed = $line.Trim()

        # Keep comments and empty lines as-is
        if ([string]::IsNullOrWhiteSpace($trimmed) -or $trimmed.StartsWith("#")) {
            $newEnvLines += $line
            continue
        }

        # Parse KEY=VALUE
        if ($trimmed -match "^([A-Z0-9_]+)=(.*)$") {
            $key = $Matches[1]
            $defaultValue = $Matches[2]

            # Detect sensitive/secret keys that need secure random generation
            if ($key -match "SECRET|KEY|PASSWORD|PASS|TOKEN") {
                Write-Host "  -> Sensitive key detected: $key" -ForegroundColor Magenta
                $choice = Read-Host "     Do you want to generate a secure random value automatically? (Y/n)"
                
                if ([string]::IsNullOrWhiteSpace($choice) -or $choice -eq "y" -or $choice -eq "Y") {
                    # Generate a 48-char secure random string
                    $bytes = New-Object byte[] 36
                    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
                    $secureVal = [Convert]::ToBase64String($bytes)
                    $newEnvLines += "$key=$secureVal"
                    Write-Host "     Generated secure value for $key [OK]" -ForegroundColor Green
                    continue
                }
            }

            # Interactive prompt for other fields
            $userInput = Read-Host "  -> Enter value for $key (Default: '$defaultValue')"
            if ([string]::IsNullOrWhiteSpace($userInput)) {
                $newEnvLines += "$key=$defaultValue"
            } else {
                $newEnvLines += "$key=$userInput"
            }
        } else {
            $newEnvLines += $line
        }
    }

    # Save to .env
    $newEnvLines | Out-File -FilePath $EnvPath -Encoding utf8
    Write-Host "[SUCCESS] .env file successfully created and configured!" -ForegroundColor Green
} else {
    Write-Host "[OK] .env file already exists." -ForegroundColor Green
}