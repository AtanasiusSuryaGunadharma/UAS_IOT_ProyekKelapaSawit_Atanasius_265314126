# Sistem Monitoring dan Kontrol Virtual Pabrik Kelapa Sawit Berbasis IoT

Proyek UAS Teknologi Mobile dan IoT — Windows 11 Native (tanpa Docker dan tanpa WSL).

## Identitas mahasiswa

| Informasi | Keterangan |
|---|---|
| Nama | Atanasius Surya Gunadharma |
| NPM | 265314126 |
| Kelas | A |
| Mata kuliah | Teknologi Mobile dan IoT |
| Institusi | Universitas Atma Jaya Yogyakarta |
| Semester | Gasal 2026/2027 |

## Deskripsi proyek

Proyek ini merupakan prototipe monitoring dan kontrol virtual pabrik kelapa sawit (PKS). Sistem membaca enam aliran sensor virtual untuk suhu, tekanan, dan berat Tandan Buah Segar (TBS), menampilkan tren serta peringatan, dan mengendalikan kipas pendingin dan alarm tekanan secara otomatis maupun manual.

Data dikirim melalui MQTT, diteruskan ke Kafka, lalu disimpan di InfluxDB oleh Kafka Sink. Node-RED menyediakan dashboard monitoring serta kontrol aktuator virtual. Proyek juga menguji pemulihan data ketika sink dihentikan sementara.

Seluruh layanan berjalan secara lokal di Windows, tanpa Docker dan tanpa WSL. Data berasal dari simulasi, bukan perangkat fisik di pabrik.

## Arsitektur sistem

![Arsitektur PKS](docs/arsitektur.png)

Aliran data utama: simulator → Mosquitto MQTT → Python Bridge → Apache Kafka → Python Sink → InfluxDB.

Node-RED menerima data dan status melalui MQTT, menampilkan dashboard melalui HTTP, serta mengirim perintah kontrol dan skenario pengujian kembali melalui MQTT.

Baca [desain sistem](docs/desain.md) untuk penjelasan lebih lanjut.

## Sensor dan aktuator

| ID | Sensor | Lokasi | Rentang normal simulasi |
|---|---|---|---|
| T01 | Suhu | Sterilizer 1 | 120–135 °C |
| T02 | Suhu | Sterilizer 2 | 120–135 °C |
| P01 | Tekanan | Sterilizer 1 | 2,5–3,0 bar |
| P02 | Tekanan | Sterilizer 2 | 2,5–3,0 bar |
| B01 | Berat TBS | Conveyor 1 | 800–3.000 kg |
| B02 | Berat TBS | Conveyor 2 | 800–3.000 kg |

- Interval pembacaan sensor: 5 detik; tren dashboard: 120 detik.
- Sensor ditandai offline setelah lebih dari 15 detik tanpa data.
- Kipas pendingin menyala otomatis apabila suhu melebihi 135 °C.
- Alarm tekanan menyala otomatis apabila tekanan berada di luar 2,5–3,0 bar.
- Kedua aktuator dapat diatur manual dengan ON/OFF atau dikembalikan ke mode AUTO.

Rentang dan aturan di atas merupakan parameter simulasi praktikum, bukan standar keselamatan operasi pabrik.

## Teknologi yang digunakan

| Komponen | Fungsi / versi proyek |
|---|---|
| Windows 11 x64 | Lingkungan eksekusi lokal |
| Python | 3.11, 3.12 atau 3.13 x64; Anaconda opsional |
| Paho MQTT | 2.1.0, komunikasi MQTT |
| Confluent Kafka Python | 2.8.2, producer dan consumer |
| Eclipse Mosquitto | Broker MQTT 2.x, QoS 1 |
| Apache Kafka | 3.9.1 (Scala 2.13), topic `sensor-raw`, 3 partisi |
| Apache ZooKeeper | Koordinasi broker Kafka |
| Java | JDK 17 x64 |
| InfluxDB OSS | Versi 2; pengujian menggunakan 2.10.3 |
| Node.js dan npm | Menjalankan Node-RED; disarankan LTS 22 atau 24 |
| Node-RED | 4.1.7, dashboard dan kontrol |
| Git dan GitHub | Version control dan dokumentasi |

## Struktur proyek

```text
app/                 # Simulator, bridge, sink, pengelola, dan pengujian Python
config/              # Konfigurasi layanan lokal
docs/                # Arsitektur, desain, catatan pengujian dan referensi perintah
influx/              # Query Flux dan konfigurasi agregasi
nodered/flows.json   # Flow monitoring dan kontrol Node-RED
prasyarat.bat        # Persiapan alat (jika diperlukan)
setup.bat            # Persiapan dependensi dan konfigurasi lokal
start.bat            # Menjalankan seluruh layanan proyek
pks.bat              # Pemeriksaan, pengujian dan kontrol layanan
uji-f2.bat           # Pengujian pemulihan Kafka Sink
stop.bat             # Menghentikan layanan proyek
```

