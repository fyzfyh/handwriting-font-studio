@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
"%~dp0runtime\python.exe" -I -B -X utf8 "%~dp0engine\installer.py" %*
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
