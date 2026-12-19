"""Periksa prasyarat Windows dan pasang dependensi proyek secara lokal."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from lokal import ROOT, LOCAL, CONFIG, folders, credentials, state, save

KNAME="kafka_2.13-3.9.1"
KURL="https://archive.apache.org/dist/kafka/3.9.1/"+KNAME+".tgz"
IURL="https://download.influxdata.com/influxdb/releases/influxdb2-2.10.3-windows_amd64.zip"
PF=Path(os.environ.get("ProgramFiles",r"C:\Program Files"))
BIN=LOCAL/"bin"

def get(url,dest):
    print("Unduh",url)
    with urllib.request.urlopen(url,timeout=90) as source, dest.open("wb") as out:
        shutil.copyfileobj(source,out)
    if not dest.stat().st_size:
        raise RuntimeError("Unduhan kosong")

def kafka_ok(p):
    return (p/"libs"/"kafka_2.13-3.9.1.jar").is_file() and (p/"config"/"zookeeper.properties").is_file()

def kafka():
    choices=[BIN/"kafka",Path(r"C:\Kafka")]
    if os.getenv("PKS_KAFKA_HOME"):
        choices.insert(0,Path(os.environ["PKS_KAFKA_HOME"]))
    for p in choices:
        if kafka_ok(p):
            return p.resolve()
    if (BIN/"kafka").exists():
        raise RuntimeError("Periksa .lokal/bin/kafka. Diperlukan binary 2.13-3.9.1 langsung berisi libs.")
    with tempfile.TemporaryDirectory(dir=BIN) as td:
        temp=Path(td)
        target=temp/"kafka.tgz"
        get(KURL,target)
        digest=temp/"sha512"
        get(KURL+".sha512",digest)
        with target.open("rb") as stream:
            actual=hashlib.file_digest(stream,"sha512").hexdigest()
        raw=digest.read_text().lower().replace(KNAME.lower()+".tgz","")
        if actual not in re.sub(r"[^a-f0-9]","",raw):
            raise ValueError("Checksum Kafka tidak sesuai. Gunakan instalasi manual yang terverifikasi.")
        with tarfile.open(target) as f:
            for member in f:
                if not member.isfile():
                    continue
                name=member.name
                if not name.startswith(KNAME+"/") or not (temp/name).resolve().is_relative_to(temp.resolve()/KNAME):
                    raise ValueError("Arsip tidak sesuai")
                dest=temp/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                with f.extractfile(member) as src, dest.open("wb") as dst:
                    shutil.copyfileobj(src,dst)
        if not kafka_ok(temp/KNAME):
            raise RuntimeError("Kafka tidak lengkap")
        (temp/KNAME).rename(BIN/"kafka")
    return BIN/"kafka"

def influx():
    choices=[BIN/"influxd.exe", PF/"InfluxData"/"influxdb"/"influxd.exe",
             Path(r"C:\InfluxDB\influxd.exe")]
    if os.getenv("PKS_INFLUXD"):
        choices.insert(0,Path(os.environ["PKS_INFLUXD"]))
    for p in choices:
        if p.is_file():
            return p.resolve()
    with tempfile.TemporaryDirectory(dir=BIN) as td:
        target=Path(td)/"influx.zip"
        get(IURL,target)
        with zipfile.ZipFile(target) as z:
            files=[s for s in z.namelist() if s.split("/")[-1].lower()=="influxd.exe"]
            if len(files)!=1:
                raise RuntimeError("Arsip harus berisi satu influxd.exe")
            exe=Path(td)/"influxd.exe"
            with z.open(files[0]) as src,exe.open("wb") as dst:
                shutil.copyfileobj(src,dst)
            exe.rename(BIN/"influxd.exe")
    return BIN/"influxd.exe"

def exe(name,*options):
    for p in options:
        if p and Path(p).is_file():
            return str(Path(p).resolve())
    found=shutil.which(name)
    if found:
        return found
    raise RuntimeError("Tidak ditemukan "+name+". Cek instalasi atau prasyarat.bat.")

def version(cmd):
    return subprocess.check_output(cmd,stderr=subprocess.STDOUT,text=True,errors="replace").strip()

def setup():
    if os.name!="nt":
        raise RuntimeError("Launcher disiapkan untuk Windows 11 x64.")
    if state():
        raise RuntimeError("Selesaikan proses PKS dahulu dengan stop.bat.")
    os.chdir(ROOT)
    folders()
    java=exe("java.exe",Path(os.environ["JAVA_HOME"])/"bin/java.exe" if os.getenv("JAVA_HOME") else None)
    if not Path(java).with_name("javac.exe").is_file() and not shutil.which("javac.exe"):
        raise RuntimeError("JDK 17 lengkap diperlukan. Periksa javac -version dan JAVA_HOME.")
    node=exe("node.exe")
    npm=exe("npm.cmd",Path(node).with_name("npm.cmd"))
    mqtt=exe("mosquitto.exe",os.getenv("PKS_MOSQUITTO"),PF/"mosquitto"/"mosquitto.exe")
    print(version([java,"-version"]).splitlines()[0])
    print("Node",version([node,"--version"]))
    print("Mosquitto",mqtt)
    if not 20<=int(version([node,"--version"]).lstrip('v').split('.')[0]):
        raise RuntimeError("Gunakan Node.js LTS 22 atau 24.")
    if not re.search(r'version "17[."]',version([java,"-version"])):
        raise RuntimeError("Atur JAVA_HOME ke folder JDK 17 sesuai praktikum.")
    k=kafka()
    print("Kafka",k)
    server=influx()
    v=version([str(server),"version"])
    if not re.search(r'\bv?2\.\d+',v):
        raise RuntimeError("Gunakan InfluxDB OSS v2 untuk Windows.")
    print("InfluxDB",v.splitlines()[0])
    ui=LOCAL/"ui"
    ui.mkdir(exist_ok=True)
    shutil.copy2(ROOT/"config"/"package.json",ui/"package.json")
    subprocess.run([npm,"install","--no-audit","--no-fund"],cwd=ui,check=True)
    red=ui/"node_modules"/"node-red"/"red.js"
    if not red.is_file():
        raise RuntimeError("Node-RED lokal belum terpasang.")
    subprocess.run([sys.executable,"-c","import paho.mqtt.client,confluent_kafka"],check=True)
    credentials(create=True)
    save(CONFIG,{"java":java,"node":node,"red":str(red),"mqtt":mqtt,"kafka":str(k),"influx":str(server)})
    print("SETUP SIAP. Jalankan .\\start.bat di PowerShell.")
if __name__=="__main__":
    try:
        setup()
    except Exception as err:
        print("SETUP GAGAL:",err)
        print("Lihat opsi manual README.md. Periksa .lokal/bin bila unduhan gagal.")
        sys.exit(1)
