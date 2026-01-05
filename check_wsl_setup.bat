@echo off
REM Diagnostic script to check WSL setup for MCP server

echo ========================================
echo WSL Setup Diagnostic Tool
echo ========================================
echo.

echo 1. Checking WSL installation...
wsl --version
if %ERRORLEVEL% neq 0 (
    echo ERROR: WSL is not installed or not working
    echo Please run: wsl --install
    goto :end
)
echo WSL is installed and working
echo.

echo 2. Checking WSL distributions...
wsl --list --verbose
echo.

echo 3. Testing WSL access...
wsl -- echo "WSL is accessible"
if %ERRORLEVEL% neq 0 (
    echo ERROR: Cannot access WSL
    goto :end
)
echo WSL is accessible
echo.

echo 4. Checking Python in WSL...
wsl -- python3 --version
if %ERRORLEVEL% neq 0 (
    echo WARNING: Python3 not found in WSL
    echo You may need to install Python in WSL
) else (
    echo Python3 is available in WSL
)
echo.

echo 5. Checking Django in WSL...
wsl -- python3 -c "import django; print('Django version:', django.get_version())" 2>nul
if %ERRORLEVEL% neq 0 (
    echo WARNING: Django not found in WSL
    echo You may need to install Django in WSL
) else (
    echo Django is available in WSL
)
echo.

echo 6. Checking project directory in WSL...
wsl -- test -d /mnt/g/local_repos/isc_legal_git
if %ERRORLEVEL% neq 0 (
    echo WARNING: Project directory not found in WSL
    echo Path: /mnt/g/local_repos/isc_legal_git
    echo You may need to check the path mapping
) else (
    echo Project directory exists in WSL
)
echo.

echo 7. Checking manage.py in WSL...
wsl -- test -f /mnt/g/local_repos/isc_legal_git/manage.py
if %ERRORLEVEL% neq 0 (
    echo ERROR: manage.py not found in WSL
    echo Please check the project path
) else (
    echo manage.py found in WSL
)
echo.

:end
echo ========================================
echo Diagnostic complete
echo ========================================
pause
