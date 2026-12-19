"""Perintah pengguna untuk start, diagnosis dan uji pemulihan."""
from collections import deque
import json
import os
import sys
import time
from lokal import ROOT,LOG,PORTS,PAUSE,STOP,OUT,HOST,DASH,STATE,state,listening,folders
from kelola import start,require,http_ok
from model import TOPIC, SERVER, GROUP, DEV
import cek

def active():
    s=state()
    if s.get("stage")!="aktif":
        raise RuntimeError("Buka start.bat dan tunggu PKS SIAP di terminal pertama.")
    return s

def status():
    s=state()
    print("Pengelola:",s.get("stage","belum aktif"),"  PID:",s.get("pid","-"))
    for k in list(PORTS)+["bridge","sink","simulator"]:
        pid=s.get("active",{}).get(k,"-")
        port=PORTS.get(k)
        value=("mendengar" if listening(port) else "tertutup") if port else ""
        print(f"{k:11} PID {str(pid):>7}  {str(port or '-'):>5} {value}")
    print("Dashboard",DASH,"OK" if http_ok(DASH) else "belum tersedia")
    print("Jeda sink",PAUSE.exists())

def pause():
    s=active()
    if not all(k in s["active"] for k in ("sink","simulator","bridge","kafka")):
        raise RuntimeError("Belum siap atau sink sudah berhenti. Periksa status.")
    PAUSE.touch()
    require(lambda:state().get("paused") and "sink" not in active()["active"],35,"sink belum keluar")
    print("Sink berhenti. Broker, bridge dan simulator tetap berjalan.")

def resume():
    PAUSE.unlink(missing_ok=True)
    active()
    require(lambda:not state().get("paused",True) and "sink" in active()["active"],25,"sink")
    print("Sink kembali berjalan. Periksa SIMPAN pada log.")

def check(mode):
    s=active()
    if mode in ("mulai","jeda"):
        if "sink" in s["active"] or not s["paused"]:
            raise RuntimeError("Hentikan sink dengan pks.bat jeda dahulu.")
    elif mode in ("awal","pulih") and "sink" not in s["active"]:
        raise RuntimeError("Sink belum hidup. Jalankan pks.bat lanjut.")
    cek.main(mode)

def sample():
    active()
    import urllib.request
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(DASH+"/data",timeout=5) as r:
        data=json.load(r)
    if data["states"].get("skenario",{}).get("nilai")!="NORMAL" or not all(
      data["data"].get(k) and data["now"]-data["data"][k][-1]["seen"]<=15000 for k in DEV):
        raise RuntimeError("Pilih Normal. Tunggu 6/6 online.")
    check("awal")
    if sum(cek.summary["lag"])>12:
        raise RuntimeError("Lag awal masih tinggi. Periksa sink, tunggu lalu ulangi.")
    try:
        pause()
        check("mulai")
        for x in range(60,0,-10):
            print("Sisa jeda",x,"detik. Ambil SS14a sekarang.")
            time.sleep(10)
        check("jeda")
    finally:
        resume()
    print("Tunggu 25 detik untuk pemulihan")
    time.sleep(25)
    check("pulih")
    print("Buka bukti/F2.html. Periksa kecocokan dan lag.")

def mqtt_watch(control):
    import paho.mqtt.client as mqtt
    got=set()
    topics=["pks/cmd/+","pks/status/+"] if control else ["pks/data/+/+/+"]
    def message(client,userdata,m):
        d=json.loads(m.payload)
        if not control:
            if d["device_id"] in got:
                return
            got.add(d["device_id"])
        print(m.topic,"QoS",m.qos)
        print(json.dumps(d,ensure_ascii=False,separators=(",",":")))
    c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_message=message
    c.connect(HOST,PORTS["mqtt"],60)
    c.subscribe([(t,1) for t in topics])
    limit=time.monotonic()+25
    try:
        while control or (time.monotonic()<limit and len(got)<6):
            if c.loop(timeout=1)!=mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError("Koneksi MQTT terputus.")
    finally:
        c.disconnect()
    if not control and set(DEV)!=got:
        raise RuntimeError("Belum terlihat: "+str(set(DEV)-got))

def show_topic():
    from confluent_kafka.admin import AdminClient
    meta=AdminClient({"bootstrap.servers":SERVER}).list_topics(timeout=12)
    item=meta.topics[TOPIC]
    print("TOPIC",TOPIC,"PARTISI",len(item.partitions),"GRUP",GROUP)
    for p,x in sorted(item.partitions.items()):
        print("partisi",p,"leader",x.leader,"replika",x.replicas)
    if len(item.partitions)!=3:
        raise RuntimeError("Topik harus tiga partisi. Cek proyek dan broker.")

def main(args):
    os.chdir(ROOT)
    folders()
    cmd=args[0] if args else "bantuan"
    if cmd=="start":
        start()
    elif cmd=="stop":
        active()
        STOP.touch()
        require(lambda:not STATE.exists(),95,"proses belum selesai")
        print("PKS berhenti.")
    elif cmd=="status":
        status()
    elif cmd=="log" and len(args)>1 and args[1] in [*PORTS,"bridge","sink","simulator"]:
        with (LOG/(args[1]+".log")).open(encoding="utf-8",errors="replace") as f:
            print("".join(deque(f,maxlen=24)))
    elif cmd in ("mqtt","kendali"):
        mqtt_watch(cmd=="kendali")
    elif cmd=="topic":
        show_topic()
    elif cmd=="jeda":
        pause()
    elif cmd=="lanjut":
        resume()
    elif cmd=="uji":
        sample()
    elif cmd=="cek" and len(args)>1 and args[1] in ("awal","mulai","jeda","pulih","rekap"):
        check(args[1])
    elif cmd=="tes":
        import unittest
        import test_model
        tests=unittest.defaultTestLoader.loadTestsFromModule(test_model)
        if not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful():
            sys.exit(1)
    else:
        print("pks.bat status | log NAMA | tes | mqtt | kendali | topic | jeda | lanjut | uji")
        print("pks.bat cek awal | mulai | jeda | pulih | rekap")
        print("start.bat, uji-f2.bat, stop.bat")
if __name__=="__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        print("Dihentikan pengguna.")
        sys.exit(130)
    except Exception as e:
        print("GAGAL:",e)
        sys.exit(1)
