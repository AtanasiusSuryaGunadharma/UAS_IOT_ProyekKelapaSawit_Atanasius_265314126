"""Kelola hanya proses yang dimulai oleh terminal ini. Semua listener di loopback."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import urllib.request
from lokal import (ROOT,LOCAL,LOG,CONFIG,HOST,URL,DASH,STATE,PAUSE,STOP,PORTS,
                   read,save,state,folders,listening,credentials)
from db import onboard

def commands(a):
    java=[a["java"],"-Xms128m","-Xmx512m","-Djava.net.preferIPv4Stack=true",
          "-Dlog4j.configuration="+(Path(a["kafka"])/"config/log4j.properties").as_uri(),
          "-Dkafka.logs.dir="+str(LOG),"-cp",str(Path(a["kafka"])/"libs"/"*"),"config/PksJvm.java"]
    data=LOCAL/"data"/"influx"
    return {
        "zookeeper":java+["org.apache.zookeeper.server.quorum.QuorumPeerMain","config/zookeeper.properties"],
        "kafka":java+["kafka.Kafka","config/server.properties"],
        "mqtt":[a["mqtt"],"-c",str(ROOT/"config/mosquitto.conf")],
        "influx":[a["influx"],"--http-bind-address","127.0.0.1:8086",
                  "--bolt-path",str(data/"influxd.bolt"),"--sqlite-path",str(data/"influxd.sqlite"),
                  "--engine-path",str(data/"engine"),"--reporting-disabled"],
        "nodered":[a["node"],a["red"],"--userDir",str(LOCAL/"red"),
                   "--settings",str(ROOT/"config/settings.js"),"--port","1880",str(ROOT/"nodered/flows.json")],
        **{k:[sys.executable,"-u",str(ROOT/f"app/{k}.py")] for k in ("bridge","sink","simulator")}
    }

def http_ok(url):
    try:
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(url,timeout=2) as r:
            return r.status==200
    except OSError:
        return False

def require(condition,timeout,label):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if condition():
            return
        time.sleep(.4)
    raise RuntimeError("Belum siap: "+label+". Baca .lokal/log dan panduan diagnosis.")

def shutdown(proc,seconds=10):
    if proc.poll() is not None:
        return
    try:
        if proc.stdin is not None:
            proc.stdin.close()
        elif os.name=="nt":
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            proc.terminate()
        proc.wait(timeout=seconds)
    except (OSError,subprocess.TimeoutExpired):
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=6)

def ready_kafka():
    from confluent_kafka.admin import AdminClient
    from model import SERVER
    try:
        client=AdminClient({"bootstrap.servers":SERVER,"log_level":0})
        return bool(client.list_topics(timeout=3).brokers)
    except Exception:
        return False

def start():
    if os.name!="nt":
        raise RuntimeError("Jalankan start.bat pada Windows 11 x64.")
    os.chdir(ROOT)
    folders()
    if not CONFIG.exists():
        raise RuntimeError("Jalankan setup.bat dahulu.")
    credentials()
    if state():
        raise RuntimeError("Proyek sudah aktif. Cek pks.bat status.")
    busy=[f"{k}({v})" for k,v in PORTS.items() if listening(v)]
    if busy:
        raise RuntimeError("Port terpakai: "+", ".join(busy)+". Periksa pemiliknya. Tidak ada proses lama yang dihentikan.")
    args=commands(read(CONFIG))
    children={}
    STOP.unlink(missing_ok=True)
    PAUSE.unlink(missing_ok=True)
    def launch(name):
        print("Menjalankan",name)
        with (LOG/f"{name}.log").open("ab") as f:
            f.write(("\n=== START "+time.strftime("%Y-%m-%d %H:%M:%S")+" ===\n").encode())
            f.flush()
            env={**os.environ,"PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8","NO_PROXY":"127.0.0.1,localhost"}
            children[name]=subprocess.Popen(args[name],cwd=ROOT,
                stdin=subprocess.PIPE if name in ("kafka","zookeeper") else subprocess.DEVNULL,stdout=f,
                stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,env=env)
    def running(name):
        p=children[name]
        if p.poll() is not None:
            raise RuntimeError(f"{name} keluar ({p.returncode}). Lihat .lokal/log/{name}.log")
        return True
    def report(stage):
        save(STATE,dict(stage=stage,heartbeat=time.time(),pid=os.getpid(),
              active={k:v.pid for k,v in children.items() if v.poll() is None},
              paused=PAUSE.exists()))
    try:
        for name,port in PORTS.items():
            launch(name)
            require(lambda:running(name) and listening(port),90,name)
            if name=="kafka":
                require(ready_kafka,60,"metadata Kafka")
            if name=="influx":
                require(lambda:http_ok(URL+"/health"),40,"InfluxDB")
                onboard()
            if name=="nodered":
                require(lambda:http_ok(DASH),60,"dashboard Node-RED")
        launch("bridge")
        def has_topic():
            from model import TOPIC,SERVER
            from confluent_kafka.admin import AdminClient
            return running("bridge") and TOPIC in AdminClient({"bootstrap.servers":SERVER}).list_topics(timeout=8).topics
        require(has_topic,45,"topic sensor-raw")
        launch("sink")
        time.sleep(2)
        launch("simulator")
        print("PKS SIAP",DASH,"| InfluxDB",URL)
        print("Biarkan terminal ini terbuka. Buka PowerShell kedua untuk pks.bat status.")
        retries={}
        while not STOP.exists():
            for name in PORTS:
                running(name)
            for name in ("bridge","sink","simulator"):
                if name=="sink" and PAUSE.exists():
                    continue
                if children[name].poll() is not None and time.monotonic()>=retries.get(name,0):
                    print(name,"dimulai ulang. Periksa log jika berulang.")
                    launch(name)
                    retries[name]=time.monotonic()+6
            report("aktif")
            time.sleep(.5)
    except KeyboardInterrupt:
        print("Permintaan berhenti diterima.")
    finally:
        STOP.touch()
        report("menutup")
        for k in reversed(list(children)):
            p=children[k]
            if k=="sink" and p.poll() is None:
                try:
                    p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    pass
            shutdown(p,20 if k in ("kafka","zookeeper") else 6)
        STATE.unlink(missing_ok=True)
        PAUSE.unlink(missing_ok=True)
        STOP.unlink(missing_ok=True)
        print("Proses proyek ditutup. Data lokal dipertahankan.")
