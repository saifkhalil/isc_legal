@echo off
REM Windows Batch file to start MCP server in WSL Ubuntu

echo Starting MCP Server in WSL Ubuntu...

REM Check if WSL is available
wsl --list --verbose
echo.

REM Try to start WSL with the default distribution
echo Attempting to start WSL...
wsl -- bash -c "
    echo 'WSL environment started successfully'
    echo 'Current directory:' \$(pwd)
    echo 'Python version:' \$(python3 --version)
    echo 'Django version:' \$(python3 -c 'import django; print(django.get_version())' 2>/dev/null || echo 'Django not found')
    echo.
    echo 'Setting up environment...'
    export WSL_OPTIMIZE=1
    export MCP_WSL_MODE=1
    export PYTHONUNBUFFERED=1
    export PYTHONDONTWRITEBYTECODE=1
    export DJANGO_SETTINGS_MODULE=core.settings
    ulimit -n 65536
    echo 'Environment variables set'
    echo.
    echo 'Starting Django server...'
    cd /mnt/g/local_repos/isc_legal_git
    python3 manage.py runserver 0.0.0.0:8000 --noreload
"

if %ERRORLEVEL% neq 0 (
    echo.
    echo ERROR: Failed to start WSL or Django server
    echo.
    echo Troubleshooting steps:
    echo 1. Make sure WSL is installed: wsl --install
    echo 2. Check WSL distributions: wsl --list --verbose
    echo 3. Try running manually: wsl
    echo 4. Install Python and Django in WSL
    echo.
)

pause
