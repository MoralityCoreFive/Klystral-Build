@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Klystral-Runtime-Inventory.ps1" -Overview %*
if errorlevel 1 pause
