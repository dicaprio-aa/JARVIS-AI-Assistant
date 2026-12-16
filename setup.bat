@echo off
setlocal
cd /d "%~dp0"
title J.A.R.V.I.S - First-time setup
echo.
echo   J.A.R.V.I.S - first-time setup
echo   Installing Python packages and the 36 MB offline speech model.
echo   Keep this window open. Internet is needed for this step.
echo.

where py >nul 2>&1
if errorlevel 1 (
  echo Python launcher was not found. Install 64-bit Python from python.org.
  echo Make sure the Python launcher is included, then run this file again.
  goto :failed
)
rem Prefer supported 64-bit Python versions when several are installed.
set "JARVIS_PY=-3"
py -3.13 -c "import struct,sys; sys.exit(0 if struct.calcsize('P') == 8 else 1)" >nul 2>&1 && set "JARVIS_PY=-3.13"
py -3.12 -c "import struct,sys; sys.exit(0 if struct.calcsize('P') == 8 else 1)" >nul 2>&1 && set "JARVIS_PY=-3.12"
py -3.11 -c "import struct,sys; sys.exit(0 if struct.calcsize('P') == 8 else 1)" >nul 2>&1 && set "JARVIS_PY=-3.11"
py %JARVIS_PY% -c "import sys,struct; sys.exit(0 if sys.version_info >= (3,10) and struct.calcsize('P') == 8 else 1)"
if errorlevel 1 (
  echo A 64-bit version of Python 3.10 or newer is needed. Python 3.11 is recommended.
  goto :failed
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating a Python virtual environment...
  py %JARVIS_PY% -m venv .venv
  if errorlevel 1 goto :failed
)
echo Installing the voice packages...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" download_voice_model.py
if errorlevel 1 goto :failed
echo.
echo Setup complete! Next, install Ollama and run: ollama pull llama3.2:3b
echo Then double-click start_jarvis.bat.
pause
exit /b 0

:failed
echo.
echo Setup did not finish. Read the error above, then try again.
pause
exit /b 1
