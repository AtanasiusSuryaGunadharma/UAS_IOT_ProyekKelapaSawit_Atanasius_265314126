# Catatan Hasil Pengujian PKS Virtual

Atanasius Surya Gunadharma · 265314126 · Kelas A · Teknologi Mobile dan IoT · Gasal 2026/2027

## 1. Lingkungan dan bukti pengujian

Pengujian utama dilakukan pada 21 Desember 2026, setelah persiapan proyek Windows Native. Dokumen ini merangkum bukti SS01–SS15 yang diperiksa selama praktikum. Keterangan versi berdasarkan tangkapan layar atau konfigurasi paket proyek, bukan pemeriksaan baru pada laptop.

| Komponen | Keterangan |
|---|---|
| Sistem operasi | Windows 11 x64 (tanpa Docker/WSL) |
| Git | 2.52.0.windows.1 pada pemeriksaan prasyarat |
| Java / javac | Temurin JDK 17.0.21.1 pada pemeriksaan prasyarat |
| Node.js / npm | v26.13.1 / 11.20.0 pada pemeriksaan prasyarat; README merekomendasikan Node LTS 22/24 untuk instalasi baru |
| Python | Anaconda environment iot-mobile (3.11.16); setup memakai wheel CPython 3.11 x64 dan venv lokal |
| Kafka / ZooKeeper | Distribusi Kafka 3.9.1 yang digunakan proyek |
| MQTT | Eclipse Mosquitto pada port lokal 1884 |
| Node-RED | 4.1.7 sesuai dependensi config/package.json |
| InfluxDB | OSS v2.10.3 (terlihat pada UI) |

Bukti lokal utama: SS01–SS15, termasuk pasangan SS04a/b, SS06a/b, SS11a/b dan SS14a/b; laporan F2.html, F3.html dan F5.html serta sampel.json dan F2.flux pada folder bukti. Nomor SS mengikuti panduan; nama berkas gambar dapat disesuaikan dengan penyimpanan mahasiswa.

## 2. Ringkasan pengujian F1–F6

| Uji | Bukti | Hasil aktual yang diamati | Kesimpulan |
|---|---|---|---|
| F1 – MQTT | SS03 | 5/5 unit test lulus; enam ID dengan payload JSON dan QoS 1 | Lulus untuk pemeriksaan yang ditampilkan |
| F2 – Kafka dan pemulihan | SS04a/b, SS14a/b, SS15 | 3 partisi; offset meningkat; lag 0 → 155 → 0; 138/138 sampel cocok; validasi B01 | Lulus pada jendela audit |
| F3 – InfluxDB | SS05–SS07 | 6 sensor tersimpan; retensi 7/30 hari; task aktif; empat pasang rerata sama | Lulus pada sampel rerata |
| F4 – Monitoring | SS08–SS10, SS11a | Flow MQTT connected; Normal 6/6, Putus B02 5/6, kemudian Normal 6/6 | Lulus |
| F5 – Alert | SS12–SS13 | T01 suhu tinggi dan P02 tekanan di luar rentang; kedua rule tersimpan | Lulus untuk skenario yang dibuktikan |
| F6 – Kontrol | SS11a/b, SS12 | Kipas manual ON, alarm manual OFF; status MQTT cocok; Ganda AUTO/ON keduanya | Lulus untuk kombinasi yang ditampilkan |

## 3. Pemeriksaan teknis per bukti

### SS01–SS02: Persiapan dan startup

Pemeriksaan prasyarat berhasil dilanjutkan melalui Anaconda karena Python tidak langsung dikenali pada PowerShell biasa. Python dependencies berhasil terpasang. ZooKeeper, Kafka, Mosquitto, InfluxDB v2, Node-RED, bridge, sink dan simulator dapat dijalankan dalam satu pengelola proyek. Dashboard serta UI InfluxDB dapat diakses melalui loopback.

### SS03: Unit testing dan MQTT

Perintah `.\pks.bat tes` menampilkan 5 pengujian dengan status OK (0,002 detik), mencakup topik invalid, batas aturan, manual override, skenario dan enam aliran valid. Perintah `.\pks.bat mqtt` menampilkan enam payload QoS 1.

| ID | Nilai sampel SS03 | Unit |
|---|---:|---|
| T01 | 127,15 | °C |
| T02 | 124,40 | °C |
| P01 | 2,78 | bar |
| P02 | 2,63 | bar |
| B01 | 1094,58 | kg |
| B02 | 1969,42 | kg |

### SS04a–SS04b: Kafka dan bridge

Topic sensor-raw memiliki tiga partisi dan consumer group pks-sink; leader broker 0 dan replica [0] pada ketiga partisi. Log bridge menampilkan key berdasarkan device_id dan offset yang meningkat.

| Partisi | Key yang terlihat pada log pengujian |
|---|---|
| 0 | Tidak ada key sensor yang terlihat pada sampel log |
| 1 | T02, P01, B02 |
| 2 | T01, P02, B01 |

