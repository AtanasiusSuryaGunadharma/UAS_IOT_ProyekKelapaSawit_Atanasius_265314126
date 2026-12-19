"""Satu proses dengan tiga peran virtual: sensor, pengendali dan aktuator."""
import time
import json
from threading import Lock
import paho.mqtt.client as mqtt
from model import ACT, SCENES, change, ms, samples, topic

lock = Lock()
scene = "NORMAL"
state = {a:("AUTO", "OFF") for a in ACT}
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pks-sim")

def send(path, obj):
    client.publish(path, json.dumps(obj,ensure_ascii=False), qos=1, retain=False)

def connected(c, userdata, flags, reason, props):
    if reason == 0:
        c.subscribe([("pks/cmd/+",1),("pks/uji/skenario",1)])
        print("Simulator terhubung")

def receive(c, userdata, msg):
    global scene
    try:
        obj = json.loads(msg.payload)
        if not isinstance(obj,dict):
            return
        name = msg.topic.split("/")[-1]
        with lock:
            if name == "skenario" and obj.get("aksi") in SCENES:
                scene = obj["aksi"]
                print("UJI", scene)
            if name in ACT:
                state[name] = change(state[name], obj)
                mode, value = state[name]
                send("pks/status/"+name, dict(mode=mode, nilai=value, timestamp=ms()))
                if obj.get("asal") == "MANUAL":
                    print("KONFIRMASI", name, mode, value)
    except (ValueError, TypeError) as e:
        print("Perintah tidak valid", e)

client.on_connect, client.on_message = connected, receive
client.connect("127.0.0.1",1884,60)
client.loop_start()
tick = 0
while True:
    if client.is_connected():
        with lock:
            scenario = scene
        rows = list(samples(tick,ms(),scenario))
        for r in rows:
            send(topic(r["device_id"]),r)
        active = {r["alert"] for r in rows}
        for name, key in (("kipas","SUHU_TINGGI"),("alarm","TEKANAN_LUAR")):
            send("pks/cmd/"+name,dict(asal="AUTO",aksi="ON" if key in active else "OFF"))
        send("pks/status/skenario",dict(nilai=scenario,timestamp=ms()))
        print("SIKLUS",tick,scenario," ".join(f'{r["device_id"]}={r["value"]}' for r in rows))
        tick += 1
    time.sleep(5)
