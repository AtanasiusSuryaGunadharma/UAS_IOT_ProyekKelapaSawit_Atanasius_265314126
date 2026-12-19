# Monitoring dan kontrol virtual pabrik kelapa sawit

Simulator Python mengirim enam seri melalui MQTT ke dua jalur. Node-RED menampilkan pembacaan dan mengirim kendali. Bridge mengirim telemetri ke Kafka dan sink menyimpannya di InfluxDB 2. Seluruh aktuator bersifat virtual.

## Menjalankan dari nol dengan 5 perintah

Prasyarat Windows 11 x64, Git, Docker Desktop aktif dalam mode Linux dengan WSL 2 dan Compose v2. Internet diperlukan untuk build pertama. Gunakan PowerShell di folder induk kosong. Ganti URL di bawah dengan URL HTTPS repositori ini sebelum menjalankan. Bila sudah memiliki ZIP yang diekstrak, buka folder yang berisi compose.yaml lalu cukup jalankan perintah 3 sampai 5.

```powershell
git clone https://github.com/AKUN/uas-pks.git uas-pks
Set-Location .\uas-pks
.\siapkan.cmd
docker compose up -d --build
docker compose ps
```

Tunggu hingga mqtt, kafka, influx, bridge, simulator, sink dan nodered aktif. Tunggu beberapa siklus 5 detik. Buka [dashboard](http://localhost:1881/pks), [editor Node-RED](http://localhost:1881/) dan [InfluxDB](http://localhost:18086/). Login InfluxDB dengan pengguna **mahasiswa** dan nilai PKS_PASS di .env lokal. Organisasi **pks**. Jangan membagikan .env. Layanan cek hanya dijalankan saat pengujian.

## Verifikasi setelah aplikasi aktif

- F1. Lihat 6 ID di dashboard dan log bridge. Kontrak MQTT dan skema ada di [desain](docs/desain.md).
- F2. Pastikan 6/6 online, Normal dan log SIMPAN muncul. Jalankan `.\uji-f2.cmd` dari PowerShell. Setelah selesai, buka bukti/F2.html dan jalankan isi bukti/F2.flux di Data Explorer untuk memeriksa rentang UTC yang sama. Jika terputus di tengah, jalankan `docker compose start sink`.
- F3. Tunggu minimal dua menit penuh. Di Data Explorer gunakan skrip mentah.flux, hasil.flux dan banding.flux dalam folder influx. File rerata.flux adalah definisi task yang dipasang oleh sink.
- F4 sampai F6. Uji ON/OFF pada kedua aktuator, kembalikan ke AUTO. Pilih Ganda, tunggu minimal dua siklus, periksa kedua alert dan status ON. Pilih Normal untuk pulih. Pilih Putus B02, tunggu 20 detik, pastikan 5/6. Pulihkan dengan Normal.
- Sesudah uji Ganda dan sebelum 20 menit berlalu jalankan `docker compose run --rm cek rekap`. Buka bukti/F3.html dan bukti/F5.html. Catat hasil nyata dalam [catatan pengujian](docs/pengujian.md).
- Untuk tes unit mandiri jalankan `docker compose exec simulator python test_model.py`.
- Untuk diagnosis gunakan `docker compose logs --tail 30 sink bridge`. Untuk berhenti sementara gunakan `docker compose stop`. Lanjutkan dengan `docker compose start` dan periksa lagi log. Jika ada perubahan konfigurasi, gunakan kembali perintah keempat. Jangan menghapus kontainer Kafka atau volume selama pengujian.

## Ruang lingkup

Ini contoh pembelajaran lokal. MQTT anonim di jaringan Compose, satu broker Kafka dengan log di lapisan kontainer, dua volume InfluxDB, dan dashboard yang menyimpan riwayat singkat di memori. Jangan mengekspos layanan ke internet atau menghubungkan kendali ke peralatan pabrik. Lihat [diagram](docs/arsitektur.png) dan [desain](docs/desain.md).
