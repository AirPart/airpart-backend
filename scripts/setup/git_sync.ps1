param (
    [string]$TargetBranch = ""
)

Write-Host "--- Repository Synchronization ---" -ForegroundColor Cyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Warning "Git command not found. Skipping repository sync."
    exit 0
}

$repoRoot = Resolve-Path "$PSScriptRoot\..\.."
if (-not (Test-Path "$repoRoot\.git")) {
    Write-Host "No .git directory found (artifact mode). Skipping git sync." -ForegroundColor Gray
    exit 0
}

# 1. Prevent conflicts: check dirty working tree first
$uncommitted = (git -C $repoRoot status --porcelain)
if ($uncommitted) {
    Write-Warning "Working tree has uncommitted modifications. Skipping sync to prevent data loss."
    exit 0
}

# 2. Determine target branch
$currentBranch = (git -C $repoRoot branch --show-current).Trim()
$syncBranch = if ($TargetBranch) { $TargetBranch } else { $currentBranch }

# 3. Switch branch if target is different from current
if ($TargetBranch -and ($TargetBranch -ne $currentBranch)) {
    Write-Host "Switching branch from '$currentBranch' to '$TargetBranch'..." -ForegroundColor Yellow
    git -C $repoRoot switch $TargetBranch
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to switch to target branch '$TargetBranch'."
    }
}

# 4. Pull latest changes
Write-Host "Pulling latest changes for branch '$syncBranch'..." -ForegroundColor Yellow
git -C $repoRoot pull origin $syncBranch
if ($LASTEXITCODE -ne 0) {
    throw "Failed to pull updates from origin/$syncBranch."
}

Write-Host "[OK] Repository is up to date on branch '$syncBranch'." -ForegroundColor Green
exit 0
