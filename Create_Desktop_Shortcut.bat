@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0tools\create_shortcut.ps1" -AppFolder "%~dp0."
pause
