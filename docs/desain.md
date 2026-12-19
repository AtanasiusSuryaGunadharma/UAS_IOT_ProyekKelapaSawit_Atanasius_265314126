# Desain PKS virtual

![Arsitektur](arsitektur.png)

## Sumber dan MQTT

Data sintetis dibentuk sendiri oleh app/model.py dan dikirim app/simulator.py setiap 5 detik. Rentang mengacu pada soal UAS halaman 1. Dua gelombang dengan perbedaan fase dan gangguan kecil mewakili perubahan suhu dan tekanan. Berat naik bertahap lalu kembali ke awal untuk meniru pergantian batch. Ini penyederhanaan untuk pengujian perangkat lunak. Tidak ada dataset eksternal.

| ID | Lokasi | Jenis | Acuan normal |
|---|---|---|---|
| T01, T02 | sterilizer1, sterilizer2 | suhu | 120 sampai 135 °C |
| P01, P02 | sterilizer1, sterilizer2 | tekanan | 2,5 sampai 3,0 bar |
| B01, B02 | conveyor1, conveyor2 | berat | 800 sampai 3000 kg |

- Data memakai pks/data/{lokasi}/{device_id}/{jenis}. Contoh topik pks/data/sterilizer1/T01/suhu.
- Contoh kontrak JSON, bukan hasil pengujian.

```json
{"device_id":"T01","value":128.42,"unit":"°C","timestamp":1798000000000,"lokasi":"sterilizer1","jenis":"suhu","alert":""}
```

- Perintah pks/cmd/{kipas|alarm} membawa misalnya {"asal":"MANUAL","aksi":"ON"}. Aksi AUTO mengaktifkan kembali aturan pada siklus berikutnya. Status pks/status/{kipas|alarm} membawa mode, nilai dan timestamp. Skenario uji masuk melalui pks/uji/skenario dan dikonfirmasi di pks/status/skenario.
- Semua memakai QoS 1, retain false. QoS 0 tidak mengonfirmasi penerimaan. QoS 2 menambah pertukaran pesan. QoS 1 dapat mengirim ulang, jadi gunakan perintah status absolut dan data dengan ID serta waktu asli. Konfirmasi penerimaan MQTT berbeda dari konfirmasi aksi.
- R1 suhu >135 °C pada salah satu unit meminta kipas ON. R2 tekanan <2,5 atau >3,0 bar pada salah satu unit meminta alarm ON. Saat normal, aturan meminta OFF. Manual mengunci tiap aktuator sampai AUTO dipilih. Tiap sampel pelanggaran dicatat, tanpa penggabungan insiden. Ini simulasi, bukan aturan keselamatan industri.

## Kafka dan InfluxDB

Bridge memvalidasi data dan menggunakan device_id sebagai key sensor-raw. Tiga partisi, replika satu, retensi log 24 jam. Urutan berlaku dalam satu partisi dengan jumlah partisi tetap. Perangkat berbeda dapat berada di partisi sama. Sink grup pks-sink menulis ke InfluxDB sebelum commit offset. Jika mati sesudah tulis tetapi sebelum commit, pesan bisa terbaca ulang. Titik dengan measurement, tag dan waktu yang sama ditulis kembali ke identitas yang sama. Tidak ada jaminan exactly-once lintas komponen.

Bucket pks_raw memiliki retensi 7 hari. Measurement sensor bertag device_id, lokasi, jenis dan field value (float), unit (string). Measurement alert memiliki tag sama dan tambahan field rule (string). Waktu sumber UTC dalam milidetik. Task pks-mean-1m menghitung ulang 10 menit terakhir per menit dengan offset 10 detik ke pks_1m (retensi 30 hari). Hanya value dari sensor yang dirata-ratakan per seri. Waktu pada rerata adalah akhir jendela. Backfill manual diperlukan untuk data sangat terlambat.

## Dashboard

Flow di nodered/flows.json memakai node inti MQTT, Function, Template dan HTTP. Browser memuat GET /pks, mengambil GET /pks/data setiap detik dan mengirim POST /pks/perintah. Riwayat maksimum 30 sampel per ID, rentang visual 120 detik, enam alert terkini. Status offline jika tidak ada pembacaan baru lebih dari 15 detik. Jalur langsung MQTT tetap bekerja saat sink mati. Bukti penyimpanan diperiksa terpisah di InfluxDB.
