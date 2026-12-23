@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First start: installing what the app needs. This happens only once...
  python -m venv .venv || goto failed
)
.venv\Scripts\python -c "import fastapi, uvicorn, multipart, edge_tts, imageio_ffmpeg, httpx, webview" 2>nul || .venv\Scripts\python -m pip install -r requirements-desktop.txt || goto failed
start "" .venv\Scripts\pythonw.exe desktop.py
exit /b
:failed
pause
