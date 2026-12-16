@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Please copy these files into your existing JARVIS_Step_1 folder and run setup_video.bat.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" video_main.py
if errorlevel 1 pause
