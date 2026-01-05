# Simple PowerShell script to start MCP server in WSL

Write-Host "Starting MCP Server in WSL Ubuntu..." -ForegroundColor Green

# Start WSL and run the server
$command = @"
cd /mnt/g/local_repos/isc_legal_git
export WSL_OPTIMIZE=1
export MCP_WSL_MODE=1
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1
export DJANGO_SETTINGS_MODULE=core.settings
ulimit -n 65536
echo "Starting Django server with MCP optimizations..."
python3 manage.py runserver 0.0.0.0:8000 --noreload
"@

Write-Host "Executing WSL command..." -ForegroundColor Yellow
wsl -- bash -c $command
