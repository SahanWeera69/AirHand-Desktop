@echo off
setlocal
pushd "%~dp0"
echo AirHand Desktop - Python 3.15 x64 setup
echo.
if not "%~1"=="" goto explicit_python
py -3.15 -c "import sys" >nul 2>&1
if errorlevel 1 goto fallback
py -3.15 bootstrap.py
goto finished
:fallback
python bootstrap.py
goto finished
:explicit_python
set "PYTHON=%~1"
if /I "%~nx1"=="pythonw.exe" set "PYTHON=%~dp1python.exe"
if not exist "%PYTHON%" (
    echo Python executable not found: "%PYTHON%"
    popd
    pause
    exit /b 1
)
"%PYTHON%" bootstrap.py
:finished
if errorlevel 1 echo Setup failed. Read the error above. See START_HERE.html for help.
popd
pause
