@echo off
title POTS exhibit phone - install
net session >nul 2>&1
if errorlevel 1 (
  echo.
  echo  Please close this window, then RIGHT-CLICK INSTALL.bat
  echo  and choose "Run as administrator".
  echo.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
echo.
pause
