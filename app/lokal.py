"""Jalur relatif terhadap folder proyek, termasuk bila dipanggil lewat terminal lain."""
from pathlib import Path
import json
import os
import time
import secrets
import socket

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".lokal"
OUT, FLUX, LOG = ROOT/"bukti", ROOT/"influx", LOCAL/"log"
STATE, PAUSE, STOP = LOCAL/"status.json", LOCAL/"jeda", LOCAL/"selesai"
ENV, CONFIG = ROOT/".env", LOCAL/"alat.json"
PORTS = {"zookeeper":2181, "kafka":9092, "mqtt":1884, "influx":8086, "nodered":1880}
HOST="127.0.0.1"
URL="http://127.0.0.1:8086"
DASH="http://127.0.0.1:1880/pks"

def folders():
    for d in (LOCAL,OUT,LOG,ROOT/"laporan",LOCAL/"data"/"influx",LOCAL/"data"/"kafka",
              LOCAL/"data"/"zookeeper", LOCAL/"red", LOCAL/"bin"):
        d.mkdir(exist_ok=True,parents=True)

def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))

def save(file,obj):
    tmp=file.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")
    for _ in range(10):
        try:
            os.replace(tmp,file)
            return
        except PermissionError:
            time.sleep(.05)
    os.replace(tmp,file)

def credentials(create=False):
    if create and not ENV.exists():
        if (LOCAL/"data"/"influx"/"influxd.bolt").exists():
            raise RuntimeError("Database sudah ada. Pulihkan .env lama, jangan menimpa data.")
        with ENV.open("x",encoding="ascii") as f:
            f.write("PKS_PASS="+secrets.token_hex(12)+"\nPKS_TOKEN="+secrets.token_urlsafe(48)+"\n")
    if not ENV.exists():
        raise RuntimeError(".env belum ada. Jalankan setup.bat.")
    values=dict(x.strip().split("=",1) for x in ENV.read_text(encoding="utf-8-sig").splitlines()
                if "=" in x and not x.startswith("#"))
    if not all(values.get(k) for k in ("PKS_PASS","PKS_TOKEN")):
        raise RuntimeError("Isi .env tidak lengkap.")
    return values

def listening(port):
    try:
        with socket.create_connection((HOST,port),timeout=.5):
            return True
    except OSError:
        return False

def state():
    try:
        obj=read(STATE)
        if time.time()-obj["heartbeat"]<12:
            return obj
    except (OSError,KeyError,ValueError):
        pass
    return {}
