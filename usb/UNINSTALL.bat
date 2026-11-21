@echo off
title POTS exhibit phone - uninstall
net session >nul 2>&1
if errorlevel 1 (
  echo.
  echo  Please RIGHT-CLICK UNINSTALL.bat and choose "Run as administrator".
  echo.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"
echo.
pause
