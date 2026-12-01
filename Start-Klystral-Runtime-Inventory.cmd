@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Klystral-Runtime-Inventory.ps1" %*
if errorlevel 1 pause
