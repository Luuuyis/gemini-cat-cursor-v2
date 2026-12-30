@echo off
setlocal
chcp 65001 >nul
title GeminiCat Cursor v2 64px - Uninstall
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS%" set "PS=powershell.exe"
"%PS%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0_src\uninstall.ps1" %*
set "RC=%ERRORLEVEL%"
echo.
if not defined GEMINICAT_NOPAUSE pause
endlocal & exit /b %RC%
