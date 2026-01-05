# PowerShell script to start MCP server in WSL Ubuntu

Write-Host "Starting MCP Server in WSL Ubuntu..." -ForegroundColor Green

# Check if WSL is available
Write-Host "Checking WSL installations..." -ForegroundColor Yellow
wsl --list --verbose

Write-Host "`nAttempting to start WSL..." -ForegroundColor Yellow

# Create the WSL command as a here-string
$wslCommand = @"
echo 'WSL environment started successfully'
echo 'Current directory:' \$(pwd)
echo 'Python version:' \$(python3 --version)
echo 'Django version:' \$(python3 -c 'import django; print(django.get_version())' 2>/dev/null || echo 'Django not found')
echo ''
echo 'Setting up environment...'
export WSL_OPTIMIZE=1
export MCP_WSL_MODE=1
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1
export DJANGO_SETTINGS_MODULE=core.settings
ulimit -n 65536
echo 'Environment variables set'
echo ''
echo 'Starting Django server...'
cd /mnt/g/local_repos/isc_legal_git
python3 manage.py runserver 0.0.0.0:8000 --noreload
"@

try {
    # Execute WSL command
    wsl -- bash -c $wslCommand
}
catch {
    Write-Host "`nERROR: Failed to start WSL or Django server" -ForegroundColor Red
    Write-Host "`nTroubleshooting steps:" -ForegroundColor Yellow
    Write-Host "1. Make sure WSL is installed: wsl --install" -ForegroundColor White
    Write-Host "2. Check WSL distributions: wsl --list --verbose" -ForegroundColor White
    Write-Host "3. Try running manually: wsl" -ForegroundColor White
    Write-Host "4. Install Python and Django in WSL" -ForegroundColor White
    Write-Host "5. Check if the project path exists in WSL" -ForegroundColor White
}

Write-Host "`nPress any key to continue..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
