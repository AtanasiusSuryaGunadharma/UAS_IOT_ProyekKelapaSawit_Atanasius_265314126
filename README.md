# PKS virtual pada Windows 11

**Atanasius Surya Gunadharma · 265314126 · Teknologi Mobile dan IoT A**

Prototipe membaca enam aliran virtual, mengendalikan kipas dan alarm melalui MQTT, serta menguji pemulihan pesan Kafka ke InfluxDB. Seluruh layanan berjalan secara lokal. Baca [desain](docs/desain.md) dan [catatan pengujian](docs/pengujian.md).

![Arsitektur PKS](docs/arsitektur.png)

## Menjalankan dari nol dalam lima perintah

Mulai di Windows PowerShell pada Windows 11 x64 dengan Git, akses internet dan WinGet bila memerlukan prasyarat baru. Jalankan satu baris setiap kali. Perintah ketiga menawarkan instalasi alat yang belum ada. Pilih N untuk alat yang sudah tersedia. Sesudah instalasi, bila PATH berubah, buka kembali PowerShell melalui bilah alamat folder pks-win. Jalankan dua baris terakhir di sana. Untuk paket ZIP, buka folder yang langsung memuat setup.bat, lalu mulai di baris 3. Bila semua alat sudah terpasang, langsung ke baris 4.

```powershell
git clone https://github.com/AtanasiusSuryaGunadharma/UAS_IOT_ProyekKelapaSawit_Atanasius_265314126.git pks-win
Set-Location .\pks-win
.\prasyarat.bat
.\setup.bat
.\start.bat
```

Biarkan terminal pertama terbuka. Tunggu **PKS SIAP** dan sedikitnya dua siklus 5 detik. Gunakan [dashboard](http://127.0.0.1:1880/pks), [editor](http://127.0.0.1:1880/) dan [InfluxDB](http://127.0.0.1:8086/). Login InfluxDB dengan akun mahasiswa dan nilai PKS_PASS dari .env. Jangan membagikan kredensial.

## Persiapan bila alat belum tersedia

- [Git for Windows](https://git-scm.com/install/windows), [Temurin JDK 17 x64](https://adoptium.net/temurin/releases/?version=17), [Node.js LTS 22 atau 24](https://nodejs.org/en/download) dengan npm, [Python 3.12 x64](https://www.python.org/downloads/windows/) atau Python 3.11/3.13, dan [Mosquitto 2 x64](https://mosquitto.org/download/). Jika memakai Anaconda, jalankan setup.bat dari Anaconda Prompt dengan Python yang cocok.
- Skrip setup memakai lingkungan Python .venv dan Node-RED 4.1.7 lokal. Folder pengguna Node-RED khusus ada di .lokal/red, dengan flow utama di nodered/flows.json. Tidak diperlukan instalasi palet tambahan.
- Kafka menggunakan binary dari C:\Kafka bila ada libs\kafka_2.13-3.9.1.jar dan config\zookeeper.properties. Jika tidak ditemukan, setup mengunduh [Kafka 3.9.1](https://archive.apache.org/dist/kafka/3.9.1/) serta memeriksa SHA-512 dan menempatkan binary di .lokal/bin/kafka. Bila unduhan gagal, ekstrak secara manual agar libs dan config berada tepat di folder tersebut. Variabel lingkungan PKS_KAFKA_HOME dapat menunjuk direktori lain.
- Gunakan [InfluxDB OSS 2 untuk Windows](https://docs.influxdata.com/influxdb/v2/install/). Setup mencari .lokal/bin/influxd.exe, C:\Program Files\InfluxData\influxdb\influxd.exe atau C:\InfluxDB\influxd.exe. Jika belum ada, setup mencoba mengunduh server 2.10.3 dari InfluxData. Bila gagal, letakkan influxd.exe versi 2 di .lokal/bin atau isi variabel PKS_INFLUXD. Untuk lokasi Mosquitto khusus, isi PKS_MOSQUITTO dengan jalur lengkap mosquitto.exe. Jalankan ulang setup setelah penggantian lokasi.
- Pastikan port loopback 2181, 9092, 1884, 8086 dan 1880 bebas. Jangan mulai layanan kedua secara manual. Port 1883 dapat tetap dipakai oleh Mosquitto lama. Pengelola memanggil kelas server ZooKeeper dan Kafka dari distribusi Kafka melalui JDK 17. File konfigurasi dan data praktik lama tidak ditulis.
- .env dan .lokal/data berpasangan. Lindungi dengan izin akun Windows Anda. Skrip menyiapkan organisasi pks, bucket dan task pada instans milik proyek. Hindari menjalankan dua salinan proyek di port yang sama.

## Pengujian setelah startup

Buka terminal kedua di folder yang sama. Ini pemeriksaan opsional setelah layanan aktif, terpisah dari lima langkah di atas.

| Perintah atau pilihan | Pemeriksaan |
|---|---|
| `.\pks.bat status` dan `.\pks.bat log sink` | Delapan proses dan baris SIMPAN. |
| `.\pks.bat tes` dan `.\pks.bat mqtt` | Tes unit dan satu payload nyata dari setiap ID pada kondisi Normal. |
| `.\pks.bat topic` dan `.\pks.bat log bridge` | Tiga partisi dan key dari sensor-raw. |
| `.\pks.bat kendali` | Lihat perintah dan balasan MQTT. Klik ON, OFF, AUTO pada masing-masing aktuator. Ctrl+C menutup pendengar. |
| Putus B02, Normal, T01 panas, P02 tinggi, P02 rendah dan Ganda | Periksa offline setelah lebih dari 15 detik, dua aturan dan dua aktuator. Kembalikan ke Normal. |
| `.\pks.bat cek rekap` | Sesudah dua menit lengkap dan uji alert, buka bukti/F3.html dan F5.html. Cek skrip di influx untuk pembanding. |
| `.\uji-f2.bat` | Saat 6/6 Normal dan sink stabil, hentikan hanya sink 60 detik, hidupkan kembali, bandingkan pesan. Buka bukti/F2.html dan jalankan bukti/F2.flux di Data Explorer. |
| `.\pks.bat lanjut` lalu `.\pks.bat cek pulih` | Bila sink tertinggal dalam keadaan jeda dan sampel sudah direkam. Periksa kembali F2.html. |
| `.\stop.bat` | Tutup proses milik proyek saja. Mulai kembali dengan start.bat. |

Simpan bukti uji sebelumnya sebelum mengulangi tahap yang sama. Lihat [referensi perintah](docs/perintah.txt). Semua angka laporan harus diambil dari eksekusi aktual. Broker tunggal dan MQTT lokal anonim hanya untuk simulasi. Jangan hubungkan ke peralatan pabrik.
