@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Klystral-Doctor.ps1" -OpenReport
endlocal
