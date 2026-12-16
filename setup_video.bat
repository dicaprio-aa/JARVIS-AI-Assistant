@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run the original setup.bat first in this same folder.
 pause
 exit /b 1
)
echo Installing camera and gesture components...
".venv\Scripts\python.exe" -m pip install "opencv-python>=4.10,<6" "mediapipe>=1.2,<2" "Pillow>=10,<13"
if errorlevel 1 goto :failed
".venv\Scripts\python.exe" download_hand_model.py
if errorlevel 1 goto :failed
echo Setup complete. Open start_video.bat.
pause
exit /b 0
:failed
echo Setup failed. Please share a screenshot of the error above.
pause
exit /b 1
