@echo off
setlocal
cd /d "%~dp0"
if exist .env (
  echo File .env sudah ada. Nilai lama tetap dipakai.
  goto folders
)
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; @( ('PKS_PASS=' + [guid]::NewGuid().ToString('N')), ('PKS_TOKEN=' + [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')) ) | Set-Content -Encoding Ascii -LiteralPath .env"
if errorlevel 1 exit /b 1
echo File lokal .env dibuat. Simpan secara pribadi.
:folders
if not exist bukti mkdir bukti
if not exist laporan mkdir laporan
echo Siap. Lanjutkan dengan docker compose up -d --build
