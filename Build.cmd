@echo off
setlocal
echo HyperBowl portable builder
if "%~1"=="" echo Drag each file or folder into this window and press Enter.
set "check=import sys; sys.exit(sys.version_info < (3,10))"
py -3 -c "%check%" >nul 2>&1
if not errorlevel 1 goto launcher
for /d %%P in ("%UserProfile%\AppData\Local\Python\pythoncore-3.*" "%LocalAppData%\Python\pythoncore-3.*" "%LocalAppData%\Programs\Python\Python3*") do (
    if exist "%%~fP\python.exe" (
        "%%~fP\python.exe" -c "%check%" >nul 2>&1
        if not errorlevel 1 (
            set "interpreter=%%~fP\python.exe"
            goto direct
        )
    )
)
python -c "%check%" >nul 2>&1
if errorlevel 1 (
    echo Install Python 3.10 or later and try again.
    if "%~1"=="" pause
    exit /b 1
)
set "interpreter=python"
:direct
"%interpreter%" "%~dp0build.py" %*
goto finish
:launcher
py -3 "%~dp0build.py" %*
:finish
set "result=%errorlevel%"
if "%~1"=="" pause
exit /b %result%
