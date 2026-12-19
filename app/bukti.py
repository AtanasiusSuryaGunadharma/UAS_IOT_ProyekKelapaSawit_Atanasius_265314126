"""Lembar bukti lokal. Seluruh angka berasal dari layanan saat uji berjalan."""
from datetime import datetime,timezone
from pathlib import Path
from html import escape
import json
from db import api,query

from lokal import OUT, FLUX
def table(head,rows):
    def row(tag,cols):
        return "<tr>"+"".join(f'<{tag}>{escape(str(c))}</{tag}>' for c in cols)+"</tr>"
    return "<table>"+row("th",head)+"".join(row("td",r) for r in rows)+"</table>"

def save(name,title,body):
    path=OUT/(name+".html")
    path.write_text("""<!doctype html><html lang="id"><meta charset="utf-8"><title>Uji PKS</title>
    <style>body{font:17px 'Segoe UI',sans-serif;color:#153632;margin:24px auto;max-width:920px;padding:0 14px}
    h1{font-size:25px}h2{font-size:19px}table{width:100%;border-collapse:collapse;margin:8px 0 14px}
    td,th{padding:6px 9px;text-align:left;border-bottom:1px solid #aac2bb}th{background:#15534d;color:white}
    tr:nth-child(odd){background:#edf5f1}p{font-size:15px}small{color:#456961}</style>"""
    +"<h1>"+title+"</h1>"+body+"<small>PKS virtual / UTC / dibuat "+
    datetime.now(timezone.utc).isoformat(timespec="seconds")+"</small></html>",encoding="utf-8")
    print("Lembar bukti",path.name)

def phase(mode,summary):
    path=OUT/"riwayat.json"
    data={} if mode=="awal" or not path.exists() else json.loads(path.read_text())
    if mode=="mulai":
        data={k:v for k,v in data.items() if k=="awal"}
    if mode=="jeda":
        data.pop("pulih",None)
    data[mode]=summary
    path.write_text(json.dumps(data,indent=2))
    body=table(["Tahap","UTC","Lag P0/P1/P2","Total lag","Cocok / unik"],
            [[k,r["time"],"/".join(map(str,r["lag"])),sum(r["lag"]),r.get("pair","-")] for k,r in data.items()])
    if "jeda" in data:
        body+="<p>"+escape(data["jeda"]["interval"])+"</p>"
    if "pulih" in data and "jeda" in data:
        j=data["jeda"]["detail"]
        p=data["pulih"]["detail"]
        body+=table(["ID","Unik Kafka","Cocok saat jeda","Cocok setelah start"],
                    [[k,v[0],v[1],p[k][1]] for k,v in j.items()])
    save("F2","F2 / sensor-raw / grup pks-sink",body+"<p>Kriteria cocok: ID, timestamp (ms) dan nilai sampai dua desimal. Lag dihitung per partisi.</p>")

def recap():
    buckets=api("buckets?org=pks")["buckets"]
    b=[]
    for x in buckets:
        if x["name"] in ("pks_raw","pks_1m"):
            days=(x["retentionRules"] or [{}])[0].get("everySeconds",0)/86400
            b.append([x["name"],str(days)+" hari" if days else "tanpa batas"])
    tasks=api("tasks?org=pks").get("tasks") or []
    t=next((x for x in tasks if x["name"]=="pks-mean-1m"),{})
    rows=list(query((FLUX/"banding.flux").read_text(encoding="utf-8")))
    both=[r for r in rows if r.get("task") and r.get("hitung")][:4]
    body=table(["Bucket","Retensi"],b)
    body+=table(["Task","Status","Run terakhir"],[[t.get("name","tidak ada"),t.get("status","-"),t.get("lastRunStatus","cek di UI")]])
    body+="<h2>T01 / rerata suhu per menit (°C)</h2>"
    if not both:
        body+="<p>Belum ada pasangan. Tunggu 2-3 menit dan cek riwayat task.</p>"
    else:
        body+=table(["Akhir jendela UTC","Dihitung dari mentah","Hasil task","Selisih absolut"],
           [[r["_time"],round(float(r["hitung"]),4),round(float(r["task"]),4),
            round(abs(float(r["task"])-float(r["hitung"])),6)] for r in both])
    save("F3","F3 / InfluxDB / organisasi pks",body)
    alerts=list(query((FLUX/"alert.flux").read_text(encoding="utf-8")))
    save("F5","F5 / pks_raw / measurement alert",
         table(["UTC","ID","Nilai","Aturan"],[[r["_time"],r["device_id"],r["value"],r["rule"]] for r in alerts])
         if alerts else "<p>Belum ada alert dalam 20 menit terakhir.</p>")
