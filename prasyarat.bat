@echo off
setlocal
where winget >nul 2>&1
if errorlevel 1 (
  echo WinGet tidak ditemukan. Ikuti cara manual di panduan atau README.
  exit /b 1
)
echo Opsional. Jawab Y hanya untuk alat yang belum tersedia.
echo Periksa sumber dan konfirmasi installer Windows bila diminta.
choice /c YN /m "Pasang Temurin JDK 17"
if errorlevel 2 goto node
winget install --id EclipseAdoptium.Temurin.17.JDK -e --source winget
:node
choice /c YN /m "Pasang Node.js LTS beserta npm"
if errorlevel 2 goto python
winget install --id OpenJS.NodeJS.LTS -e --source winget
:python
choice /c YN /m "Pasang Python 3.12 x64"
if errorlevel 2 goto mqtt
winget install --id Python.Python.3.12 -e --source winget
:mqtt
choice /c YN /m "Pasang Eclipse Mosquitto"
if errorlevel 2 goto done
winget install --id EclipseFoundation.Mosquitto -e --source winget
:done
echo Buka ulang terminal agar PATH diperbarui. Lihat README bila ada instalasi gagal.
