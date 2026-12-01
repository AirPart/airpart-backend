[CmdletBinding()]
param (
    [string]$BaseUrl = "http://airpart.local",
    [int]$MaxRetries = 6,
    [int]$DelaySeconds = 3
)

$ErrorActionPreference = "Stop"

Write-Host "`n--- Running Post-Deployment Health & Smoke Tests ---" -ForegroundColor Cyan

# 1. Check Postgres readiness inside the database container.
Write-Host "Checking database readiness..." -ForegroundColor Cyan

docker exec airpart-db pg_isready | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Database is not ready to accept connections." -ForegroundColor Red
    exit 1
}

Write-Host "Database is accepting connections. [OK]" -ForegroundColor Green

# 2. Test an HTTP endpoint, retrying while the service starts.
function Test-HttpEndpoint {
    param (
        [Parameter(Mandatory)]
        [string]$Url,

        [Parameter(Mandatory)]
        [string]$Description,

        [int[]]$ExpectedStatusCodes = @(200)
    )

    Write-Host "`nTesting $Description at $Url ..." -ForegroundColor Cyan

    for ($attempt = 1; $attempt -le $MaxRetries; $attempt++) {
        $statusCode = $null
        $errorMessage = ""

        try {
            $response = Invoke-WebRequest `
                -Uri $Url `
                -UseBasicParsing `
                -TimeoutSec 5 `
                -ErrorAction Stop

            $statusCode = [int]$response.StatusCode
        }
        catch {
            $errorMessage = $_.Exception.Message

            if ($_.Exception.Response -and $_.Exception.Response.StatusCode) {
                $statusCode = [int]$_.Exception.Response.StatusCode
            }
        }

        if ($statusCode -and ($ExpectedStatusCodes -contains $statusCode)) {
            Write-Host (
                "  -> Attempt {0}/{1}: HTTP {2} [OK]" -f
                $attempt, $MaxRetries, $statusCode
            ) -ForegroundColor Green

            return $true
        }

        $displayError = if ($statusCode) { "HTTP $statusCode - $errorMessage" } else { $errorMessage }
        Write-Host (
            "  -> Attempt {0}/{1} failed: {2}" -f
            $attempt, $MaxRetries, $displayError
        ) -ForegroundColor DarkYellow

        if ($attempt -lt $MaxRetries) {
            Write-Host "  -> Retrying in ${DelaySeconds}s..." -ForegroundColor DarkYellow
            Start-Sleep -Seconds $DelaySeconds
        }
    }

    Write-Host "Health check failed for $Url after $MaxRetries attempts." -ForegroundColor Red
    return $false
}

# 3. Check the frontend.
if (-not (Test-HttpEndpoint `
    -Url $BaseUrl `
    -Description "Frontend landing page" `
    -ExpectedStatusCodes @(200))) {
    exit 1
}

# 4. Check that the Backend API is reachable (401/403 proves Django & DRF are alive and routing works).
# TODO: Replace with /api/health/ expecting 200 once the dedicated health endpoint is implemented.
if (-not (Test-HttpEndpoint `
    -Url "$($BaseUrl.TrimEnd('/'))/api/me" `
    -Description "Backend API gateway" `
    -ExpectedStatusCodes @(200, 401, 403))) {
    exit 1
}

Write-Host "`nAll health and smoke tests passed successfully!" -ForegroundColor Green
exit 0