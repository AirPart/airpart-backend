<#
.SYNOPSIS
    Centralized execution runner for Airpart deployment automation.
.DESCRIPTION
    Provides Invoke-DeployStep to standardize execution logging, timestamps,
    duration benchmarking, dry-run simulation, and color-coded statuses.
#>

function Invoke-DeployStep {
    [CmdletBinding()]
    param (
        [Parameter(Mandatory = $true)]
        [string]$Description,

        [Parameter(Mandatory = $true)]
        [scriptblock]$Action,

        [switch]$ContinueOnError,

        [switch]$DryRun
    )

    $timestamp = Get-Date -Format "HH:mm:ss"
    Write-Host "`n[$timestamp] >>> [$Description]" -ForegroundColor Cyan
    
    if ($DryRun) {
        Write-Host "[$timestamp] [DRY-RUN] Skipped execution of '$Description' (simulation mode)." -ForegroundColor Yellow
        return
    }

    $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

    try {
        # Execute the provided script block
        & $Action

        # Check both PowerShell pipeline status ($?) and native app exit code ($LASTEXITCODE)
        $nativeFailed = ($null -ne $LASTEXITCODE -and $LASTEXITCODE -ne 0)
        $pipelineFailed = (-not $?)

        if ($nativeFailed -or $pipelineFailed) {
            $exitCode = if ($null -ne $LASTEXITCODE) { $LASTEXITCODE } else { 1 }
            throw "Step failed with exit code $exitCode."
        }

        $stopwatch.Stop()
        $elapsed = $stopwatch.Elapsed.ToString("mm\:ss\.ff")
        Write-Host "[$timestamp] [OK] Completed '$Description' in $elapsed" -ForegroundColor Green
    }
    catch {
        $stopwatch.Stop()
        $elapsed = $stopwatch.Elapsed.ToString("mm\:ss\.ff")
        Write-Host "`n[$timestamp] [ERROR] Failed in $elapsed : $_" -ForegroundColor Red

        if ($ContinueOnError) {
            Write-Host "[$timestamp] [WARNING] Continuing despite error due to -ContinueOnError flag." -ForegroundColor Yellow
        }
        else {
            Write-Host "[$timestamp] [FATAL] Aborting deployment process." -ForegroundColor Red
            exit 1
        }
    }
}