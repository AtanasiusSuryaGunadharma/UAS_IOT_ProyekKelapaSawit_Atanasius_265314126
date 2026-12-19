@echo off
setlocal
cd /d "%~dp0"
echo Uji F2. Pastikan mode Normal dan 6/6 online, sink sudah menyimpan data.
echo Salin folder bukti lama ke tempat lain jika ingin menyimpan hasil sebelumnya.
pause
docker compose run --rm cek awal
if errorlevel 1 exit /b 1
docker compose stop sink
if errorlevel 1 goto kembali
docker compose run --rm cek mulai
if errorlevel 1 goto kembali
echo Hanya sink berhenti. Waktu tunggu 60 detik.
timeout /t 60 /nobreak
docker compose ps -a sink
docker compose run --rm cek jeda
if errorlevel 1 goto kembali
docker compose start sink
if errorlevel 1 goto kembali
echo Menunggu konsumen mengejar pesan 25 detik.
timeout /t 25 /nobreak
docker compose run --rm cek pulih
if errorlevel 1 (
  echo Cek log sink lalu ulangi docker compose run --rm cek pulih
  exit /b 1
)
echo Buka bukti\F2.html dan cocokkan dengan bukti\F2.flux
exit /b 0
:kembali
echo Uji belum selesai. Mencoba menyalakan sink.
docker compose start sink
exit /b 1
