"""Uji F2 menghentikan hanya proses ini. Jangan ganti GROUP di tengah uji."""
import json
import signal
import time
from confluent_kafka import Consumer
from model import line, SERVER, TOPIC, GROUP
from db import setup, write

run=True
def stop(*args):
    global run
    run=False

signal.signal(signal.SIGTERM,stop)
signal.signal(signal.SIGINT,stop)
while run:
    try:
        setup()
        break
    except Exception as err:
        print("Menunggu inisialisasi InfluxDB",err)
        time.sleep(4)
c=Consumer({"bootstrap.servers":SERVER,"group.id":GROUP,"auto.offset.reset":"earliest",
            "enable.auto.commit":False,"enable.auto.offset.store":False})
c.subscribe([TOPIC])
try:
    while run:
        m=c.poll(1)
        if m is None:
            continue
        if m.error():
            raise RuntimeError(m.error())
        r=json.loads(m.value())
        # Jika HTTP gagal, proses keluar. Compose memulai ulang dari offset tersimpan.
        write(line(r))
        offsets=c.commit(message=m,asynchronous=False)
        if any(tp.error for tp in offsets):
            raise RuntimeError(offsets)
        print("SIMPAN",r["device_id"],r["timestamp"],"p",m.partition(),
              "offset",m.offset(),r["alert"] or "NORMAL")
finally:
    c.close()
