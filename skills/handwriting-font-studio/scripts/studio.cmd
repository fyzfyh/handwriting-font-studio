@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
if not exist "%LOCALAPPDATA%\HandwritingFontStudio\runtime\python.exe" (
    echo {"ok":false,"error":"Install the Handwriting Font Studio offline engine first."}
    exit /b 1
)
"%LOCALAPPDATA%\HandwritingFontStudio\runtime\python.exe" -I -B -X utf8 "%LOCALAPPDATA%\HandwritingFontStudio\engine\studio.py" %*
set "RC=%ERRORLEVEL%"
exit /b %RC%
