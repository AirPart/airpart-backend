[CmdletBinding()]
param ()

function Invoke-DeployStep {
    [CmdletBinding()]
    param (
        [Parameter(Mandatory = $true)]
        [string]$Description,

        [Parameter(Mandatory = $true)]
        [scriptblock]$Action,

        [switch]$ContinueOnError
    )

    Write-Host "`n>>> [$Description]" -ForegroundColor Cyan

    try {
        & $Action
        $stepFailed = (-not $?) -or ($LASTEXITCODE -ne 0 -and $null -ne $LASTEXITCODE)
    }
    catch {
        Write-Error "Exception thrown while running step '$Description': $_"
        $stepFailed = $true
    }
    
    if ($stepFailed) {
        if ($ContinueOnError) {
            Write-Warning "Step '$Description' reported a non-fatal warning or failure. Continuing..."
            return $false
        }
        Write-Error "Deployment aborted: Step '$Description' failed."
        exit 1
    }

    return $true
}