@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install Console.ps1" %*
if errorlevel 1 echo Installation Failed. See The Message Above.
pause
