$ErrorActionPreference = "Stop"

# Configuration
$sourceInfo = Get-Item "d:\lifecycle"
$sourcePath = $sourceInfo.FullName
$parentPath = $sourceInfo.Parent.FullName
$backupRoot = Join-Path $parentPath "lifecycle-YEDEK"

# Ensure backup directory exists
if (-not (Test-Path $backupRoot)) {
    New-Item -ItemType Directory -Path $backupRoot | Out-Null
    Write-Host "Created backup directory: $backupRoot" -ForegroundColor Cyan
}

# Find next backup number
$existingBackups = Get-ChildItem -Path $backupRoot -Filter "lifecycle_*.zip"
$nextNum = 1
if ($existingBackups) {
    # Extract numbers from filenames like lifecycle_001.zip, lifecycle_002.zip
    $maxNum = $existingBackups | ForEach-Object {
        if ($_.Name -match 'lifecycle_(\d+)\.zip') {
            [int]$matches[1]
        }
    } | Measure-Object -Maximum | Select-Object -ExpandProperty Maximum
    
    if ($maxNum) { $nextNum = $maxNum + 1 }
}

# Format number with leading zeros (001, 002...)
$numStr = "{0:D3}" -f $nextNum
$backupFileName = "lifecycle_$numStr.zip"
$backupFilePath = Join-Path $backupRoot $backupFileName

Write-Host "📦 Zipping project to: $backupFilePath ..." -ForegroundColor Yellow

# Create Zip (Excluding huge folders if any logic needed, but compressing strict project root)
# Using Compress-Archive (Built-in PowerShell)
# Note: We exclude the .git folder to save space if desired, but user asked for "project folder".
# Usually .git is good to have, but node_modules/venv are already gone, so it should be fast.
Compress-Archive -Path "$sourcePath\*" -DestinationPath $backupFilePath -Force

Write-Host "✅ Backup Complete!" -ForegroundColor Green
Write-Host "📁 Location: $backupFilePath" -ForegroundColor Gray
