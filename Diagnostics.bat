@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" -m airhand.diagnostics --model-test
popd
pause
exit /b 0
:missing
echo Run Setup_AirHand.bat first.
popd
pause
