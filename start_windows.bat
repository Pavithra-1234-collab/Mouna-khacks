@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.12 or 3.13 from python.org, then run this launcher again.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, sklearn, pandas, cryptography, pypdf, multipart" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
)
echo Open http://127.0.0.1:8765 in your browser. Keep this window open.
start "" "http://127.0.0.1:8765"
".venv\Scripts\python.exe" app.py
pause
exit /b
:fail
echo Setup failed. Check Python version and internet access for package installation.
pause
exit /b 1