Folder `.lokal/`, `.venv/`, `bukti/`, `laporan/` dan file `.env` merupakan berkas lokal, bukan prasyarat yang harus diunduh dari GitHub.

## Menjalankan dari nol dalam lima perintah

Mulai di Windows PowerShell pada Windows 11 x64 dengan Git, akses internet dan WinGet bila diperlukan untuk memasang prasyarat. Jalankan satu baris setiap kali:

```powershell
git clone https://github.com/AtanasiusSuryaGunadharma/UAS_IOT_ProyekKelapaSawit_Atanasius_265314126.git pks-win
Set-Location .\pks-win
.\prasyarat.bat
.\setup.bat
.\start.bat
```

Perintah ketiga menawarkan pemasangan alat yang belum tersedia. Pilih N untuk alat yang sudah tersedia. Jika PATH berubah setelah instalasi, buka kembali terminal di folder `pks-win`, kemudian jalankan setup dan start. Jika semua prasyarat sudah terpasang, lewati `prasyarat.bat`. Untuk paket ZIP, ekstrak terlebih dahulu dan buka folder yang langsung memuat `setup.bat`.

Biarkan terminal pertama terbuka. Tunggu **PKS SIAP** dan sedikitnya dua siklus sensor (sekitar 10 detik).

### Alamat layanan lokal

