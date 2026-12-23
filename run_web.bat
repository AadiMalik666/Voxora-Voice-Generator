@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Start run.bat once first.
  pause
  exit /b
)
.venv\Scripts\python main.py
pause
