# Desain Sistem Monitoring dan Kontrol Virtual Pabrik Kelapa Sawit

Atanasius Surya Gunadharma · 265314126 · Teknologi Mobile dan IoT A · Gasal 2026/2027

## 1. Tujuan dan ruang lingkup

Prototipe PKS virtual mengintegrasikan enam sensor sintetis, komunikasi MQTT, streaming Kafka, penyimpanan time-series InfluxDB, serta dashboard Node-RED. Sistem berjalan secara lokal pada Windows 11 tanpa Docker dan WSL. Pengujian mencakup monitoring, deteksi sensor offline, alert, kontrol aktuator dan pemulihan penyimpanan data ketika Kafka Sink berhenti sementara.

## 2. Arsitektur dan aliran data

![Arsitektur PKS](arsitektur.png)

1. Simulator menghasilkan pembacaan sensor dan perintah otomatis setiap 5 detik.
2. Mosquitto menerima telemetri, perintah dan status melalui MQTT.
3. Python Bridge memvalidasi telemetri dan meneruskannya ke topik Kafka `sensor-raw`.
4. Python Sink membaca Kafka dan menulis data ke InfluxDB sebelum commit offset.
5. InfluxDB menyimpan data mentah dan alert serta menjalankan agregasi per menit.
6. Node-RED menerima telemetri langsung dari MQTT dan menyajikan dashboard HTTP. Perintah operator dikirim kembali ke simulator melalui MQTT.

Jalur monitoring langsung MQTT tidak bergantung pada hidupnya sink. Karena itu, dashboard masih dapat menerima data selama sink berhenti, sedangkan bukti penyimpanan harus diperiksa terpisah di InfluxDB.

## 3. Sumber data sintetis

Data dibuat di [app/model.py](../app/model.py) dan dikirim oleh [app/simulator.py](../app/simulator.py). Rentang acuan berasal dari soal UAS. Gelombang dengan perbedaan fase dan gangguan kecil menyimulasikan perubahan suhu dan tekanan. Berat naik bertahap lalu kembali ke awal untuk meniru pergantian batch. Tidak digunakan dataset eksternal.

| ID | Lokasi | Jenis | Rentang normal simulasi |
|---|---|---|---|
| T01 | sterilizer1 | suhu | 120–135 °C |
| T02 | sterilizer2 | suhu | 120–135 °C |
| P01 | sterilizer1 | tekanan | 2,5–3,0 bar |
| P02 | sterilizer2 | tekanan | 2,5–3,0 bar |
| B01 | conveyor1 | berat | 800–3.000 kg |
| B02 | conveyor2 | berat | 800–3.000 kg |

Semua nilai dan aturan adalah parameter simulasi praktikum, bukan standar keselamatan operasi pabrik.

## 4. Kontrak komunikasi MQTT

| Topik | Arah dan fungsi |
|---|---|
| `pks/data/{lokasi}/{device_id}/{jenis}` | Simulator → broker → bridge dan Node-RED; telemetri |
| `pks/cmd/kipas`, `pks/cmd/alarm` | Perintah otomatis dari simulator atau manual dari Node-RED |
| `pks/status/kipas`, `pks/status/alarm` | Simulator mengirim mode, nilai dan timestamp aktuator |
| `pks/uji/skenario` | Node-RED meminta skenario uji |
| `pks/status/skenario` | Simulator mengirim status skenario |

Contoh topik: `pks/data/sterilizer1/T01/suhu`.

Contoh kontrak JSON (ilustrasi, bukan hasil ukur):

```json
{
  "device_id": "T01",
  "lokasi": "sterilizer1",
  "jenis": "suhu",
  "unit": "°C",
  "value": 128.42,
  "timestamp": 1798000000000,
  "alert": ""
}
```

Data memakai epoch Unix milidetik. Semua pesan proyek memakai QoS 1 dan retain false. QoS 0 tidak mengonfirmasi penerimaan, sedangkan QoS 2 menambah pertukaran pesan. QoS 1 memungkinkan pengiriman ulang, sehingga identitas sensor, timestamp asli, serta perintah ON/OFF absolut tetap penting. Konfirmasi penerimaan MQTT berbeda dari konfirmasi bahwa aktuator benar-benar berubah.

