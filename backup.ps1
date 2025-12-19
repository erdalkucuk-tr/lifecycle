$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem

$src = "d:\lifecycle"
$backupDir = "d:\lifecycle-YEDEK"
if(!(Test-Path $backupDir)){ New-Item -Type Directory $backupDir | Out-Null }

# Next Num
$max=0; Get-ChildItem $backupDir "lifecycle_*.zip" | %{if($_.Name -match '_(\d+)'){$n=[int]$matches[1];if($n -gt $max){$max=$n}}}; $next=$max+1

$numStr = $next.ToString().PadLeft(3, '0')
$zipPath = Join-Path $backupDir "lifecycle_$numStr.zip"

Write-Host "Backup #$next Started... (Including Hidden Files)" -ForegroundColor Cyan

# Staging
$stage = Join-Path $backupDir "STAGE_$next"
if(Test-Path $stage){ Remove-Item $stage -Recurse -Force }
New-Item -Type Directory $stage | Out-Null

try {
    Write-Host "Staging files (Copying)..." -ForegroundColor Yellow
    
    # Exclude only .git and the backup folder itself
    $exclude = @(".git", "lifecycle-YEDEK", "*.zip")
    
    # Get-ChildItem -Force is crucial to see HIDDEN files like .env
    Get-ChildItem $src -Exclude $exclude -Force | Copy-Item -Destination $stage -Recurse -Force
    
    # Validation
    $coreFiles = (Get-ChildItem "$stage\lifecycle-core" -Recurse -Force).Count
    Write-Host "lifecycle-core files: $coreFiles" -ForegroundColor Cyan

    # Zip
    Write-Host "Compressing to $zipPath ..." -ForegroundColor Yellow
    [System.IO.Compression.ZipFile]::CreateFromDirectory($stage, $zipPath)

    Write-Host "✅ Backup Successful!" -ForegroundColor Green

} catch {
    Write-Error "$_"
} finally {
    if(Test-Path $stage){ Remove-Item $stage -Recurse -Force }
}