Tidak semua partisi harus menerima data dari enam key yang digunakan. Distribusi ini merupakan hasil observasi, bukan aturan pembagian partisi yang di-hardcode.

### SS05: Data mentah InfluxDB

Enam pembacaan terakhir pada timestamp UTC 2026-12-21T10:21:23.344Z.

| ID | Nilai | Unit |
|---|---:|---|
| B01 | 1820,08 | kg |
| B02 | 2684,60 | kg |
| P01 | 2,78 | bar |
| P02 | 2,62 | bar |
| T01 | 127,93 | °C |
| T02 | 124,10 | °C |

Query menggunakan bucket pks_raw, measurement sensor, field value, lalu mengambil data terakhir per seri.

### SS06a–SS07: Retensi dan agregasi

Bucket pks_raw memiliki retensi 7 hari, pks_1m memiliki retensi 30 hari. Task pks-mean-1m aktif. Sembilan run yang terlihat pada SS06b berstatus success, dengan jadwal setiap menit dan waktu mulai sekitar 10 detik setelah jadwal.

Perbandingan F3, sensor T01:

| Akhir jendela UTC (21 Des 2026) | Rerata mentah (°C) | Hasil task (°C) | Selisih absolut |
|---|---:|---:|---:|
| 13:27:00Z | 128,0600 | 128,0600 | 0 |
| 13:28:00Z | 131,5442 | 131,5442 | 0 |
| 13:29:00Z | 126,9025 | 126,9025 | 0 |
| 13:30:00Z | 124,7892 | 124,7892 | 0 |

### SS08–SS10: Node-RED, monitoring dan offline

SS08 memperlihatkan tiga node MQTT berstatus connected. SS09 memperlihatkan 6/6 online, tiga grafik tren 120 detik, serta kipas dan alarm AUTO/OFF.

| ID | Nilai SS09 (21:00:43 WIB) |
|---|---:|
| T01 | 131,42 °C |
| T02 | 126,88 °C |
| P01 | 2,92 bar |
| P02 | 2,74 bar |
| B01 | 1696,48 kg |
| B02 | 2525,68 kg |

Pada SS10 (21:30:06 WIB), skenario Putus B02 menghasilkan 5/6 online. B02 berstatus OFFLINE dengan nilai terakhir 1387,51 kg pada 21:29:13 WIB, sekitar 53 detik sebelum screenshot. Hal ini menunjukkan deteksi offline, tetapi bukan pengukuran presisi waktu deteksi 15 detik. SS11a menunjukkan sistem kembali Normal 6/6.

### SS11a–SS11b: Kontrol manual

Dashboard menampilkan kipas MANUAL/ON dan alarm MANUAL/OFF dalam kondisi Normal. Log MQTT memperlihatkan perintah dari MANUAL serta status terkait dengan QoS 1. Perintah otomatis OFF tetap muncul, tetapi kipas yang terkunci MANUAL tetap ON. Ini menunjukkan prioritas manual pada skenario yang diamati.

### SS12–SS13: Kontrol otomatis dan penyimpanan alert

Skenario Ganda memperlihatkan T01 = 139,83 °C dan P02 = 3,21 bar pada 22:10:24 WIB. Kedua sensor berstatus ALERT dan kedua aktuator AUTO/ON dengan enam sensor tetap online.

F5.html dan Data Explorer memperlihatkan 12 catatan alert (enam pasangan T01 dan P02) pada 2026-12-21T15:14:29.684Z–15:14:54.692Z. Rule T01 adalah SUHU_TINGGI, sedangkan P02 adalah TEKANAN_LUAR. Nilai T01 pada sampel berkisar 138,56–139,26 °C dan P02 = 3,19 bar. Grafik pada SS12 juga memperlihatkan variasi tekanan tinggi/rendah; data tabel SS13 sendiri membuktikan rule untuk sampel yang terlihat, bukan rincian waktu seluruh skenario individual.

## 4. Pengujian F2: Penghentian dan pemulihan Kafka Sink (SS14a–SS14b)

### Kondisi jeda

Pada SS14a, status menunjukkan Jeda sink True, PID sink tidak tersedia, layanan lain tetap aktif dan dashboard OK. Log bridge menampilkan pesan baru dari enam sensor dengan offset terus bertambah pada partisi 1 dan 2.

### Hasil audit F2.html

| Tahap | Timestamp UTC | Lag P0/P1/P2 | Total lag | Cocok/unik |
|---|---|---|---:|---|
| Awal | 2026-12-21T15:51:40.988Z | 0/0/0 | 0 | — |
| Mulai | 2026-12-21T15:52:09.729Z | 0/9/8 | 17 | — |
| Jeda | 2026-12-21T15:54:01.512Z | 0/78/77 | 155 | 0/138 |
| Pulih | 2026-12-21T15:55:59.314Z | 0/0/0 | 0 | 138/138 |

