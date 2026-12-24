#!/usr/bin/env python3
"""Publish test messages to a local Mosquitto broker running on this Pi."""

import sys
import time
from datetime import datetime
from pathlib import Path


import paho.mqtt.client as mqtt

BROKER = "localhost"       # broker is on this same Pi
PORT = 1883
TOPIC = "irrigation/valve_sender"
DRY = True
VALVE_SENDER_LOG = Path(__file__).resolve().with_name("valveSendMsglog.txt")
VALVE_RECEIVE_LOG = Path(__file__).resolve().with_name("valveResponselog.txt")


# paho-mqtt 2.x requires a callback API version; 1.x does not accept it
try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    client = mqtt.Client()

def handle_moisture(client, userdata, msg):
	topic = msg.topic
	payload = msg.payload.decode("utf-8")
	print(f"Received ' {payload}' on topic {topic}")

	if payload >= 1000:
		global DRY
		DRY = False

def handle_valve_response(client, userdata, msg):
	topic = msg.topic
	with VALVE_RECEIVE_LOG.open("a", encoding="utf-8") as log_file:
		log_file.write(f"{datetime.now().isoformat(timespec='seconds')} topic={topic} payload={payload!r}\n")

def on_connect(client, userdata):
	client.subscribe([('irrigation/moisture',0),('irrigation/valve_response',1)])

def on_message(client, userdata, msg):
    # Fallback for any subscribed topic without a specific callback
    print(f"Other [{msg.topic}]: {msg.payload.decode('utf-8')}")

# If your broker requires a login, uncomment and fill in:
# client.username_pw_set("your_username", "your_password")\
client.on_connect = on_connect
client.on_message = on_message

client.message_callback_add("irrigation/moisture", handle_moisture)
client.message_callback_add("irrigation/valve_response", handle_valve_response)

client.connect(BROKER, PORT, keepalive=60)
client.loop_start()  # handles network traffic in the background

n = 1
last_triggered_date = None

try:
	while True:
		now = datetime.now()

		if now.hour == 8 and now.minute == 0 and last_triggered_date!= now.data() & DRY:
			print("payload")
			payload = f"Hello from the Pi #{n} at {now:%H:%M:%S}"
			info = client.publish(TOPIC, payload, qos=1)
			info.wait_for_publish()
			print(f"Published to {TOPIC}: {payload}")

			with VALVE_SENDER_LOG.open("a", encoding="utf-8") as log_file:
				log_file.write(f"{datetime.now().isoformat(timespec='seconds')} topic={TOPIC} payload={payload!r}\n")

			n += 1
			last_triggered_date = now.date()
		time.sleep(30)
except KeyboardInterrupt:
    print("\nStopped.")
finally:
    client.loop_stop()
    client.disconnect()

