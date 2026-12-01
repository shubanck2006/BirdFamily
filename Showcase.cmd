@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\Showcase.ps1" %*
if errorlevel 1 (
    echo.
    echo The game could not start. Read the message above or see README.md.
    pause
    exit /b 1
)