| Layanan | Alamat / port |
|---|---|
| Dashboard PKS | [127.0.0.1:1880/pks](http://127.0.0.1:1880/pks) |
| Editor Node-RED | [127.0.0.1:1880](http://127.0.0.1:1880/) |
| InfluxDB | [127.0.0.1:8086](http://127.0.0.1:8086/) |
| Mosquitto MQTT | 127.0.0.1:1884 |
| Kafka | 127.0.0.1:9092 |
| ZooKeeper | 127.0.0.1:2181 |

Login InfluxDB dengan username `mahasiswa` dan nilai `PKS_PASS` pada file `.env` lokal yang disiapkan proyek. Jangan membagikan password atau token.

## Persiapan bila alat belum tersedia

- Pasang [Git for Windows](https://git-scm.com/install/windows), [Temurin JDK 17 x64](https://adoptium.net/temurin/releases/?version=17), [Node.js LTS 22 atau 24](https://nodejs.org/en/download) dengan npm, [Python 3.12 x64](https://www.python.org/downloads/windows/) atau Python 3.11/3.13, dan [Mosquitto 2 x64](https://mosquitto.org/download/).
- Jika memakai Anaconda, aktifkan environment dengan Python yang cocok dan jalankan setup dari Anaconda Prompt. Pada pengujian proyek ini digunakan environment `iot-mobile` dengan Python 3.11.16. Nama environment tidak wajib sama.
- Setup membuat lingkungan Python `.venv` dan memasang Node-RED 4.1.7 lokal. Folder pengguna Node-RED khusus berada di `.lokal/red`, dengan flow utama di `nodered/flows.json`. Tidak diperlukan instalasi palet tambahan.
- Kafka memakai binary yang valid dari `C:\Kafka` atau `.lokal/bin/kafka` jika terdapat `libs\kafka_2.13-3.9.1.jar` dan `config\zookeeper.properties`. Jika tidak ditemukan, setup mengunduh [Kafka 3.9.1](https://archive.apache.org/dist/kafka/3.9.1/), memeriksa SHA-512, dan menempatkannya di `.lokal/bin/kafka`. Jika unduhan gagal, ekstrak binary secara manual agar folder `libs` dan `config` berada tepat di direktori tersebut. Variabel lingkungan `PKS_KAFKA_HOME` dapat menunjuk direktori lain.
- Gunakan [InfluxDB OSS 2 untuk Windows](https://docs.influxdata.com/influxdb/v2/install/). Setup mencari `.lokal/bin/influxd.exe`, `C:\Program Files\InfluxData\influxdb\influxd.exe`, atau `C:\InfluxDB\influxd.exe`. Jika belum tersedia, setup mencoba mengunduh server 2.10.3 dari InfluxData. Jika gagal, letakkan binary resmi `influxd.exe` versi 2 di `.lokal/bin` atau atur variabel `PKS_INFLUXD`.
- Untuk lokasi Mosquitto khusus, isi variabel `PKS_MOSQUITTO` dengan jalur lengkap `mosquitto.exe`. Jalankan kembali setup setelah mengganti lokasi binary; hentikan sistem dahulu bila masih berjalan.
- Pastikan port loopback 2181, 9092, 1884, 8086 dan 1880 bebas sebelum startup. Jangan menjalankan layanan kedua secara manual. Port 1883 dapat tetap dipakai oleh Mosquitto lama.
- Pengelola menggunakan kelas server ZooKeeper dan Kafka dari distribusi Kafka melalui JDK 17; file konfigurasi dan data praktikum lama tidak ditulis.
- File `.env` dan folder `.lokal/data` berpasangan. Lindungi keduanya dengan izin akun Windows. Hindari menjalankan dua salinan proyek pada port yang sama.

### Penyimpanan InfluxDB

Organisasi: `pks`.

| Bucket | Isi | Retensi |
|---|---|---|
| `pks_raw` | Pembacaan sensor dan alert | 7 hari |
| `pks_1m` | Agregasi rerata sensor per menit | 30 hari |

Task `pks-mean-1m` dijalankan setiap menit dengan offset 10 detik.

## Pengujian setelah startup

Buka terminal kedua di folder proyek yang sama. Berikut referensi pemeriksaan setelah semua layanan aktif.

| Perintah atau pilihan | Pemeriksaan |
|---|---|
| `.\pks.bat status` dan `.\pks.bat log sink` | Delapan proses aktif dan baris SIMPAN |
| `.\pks.bat tes` dan `.\pks.bat mqtt` | Unit test serta payload JSON dari enam sensor dalam kondisi Normal |
| `.\pks.bat topic` dan `.\pks.bat log bridge` | Tiga partisi, key sensor dan peningkatan offset Kafka |
| `.\pks.bat kendali` | Perintah dan balasan MQTT; klik ON, OFF, AUTO pada masing-masing aktuator. Ctrl+C menutup pendengar |
| Putus B02, Normal, T01 panas, P02 tinggi, P02 rendah, Ganda | Uji deteksi offline, alert suhu/tekanan dan kontrol; kembalikan ke Normal |
| `.\pks.bat cek rekap` | Sesudah dua menit lengkap dan uji alert, buka `bukti/F3.html` dan `bukti/F5.html` |
| `.\uji-f2.bat` | Pada kondisi 6/6 Normal, AUTO dan sink stabil, hentikan hanya sink selama 60 detik lalu pulihkan. Buka `bukti/F2.html` dan jalankan query `bukti/F2.flux` di Data Explorer |
| `.\pks.bat lanjut` lalu `.\pks.bat cek pulih` | Pemulihan jika sink tertinggal dalam keadaan jeda dan sampel sudah direkam. Periksa kembali F2.html |
| `.\stop.bat` | Hentikan proses milik proyek saja; mulai kembali dengan start.bat |

Simpan bukti lokal sebelum mengulangi pengujian. Gunakan [referensi perintah](docs/perintah.txt) untuk urutan pengujian lengkap.

## Hasil pengujian aktual

Pengujian utama dilakukan pada 21 Desember 2026. Ringkasan berikut diambil dari hasil praktikum SS01–SS15 yang telah diperiksa.

| Bukti | Pengujian | Hasil aktual |
|---|---|---|
| SS01–02 | Prasyarat dan startup | Layanan Windows lokal berhasil dijalankan |
| SS03 | Unit test dan MQTT | 5/5 unit test berhasil; 6 sensor menggunakan QoS 1 |
| SS04a–04b | Kafka | Topic sensor-raw terdiri dari 3 partisi; offset pesan bertambah |
| SS05 | Penyimpanan data | Data keenam sensor tersedia di pks_raw |
| SS06a–06b | Retensi dan task | Retensi 7 dan 30 hari; task aktif, 9 eksekusi yang terlihat berstatus success |
| SS07 | Agregasi | Empat pasang rerata per menit T01 cocok, selisih absolut 0 |
| SS08–09 | Flow dan dashboard | MQTT connected; 6/6 sensor online dalam kondisi Normal |
| SS10 | Sensor offline | 5/6 sensor online; B02 ditandai offline pada skenario Putus B02 |
| SS11a–11b | Kontrol manual | Kipas MANUAL/ON dan alarm MANUAL/OFF; status dikonfirmasi via MQTT |
| SS12 | Kontrol otomatis | T01 = 139,83 °C dan P02 = 3,21 bar; kedua aktuator AUTO/ON pada skenario Ganda |
| SS13 | Penyimpanan alert | Rule SUHU_TINGGI dan TEKANAN_LUAR tersedia di InfluxDB |
| SS14a–14b | Pemulihan sink | Total lag saat jeda 155, kembali menjadi 0 setelah pemulihan; 138/138 sampel cocok |
| SS15 | Validasi Kafka–InfluxDB | ID, nilai dan timestamp sampel B01 cocok |

### Detail pengujian pemulihan Kafka Sink (F2)

| Tahap | Lag P0/P1/P2 | Total lag | Cocok/unik |
|---|---|---:|---:|
| Awal | 0/0/0 | 0 | - |
| Mulai | 0/9/8 | 17 | - |
| Jeda | 0/78/77 | 155 | 0/138 |
| Pulih | 0/0/0 | 0 | 138/138 |

Pengujian manual menggunakan rentang waktu data UTC dari `2026-12-21T15:52:10.527Z` (inklusif) sampai `2026-12-21T15:54:00.569Z` (eksklusif). Tahap mulai sampai pemeriksaan jeda berlangsung sekitar 112 detik, bukan 60 detik seperti contoh pengujian otomatis.

| Sensor | Data unik Kafka | Cocok saat jeda | Cocok setelah pemulihan |
|---|---:|---:|---:|
| T01 | 23 | 0 | 23 |
| T02 | 23 | 0 | 23 |
| P01 | 23 | 0 | 23 |
| P02 | 23 | 0 | 23 |
| B01 | 23 | 0 | 23 |
| B02 | 23 | 0 | 23 |
| **Total** | **138** | **0** | **138** |

Seluruh 138 sampel unik yang diperiksa berhasil ditemukan di InfluxDB setelah sink aktif kembali. Lag sudah mencapai 17 pada tahap mulai, sehingga total lag 155 bukan jumlah sampel baru. Hasil kesesuaian 100% berlaku untuk jendela dan sampel yang diuji, bukan jaminan tidak akan terjadi kehilangan data dalam seluruh kondisi.

### Detail validasi data Kafka dengan InfluxDB (SS15)

| Parameter | Kafka (sampel.json) | InfluxDB (F2.flux) |
|---|---|---|
| ID perangkat | B01 | B01 |
| Nilai berat | 2709,0 kg | 2709 kg |
| Timestamp UTC | 2026-12-21T15:52:10.527Z | 2026-12-21T15:52:10.527Z |

Timestamp Unix asli dari Kafka adalah `1797868330527` milidetik. Setelah dikonversi ke UTC, ID sensor, nilai hingga dua desimal, dan timestamp hingga milidetik cocok dengan hasil query InfluxDB.

## Kendala dan penyelesaian

- Python belum terdeteksi pada PowerShell biasa. Pengujian dilanjutkan menggunakan Anaconda Prompt dengan Python 3.11.
- Unduhan otomatis InfluxDB mengalami HTTP 403. Binary InfluxDB OSS 2.10.3 disiapkan secara manual, lalu setup dapat diselesaikan.
- Pengujian F2 pertama gagal menyusun laporan karena `batas.json` dan `sampel.json` belum tersedia. Pengujian diulang dengan urutan pencatatan batas, jeda, pengambilan sampel dan pemulihan yang lengkap. Hasil uji ulang menunjukkan 138/138 sampel cocok.

## Keamanan dan keterbatasan

- Jangan unggah `.env`, token, password, `.lokal/`, database, `.venv/`, binary instalasi, atau backup pengujian ke GitHub.
- Simpan laporan dan bukti mentah secara lokal; screenshot yang dibagikan harus bebas kredensial dan informasi pribadi yang tidak diperlukan.
- Broker Kafka tunggal dan MQTT lokal anonim digunakan untuk simulasi. Sistem tidak ditujukan untuk akses publik atau pengendalian peralatan pabrik.
- Pengembangan berikutnya dapat mencakup sensor fisik, autentikasi dan enkripsi komunikasi, broker Kafka dengan redundansi, serta pengujian gangguan yang lebih luas.

## Dokumentasi proyek

- [Desain dan arsitektur sistem](docs/desain.md)
- [Catatan hasil pengujian](docs/pengujian.md)
- [Referensi perintah praktikum](docs/perintah.txt)
- [Flow Node-RED](nodered/flows.json)

## Kesimpulan

Prototipe PKS virtual berhasil menjalankan simulasi sensor, komunikasi MQTT, streaming Kafka, penyimpanan dan agregasi InfluxDB, monitoring Node-RED, deteksi alert, kontrol aktuator, dan pemulihan data pada skenario penghentian sementara Kafka Sink yang diuji. Hasil tersebut menunjukkan bahwa integrasi komponen IoT dapat dijalankan secara lokal menggunakan Windows Native tanpa Docker.
