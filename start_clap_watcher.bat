@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
 echo Copy the update files to your existing JARVIS_Step_1 folder first.
 echo Then run the original setup.bat if the Python environment is missing.
 pause
 exit /b 1
)
if not exist "video_main.py" (
 echo video_main.py was not found. Install the JARVIS Vision upgrade first.
 pause
 exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0clap_watcher.py"
