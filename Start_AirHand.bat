@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" goto missing
start "" /d "%~dp0" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0launch.py"
popd
exit /b 0
:missing
echo Run Setup_AirHand.bat first, then open this file again.
popd
pause
exit /b 1
