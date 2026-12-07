@echo off
setlocal
cd /d "%~dp0"

echo ========================================================
echo       Airpart ERP - Deployment Automation Runner
echo ========================================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\scripts\deploy.ps1" %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Deployment failed with exit code %ERRORLEVEL%.
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo [SUCCESS] Deployment completed successfully!
pause
endlocal