Jendela data UTC: [2026-12-21T15:52:10.527Z, 2026-12-21T15:54:00.569Z). Pemeriksaan mulai sampai jeda berlangsung sekitar 112 detik pada uji manual; contoh otomatis pada panduan adalah 60 detik.

| ID | Unik Kafka | Cocok saat jeda | Cocok setelah pulih |
|---|---:|---:|---:|
| T01 | 23 | 0 | 23 |
| T02 | 23 | 0 | 23 |
| P01 | 23 | 0 | 23 |
| P02 | 23 | 0 | 23 |
| B01 | 23 | 0 | 23 |
| B02 | 23 | 0 | 23 |
| Total | 138 | 0 | 138 |

Kecocokan setelah pemulihan = 138/138 atau 100% untuk data unik yang diperiksa. Selisih lag 155 dan lag mulai 17 adalah 138, konsisten dengan jumlah sampel dalam jendela ini. Lag keseluruhan merupakan posisi antrean, bukan selalu ukuran sampel. Hasil ini menunjukkan keberhasilan pemulihan dalam skenario yang diuji, bukan jaminan tidak pernah kehilangan data.

## 5. SS15: Pembuktian langsung Kafka dengan InfluxDB

Query dari file F2.flux dijalankan pada Data Explorer, bukan menggunakan rentang waktu relatif.

```flux
from(bucket: "pks_raw")
  |> range(start: 2026-12-21T15:52:10.527Z, stop: 2026-12-21T15:54:00.569Z)
  |> filter(fn: (r) => r._measurement == "sensor" and r._field == "value")
  |> keep(columns: ["_time", "device_id", "_value"])
  |> group()
  |> sort(columns: ["_time", "device_id"])
```

PowerShell membaca sampel pertama setelah pengurutan berdasarkan timestamp dan device_id.

| Parameter | Kafka (sampel.json) | InfluxDB (Data Explorer) |
|---|---|---|
| device_id | B01 | B01 |
| nilai | 2709,0 kg | 2709 kg |
| timestamp UTC | 2026-12-21T15:52:10.527Z | 2026-12-21T15:52:10.527Z |

Timestamp Kafka yang asli adalah 1797868330527 (milidetik Unix), setara 22:52:10.527 WIB pada 21 Desember 2026. Nilai 2709 dan 2709,0 setara numerik. ID, nilai hingga dua desimal, dan timestamp hingga milidetik cocok. Screenshot SS15 memperlihatkan hasil query dan PowerShell berdampingan. Validasi satu baris tersebut memperkuat hasil audit 138/138 pada SS14b.

## 6. Kendala, koreksi dan hasil uji ulang

| Kendala yang diamati | Penyelesaian | Hasil |
|---|---|---|
| py tidak dikenali dan Python biasa tidak ditemukan melalui PowerShell | Gunakan Anaconda Prompt dengan environment Python yang sesuai; setup memakai venv proyek | Dependency Python berhasil terpasang; pengujian berikutnya berjalan |
| Unduhan InfluxDB 2.10.3 menghasilkan HTTP 403 | Siapkan binary InfluxDB OSS v2.10.3 Windows secara manual sesuai lokasi yang didukung setup | UI InfluxDB v2.10.3 dapat diakses dan menerima data |
| Uji F2 awal gagal mencari batas.json, kemudian sampel.json | Pulihkan sink, lakukan ulang pencatatan awal, jeda, mulai, cek jeda, lanjut, dan cek pulih berurutan | F2.html lengkap; lag 0 dan 138/138 cocok |

Pada percobaan F2 yang gagal, lag sempat naik 66 lalu kembali 0, tetapi audit sampel tidak selesai. Bukti yang dipakai untuk hasil akhir adalah pengujian ulang yang lengkap, bukan percobaan gagal.

## 7. Keterbatasan dan rencana pengembangan

- Sensor dan aktuator masih virtual, dengan data sintetis.
- Satu broker Kafka dengan replikasi satu tidak menguji ketahanan terhadap kegagalan broker; uji F2 hanya menghentikan consumer sink.
- MQTT anonim dan listener lokal bukan rancangan siap produksi.
- Nilai pasti dari skenario individual atau waktu deteksi offline tidak disimpulkan melebihi bukti yang terlihat.
- Pengembangan selanjutnya: perangkat IoT fisik yang sesuai, autentikasi dan enkripsi, redundansi, pengujian gangguan yang lebih bervariasi serta verifikasi data terlambat.

## 8. Kesimpulan

Bukti SS01–SS15 memperlihatkan keberhasilan integrasi sensor virtual, MQTT, Kafka, database time-series, monitoring dan kontrol Node-RED pada lingkungan Windows Native. Pengujian pemulihan berhasil untuk 138 sampel yang diaudit, dengan lag kembali ke 0. Screenshot SS16 (finalisasi GitHub) dan SS17 (pengumpulan) merupakan tahapan dokumentasi setelah pengujian ini, sehingga belum dinyatakan selesai.

Kembali ke [README](../README.md) · [Desain sistem](desain.md) · [Referensi perintah](perintah.txt).
