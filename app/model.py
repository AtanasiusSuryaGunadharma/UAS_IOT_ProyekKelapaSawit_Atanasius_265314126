"""Kontrak telemetri dan model data sintetis PKS. Tidak untuk alat fisik."""
import json
import math
import random
import time

TOPIC, GROUP, SERVER = "sensor-raw", "pks-sink", "127.0.0.1:9092"
DEV = {
    "T01": ("sterilizer1", "suhu", "°C"),
    "T02": ("sterilizer2", "suhu", "°C"),
    "P01": ("sterilizer1", "tekanan", "bar"),
    "P02": ("sterilizer2", "tekanan", "bar"),
    "B01": ("conveyor1", "berat", "kg"),
    "B02": ("conveyor2", "berat", "kg"),
}
SCENES = ("NORMAL", "PANAS", "TINGGI", "RENDAH", "GANDA", "PUTUS")
ACT = ("kipas", "alarm")

def ms():
    return time.time_ns() // 1_000_000

def topic(d):
    loc, kind, _ = DEV[d]
    return f"pks/data/{loc}/{d}/{kind}"

def rule(kind, value):
    if kind == "suhu" and value > 135:
        return "SUHU_TINGGI"
    if kind == "tekanan" and (value < 2.5 or value > 3.0):
        return "TEKANAN_LUAR"
    return ""

def samples(tick, stamp, scene="NORMAL"):
    for d, (loc, kind, unit) in DEV.items():
        if scene == "PUTUS" and d == "B02":
            continue
        phase = tick / 7 + (1.4 if d.endswith("2") else 0)
        if kind == "suhu":
            v = 128 + 4 * math.sin(phase) + random.uniform(-0.4, 0.4)
            if d == "T01" and scene in ("PANAS", "GANDA"):
                v = 139 + math.sin(phase)
        elif kind == "tekanan":
            v = 2.75 + 0.15 * math.sin(phase - 0.4) + random.uniform(-0.02, 0.02)
            if d == "P02" and scene in ("TINGGI", "GANDA", "RENDAH"):
                v = (2.3 if scene == "RENDAH" else 3.22) + 0.03 * math.sin(phase)
        else:
            v = 950 + ((tick + (6 if d == "B02" else 0)) % 14) * 145 + random.uniform(-25, 25)
        v = round(v, 2)
        yield dict(device_id=d, lokasi=loc, jenis=kind, unit=unit, value=v,
                   timestamp=stamp, alert=rule(kind, v))

def validate(path, raw):
    r = json.loads(raw)
    if not isinstance(r, dict):
        raise ValueError("objek diperlukan")
    d = r["device_id"]
    if d not in DEV or path != topic(d) or (r["lokasi"], r["jenis"], r["unit"]) != DEV[d]:
        raise ValueError("identitas/topik tidak cocok")
    if type(r["value"]) not in (int, float) or not math.isfinite(r["value"]):
        raise ValueError("nilai tidak valid")
    if type(r["timestamp"]) is not int or not 10**12 <= r["timestamp"] < 10**13:
        raise ValueError("timestamp harus epoch milidetik")
    r["alert"] = rule(r["jenis"], r["value"])
    return r

def line(r):
    tags = ",".join(k+"="+r[k] for k in ("device_id","lokasi","jenis"))
    field = 'value=' + str(float(r["value"])) + ',unit="' + r["unit"] + '"'
    raw = f'sensor,{tags} {field} {r["timestamp"]}'
    if r["alert"]:
        raw += f'\nalert,{tags} {field},rule="{r["alert"]}" {r["timestamp"]}'
    return raw

def change(state, command):
    """Status baru berbentuk (mode, nilai). ON/OFF absolut aman diulang."""
    mode, old = state
    src, action = command.get("asal"), command.get("aksi")
    if src == "MANUAL" and action == "AUTO":
        return ("AUTO", old)
    if action not in ("ON","OFF"):
        return state
    if src == "MANUAL":
        return ("MANUAL", action)
    if src == "AUTO" and mode == "AUTO":
        return ("AUTO", action)
    return state
