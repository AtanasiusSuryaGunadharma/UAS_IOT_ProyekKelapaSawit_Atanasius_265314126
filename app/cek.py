"""Bandingkan pesan pada interval offset Kafka yang sama dengan data InfluxDB."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from model import TOPIC, GROUP, SERVER, DEV
from db import query
from bukti import phase,recap
summary={}

from lokal import OUT

def iso(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z")

def snapshot(c):
    from confluent_kafka import TopicPartition
    parts=c.list_topics(TOPIC,timeout=15).topics[TOPIC].partitions
    if len(parts)!=3:
        raise RuntimeError("Periksa topic dan tiga partisi")
    tps=[TopicPartition(TOPIC,p) for p in sorted(parts)]
    commit=c.committed(tps,timeout=12)
    end=[c.get_watermark_offsets(tp,timeout=12)[1] for tp in tps]
    lag=[hi-max(0,p.offset) for hi,p in zip(end,commit)]
    print("Topik",TOPIC,"grup",GROUP,"UTC",iso(time.time_ns()//1000000))
    print("Partisi  committed    end     lag")
    for p,hi,n in zip(commit,end,lag):
        print(f"{p.partition:>7} {p.offset:>10} {hi:>6} {n:>7}")
    print("LAG TOTAL",sum(lag))
    summary.update(time=iso(time.time_ns()//1000000),lag=lag)
    return end

def records(lo,hi):
    from confluent_kafka import Consumer,TopicPartition
    if any(b<a for a,b in zip(lo,hi)):
        raise RuntimeError("Offset mundur. Ulangi dari awal tanpa menghapus broker.")
    reader=Consumer({"bootstrap.servers":SERVER,"group.id":"pks-audit",
                     "enable.auto.commit":False,"enable.partition.eof":False})
    result=[]
    try:
        for p,(a,b) in enumerate(zip(lo,hi)):
            if b<=a:
                continue
            reader.assign([TopicPartition(TOPIC,p,a)])
            end=time.monotonic()+30
            while a<b:
                if time.monotonic()>end:
                    raise TimeoutError("Batas waktu pembacaan Kafka")
                m=reader.poll(1)
                if m is None:
                    continue
                if m.error():
                    raise RuntimeError(m.error())
                if m.offset()>=b:
                    break
                result.append(json.loads(m.value()))
                a=m.offset()+1
    finally:
        reader.close()
    if not result:
        raise RuntimeError("Tidak ada pesan baru. Periksa bridge dan simulator.")
    return result

def compare(rows):
    start=min(r["timestamp"] for r in rows)
    end=max(r["timestamp"] for r in rows)+1
    flux=f'''from(bucket: "pks_raw")
  |> range(start: {iso(start)}, stop: {iso(end)})
  |> filter(fn: (r) => r._measurement == "sensor" and r._field == "value")
  |> keep(columns: ["_time", "device_id", "_value"])
  |> group()
  |> sort(columns: ["_time", "device_id"])'''
    (OUT/"F2.flux").write_text(flux+"\n")
    expect={(r["device_id"],r["timestamp"],round(r["value"],2)) for r in rows}
    actual={(r["device_id"],round(datetime.fromisoformat(r["_time"]).timestamp()*1000),
             round(float(r["_value"]),2)) for r in query(flux)}
    hit=actual & expect
    print("JENDELA UTC",iso(start),"s.d.",iso(end),"(stop eksklusif)")
    print("Pesan Kafka",len(rows),"unik",len(expect),"cocok di InfluxDB",len(hit),"kurang",len(expect-hit))
    for d in DEV:
        print(d,"cocok",sum(x[0]==d for x in hit),"dari",sum(x[0]==d for x in expect))
    if expect-hit:
        print("Contoh belum cocok",sorted(expect-hit)[:2])
    summary.update(pair=f"{len(hit)} / {len(expect)}", interval=f"Jendela UTC [{iso(start)}, {iso(end)})",
                   detail={d:[sum(x[0]==d for x in expect),sum(x[0]==d for x in hit)] for d in DEV})
    return len(expect),len(hit)

def main(mode):
    summary.clear()
    if mode=="rekap":
        return recap()
    from confluent_kafka import Consumer
    c=Consumer({"bootstrap.servers":SERVER,"group.id":GROUP,"enable.auto.commit":False})
    try:
        hi=snapshot(c)
    finally:
        c.close()
    if mode in ("awal","mulai"):
        phase(mode,summary)
    if mode=="awal":
        for old in ("sampel.json","F2.flux","batas.json"):
            (OUT/old).unlink(missing_ok=True)
        return
    if mode=="mulai":
        (OUT/"sampel.json").unlink(missing_ok=True)
        (OUT/"F2.flux").unlink(missing_ok=True)
        (OUT/"batas.json").write_text(json.dumps(hi))
        print("Batas awal direkam setelah sink berhenti. Tunggu 60 detik.")
    elif mode=="jeda":
        rows=records(json.loads((OUT/"batas.json").read_text()),hi)
        (OUT/"sampel.json").write_text(json.dumps(rows,indent=2))
        compare(rows)
        phase(mode,summary)
    elif mode=="pulih":
        rows=json.loads((OUT/"sampel.json").read_text())
        n,h=compare(rows)
        phase(mode,summary)
        if h!=n or {r["device_id"] for r in rows}!=set(DEV):
            sys.exit("Belum lengkap. Periksa sink, tunggu, lalu ulangi pulih.")
    else:
        sys.exit("Pilih awal, mulai, jeda, atau pulih")

if __name__=="__main__":
    main(sys.argv[1])
