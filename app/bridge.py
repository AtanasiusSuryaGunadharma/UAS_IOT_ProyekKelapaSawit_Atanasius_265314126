"""Validasi, key = device_id, akui pesan MQTT setelah Kafka menjawab."""
import json
import paho.mqtt.client as mqtt
from confluent_kafka import Producer, KafkaError, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic
from model import validate, TOPIC, SERVER

admin = AdminClient({"bootstrap.servers": SERVER})
try:
    admin.create_topics([NewTopic(TOPIC, num_partitions=3,replication_factor=1)])[TOPIC].result(30)
except KafkaException as e:
    if e.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
        raise
producer = Producer({"bootstrap.servers":SERVER,"enable.idempotence":True,
                     "acks":"all","message.timeout.ms":20000})
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pks-bridge",
                     clean_session=False, manual_ack=True)

def connected(c, userdata, flags, reason, props):
    if reason == 0:
        c.subscribe("pks/data/+/+/+",qos=1)
        print("BRIDGE SIAP",TOPIC)

def forward(c, userdata, msg):
    try:
        r = validate(msg.topic,msg.payload)
    except (TypeError,ValueError,KeyError,OverflowError) as e:
        print("DITOLAK",msg.topic,e)
        c.ack(msg.mid,msg.qos)
        return
    replies = []
    producer.produce(TOPIC, key=r["device_id"].encode(),
                     value=json.dumps(r,ensure_ascii=False).encode(),
                     on_delivery=lambda err,record: replies.append((err,record)))
    if producer.flush(25) or not replies or replies[0][0]:
        raise RuntimeError(f"Kafka belum konfirmasi: {replies}. MQTT belum di-ACK.")
    record = replies[0][1]
    c.ack(msg.mid,msg.qos)
    print("KAFKA",TOPIC,"key",r["device_id"],"partisi",record.partition(),
          "offset",record.offset(),"ts",r["timestamp"])

client.on_connect, client.on_message = connected, forward
client.connect("127.0.0.1",1884,60)
client.loop_forever()
