@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
"%LOCALAPPDATA%\HandwritingFontStudio\runtime\python.exe" -I -B -X utf8 "%LOCALAPPDATA%\HandwritingFontStudio\engine\studio.py" %*
set "RC=%ERRORLEVEL%"
exit /b %RC%
