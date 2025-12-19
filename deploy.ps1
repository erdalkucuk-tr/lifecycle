$ErrorActionPreference = "Stop"

Write-Host "Starting Auto-Deployment to Production..." -ForegroundColor Cyan

# 1. Add all changes
Write-Host "Adding changes..."
git add .

# 2. Check if there are changes to commit
$status = git status --porcelain
if ([string]::IsNullOrWhiteSpace($status)) {
    Write-Host "No changes to deploy." -ForegroundColor Green
    exit
}

# 3. Commit with timestamp
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$message = "Auto-deploy: $timestamp"
Write-Host "Committing: $message"
git commit -m "$message"

# 4. Push to remote
Write-Host "Pushing to GitHub (Triggering Coolify)..."
git push origin main

Write-Host "Deploy signal sent! Check Coolify dashboard for build status." -ForegroundColor Green
Write-Host "URL: https://lifecycle.tr" -ForegroundColor Yellow
