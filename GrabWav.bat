@echo off
rem -------------------------------------------------
rem  GrabWav launcher: records system audio to a WAV file.
rem  Usage:  GrabWav.bat 30            (record 30 seconds)
rem          GrabWav.bat 1:30 -o song.wav
rem          GrabWav.bat --list
rem -------------------------------------------------
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo First run: creating virtual environment and installing dependencies...
    py -m venv .venv || python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --upgrade pip -q
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt -q
)

".venv\Scripts\python.exe" GrabWav.py %*

if "%~1"=="" pause
exit /b %ERRORLEVEL%
