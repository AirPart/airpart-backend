<#
.SYNOPSIS
    Configures Docker Desktop to start automatically on Windows user logon.
.DESCRIPTION
    Dynamically resolves Docker Desktop executable via registry uninstall keys
    or standard per-user/system installation paths, and idempotently registers
    it in the current user's Run key (HKCU:\Software\Microsoft\Windows\CurrentVersion\Run).
#>

[CmdletBinding()]
param ()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Resolve-DockerDesktopPath {
    [CmdletBinding()]
    param ()

    # 1. Search Registry Uninstall keys (handles custom and per-user installs)
    $uninstallRoots = @(
        'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*'
    )

    $allEntries = Get-ItemProperty -Path $uninstallRoots -ErrorAction SilentlyContinue

    foreach ($entry in $allEntries) {
        # Safely inspect properties without triggering StrictMode PropertyNotFoundException
        $displayNameProp = $entry.PSObject.Properties['DisplayName']
        $installLocProp = $entry.PSObject.Properties['InstallLocation']

        if ($displayNameProp -and $installLocProp) {
            $displayName = [string]$displayNameProp.Value
            $installLoc = [string]$installLocProp.Value

            if ($displayName -like '*Docker Desktop*' -and -not [string]::IsNullOrWhiteSpace($installLoc)) {
                $candidate = Join-Path -Path $installLoc -ChildPath 'Docker Desktop.exe'
                if (Test-Path -LiteralPath $candidate -PathType Leaf) {
                    return (Get-Item -LiteralPath $candidate).FullName
                }
            }
        }
    }

    # 2. Known fallback installation paths
    $fallbackCandidates = @(
        (Join-Path -Path $env:LOCALAPPDATA -ChildPath 'Programs\DockerDesktop\Docker Desktop.exe'),
        (Join-Path -Path $env:LOCALAPPDATA -ChildPath 'Programs\Docker\Docker Desktop.exe'),
        (Join-Path -Path $env:ProgramFiles -ChildPath 'Docker\Docker\Docker Desktop.exe')
    )

    foreach ($path in $fallbackCandidates) {
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            return (Get-Item -LiteralPath $path).FullName
        }
    }

    return $null
}

function Set-DockerAutostart {
    [CmdletBinding()]
    param ()

    $dockerExePath = Resolve-DockerDesktopPath

    if (-not $dockerExePath) {
        Write-Warning "Could not detect 'Docker Desktop.exe' path automatically. Auto-start registration skipped."
        return $false
    }

    $runKeyPath = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
    $valueName = 'Docker Desktop'
    $expectedValue = "`"$dockerExePath`""

    try {
        $keyProps = Get-ItemProperty -Path $runKeyPath -ErrorAction SilentlyContinue
        $currentValue = $null

        if ($keyProps -and $keyProps.PSObject.Properties[$valueName]) {
            $currentValue = $keyProps.PSObject.Properties[$valueName].Value
        }

        if ($currentValue -eq $expectedValue) {
            Write-Host "[OK] Docker Desktop autostart already configured." -ForegroundColor Green
            return $true
        }

        # Idempotently set or update HKCU Run entry (No Admin privilege required)
        Set-ItemProperty -Path $runKeyPath -Name $valueName -Value $expectedValue -Force
        Write-Host "[SUCCESS] Docker Desktop registered for autostart on user logon: $expectedValue" `
            -ForegroundColor Green
        return $true
    }
    catch {
        Write-Warning "Failed to register Docker Desktop startup entry: $($_.Exception.Message)"
        return $false
    }
}

Set-DockerAutostart