Contoh perintah `pks/cmd/kipas`:

```json
{"asal":"MANUAL","aksi":"ON"}
```

Contoh status (ilustrasi):

```json
{"mode":"MANUAL","nilai":"ON","timestamp":1798000000000}
```

## 5. Aturan kontrol dan skenario pengujian

| Aturan | Kondisi | Aksi otomatis | Rule alert |
|---|---|---|---|
| R1 | Suhu salah satu sterilizer > 135 °C | Kipas ON | SUHU_TINGGI |
| R2 | Tekanan salah satu sterilizer < 2,5 atau > 3,0 bar | Alarm ON | TEKANAN_LUAR |
| Normal | Tidak ada pelanggaran sesuai aturan | Aktuator terkait OFF | Tidak ada |

Mode manual mengunci setiap aktuator secara independen. Perintah otomatis tetap dapat dikirim, tetapi tidak mengubah aktuator yang sedang MANUAL. Memilih AUTO mengaktifkan kembali kontrol otomatis pada siklus berikutnya. Tiap sampel pelanggaran dicatat sebagai alert; tidak ada penggabungan insiden.

| Tombol dashboard | Kode | Perilaku |
|---|---|---|
| Normal | NORMAL | Semua sensor kembali ke simulasi normal |
| T01 panas | PANAS | T01 melebihi 135 °C |
| P02 tinggi | TINGGI | P02 melebihi 3,0 bar |
| P02 rendah | RENDAH | P02 di bawah 2,5 bar |
| Ganda | GANDA | T01 panas dan P02 tinggi bersamaan |
| Putus B02 | PUTUS | Simulator tidak mengirim B02 sampai skenario diubah |

## 6. Kafka dan mekanisme penyimpanan

Bridge di [app/bridge.py](../app/bridge.py) memvalidasi kecocokan topic, ID, lokasi, jenis, unit, nilai numerik dan timestamp. Rule alert dihitung ulang. Data tidak valid ditolak, sedangkan data valid dikirim ke Kafka dengan `device_id` sebagai key.

| Parameter | Konfigurasi |
|---|---|
| Topic | sensor-raw |
| Partisi | 3 |
| Faktor replikasi | 1 |
| Retensi log | 24 jam (konfigurasi broker) |
| Consumer group | pks-sink |
| Producer | acks=all, idempotence aktif |
| Consumer | Commit offset manual setelah penulisan berhasil |

Urutan berlaku dalam satu partisi. Dengan jumlah partisi tetap, key yang sama diarahkan secara konsisten; perangkat berbeda dapat berbagi partisi. Bridge mengakui pesan MQTT valid setelah Kafka mengonfirmasi pengiriman. Producer idempotent membantu mengurangi duplikasi pada retry Kafka, tetapi tidak menjamin exactly-once lintas komponen.

Sink di [app/sink.py](../app/sink.py) menulis data ke InfluxDB lalu melakukan commit sinkron. Jika proses mati setelah penulisan tetapi sebelum commit, pesan dapat terbaca ulang. Titik yang memiliki measurement, tag set dan timestamp sama ditulis kembali pada identitas yang sama. Tidak ada jaminan exactly-once end-to-end ataupun toleransi kegagalan broker tunggal.

## 7. Model data InfluxDB

Organisasi: `pks`.

| Bucket | Isi | Retensi |
|---|---|---|
| pks_raw | Telemetri dan alert mentah | 7 hari |
| pks_1m | Rerata sensor per menit | 30 hari |

| Measurement | Tag | Field |
|---|---|---|
| sensor (pks_raw) | device_id, lokasi, jenis | value (float), unit (string) |
| alert (pks_raw) | device_id, lokasi, jenis | value (float), unit (string), rule (string) |
| sensor (pks_1m) | device_id, lokasi, jenis | value (hasil mean) |

Waktu sumber dipertahankan dalam milidetik saat penulisan. Query dan laporan audit menggunakan UTC; dashboard menampilkan waktu lokal WIB dalam pengujian di Yogyakarta.

