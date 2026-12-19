@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" goto install
for %%V in (3.12 3.11 3.13) do (
  py -%%V -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -m venv .venv
    if errorlevel 1 exit /b 1
    goto install
  )
)
python -c "import sys; assert sys.maxsize>2**32 and (3,11)<=sys.version_info[:2]<=(3,13)" >nul 2>&1
if errorlevel 1 (
  echo Perlu Python 3.11, 3.12 atau 3.13 x64. Coba prasyarat.bat atau Anaconda Prompt.
  exit /b 1
)
python -m venv .venv
if errorlevel 1 exit /b 1
:install
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r app\requirements.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u app\siapkan.py
exit /b %errorlevel%
