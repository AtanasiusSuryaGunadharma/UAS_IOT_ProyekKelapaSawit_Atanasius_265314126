@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan setup.bat dahulu.
  exit /b 1
)
".venv\Scripts\python.exe" -u app\pks.py %*
exit /b %errorlevel%