Task [pks-mean-1m](../influx/rerata.flux) berjalan setiap menit dengan offset 10 detik, menghitung ulang rentang 10 menit terakhir dan merata-ratakan field value per seri dalam jendela satu menit. Jendela kosong tidak dihasilkan. Timestamp rerata adalah akhir jendela. Data yang sangat terlambat dan berada di luar rentang penghitungan memerlukan backfill manual. Rerata suhu, tekanan, dan berat tidak dicampur menjadi satu nilai.

## 8. Dashboard Node-RED

Flow [nodered/flows.json](../nodered/flows.json) memakai node inti MQTT, Function, Template dan HTTP.

| Endpoint | Fungsi |
|---|---|
| GET /pks | Mengirim halaman dashboard HTML |
| GET /pks/data | Mengirim data, status dan alert terkini |
| POST /pks/perintah | Memvalidasi dan meneruskan perintah operator melalui MQTT |

Browser mengambil data setiap detik. Flow menyimpan maksimum 30 sampel per ID, rentang visual 120 detik, dan enam alert terkini. Sensor ditandai offline setelah lebih dari 15 detik tanpa pembacaan baru; status online menandakan keterbaruan data, bukan status keselamatan alat.

## 9. Layanan Windows Native

[app/kelola.py](../app/kelola.py) mengelola urutan startup dan penghentian delapan proses.

| Proses | Port lokal |
|---|---|
| ZooKeeper | 2181 |
| Kafka | 9092 |
| Mosquitto | 1884 |
| InfluxDB | 8086 |
| Node-RED | 1880 |
| Bridge | — |
| Sink | — |
| Simulator | — |

Listener layanan terikat pada loopback 127.0.0.1. PID dan log ada di `.lokal/`. Konfigurasi Kafka dan ZooKeeper memakai data proyek terpisah dari praktik lama. Node-RED memakai folder pengguna `.lokal/red`. Setup membuat `.venv` dan menyiapkan konfigurasi serta kredensial lokal. `.env` menyimpan password dan token, sedangkan username awal InfluxDB adalah `mahasiswa`. File tersebut tidak boleh dipublikasikan.

## 10. Rancangan pengujian F2

1. Pemeriksaan awal dilakukan ketika sink aktif, sistem Normal dan lag rendah.
2. Pengelola menandai permintaan jeda. Sink menyelesaikan pesan yang sedang diproses, menutup consumer, lalu keluar; proses lain tetap hidup.
3. Pemeriksaan mulai merekam offset akhir setiap partisi ke `bukti/batas.json`.
4. Saat jeda selesai, pembaca audit merekam offset akhir baru dan membaca interval offset [awal, akhir) per partisi dengan assignment tersendiri. Pembaca audit tidak mengubah posisi consumer group pks-sink.
5. Data unik disimpan di `bukti/sampel.json`. `bukti/F2.flux` menggunakan rentang UTC dari timestamp minimum hingga maksimum ditambah satu milidetik (batas stop eksklusif).
6. Setelah sink aktif kembali, data Kafka dibandingkan dengan InfluxDB menurut kombinasi ID, timestamp milidetik dan nilai dua desimal. Lag dan kecocokan dilaporkan di `bukti/F2.html`.

Lag mencakup posisi seluruh antrean, termasuk pesan sebelum batas sampel. Oleh karena itu, lag total tidak selalu sama dengan jumlah data unik yang diaudit. Pengujian bukan pembuktian kehilangan data mustahil pada semua kondisi.

Hasil aktual implementasi, termasuk pemulihan 138/138 sampel, dibahas dalam [catatan pengujian](pengujian.md). Gunakan [referensi perintah](perintah.txt) untuk menjalankan sistem.

## 11. Batasan dan pengembangan

Proyek merupakan prototipe lokal dengan data sintetis, satu broker, MQTT lokal anonim dan kontrol virtual. Tidak untuk mengendalikan perangkat industri nyata. Pengembangan selanjutnya dapat mencakup perangkat fisik yang sesuai, autentikasi MQTT, TLS, redundansi broker, penyimpanan jangka panjang dan pengujian berbagai mode kegagalan.

Kembali ke [README utama](../README.md).
