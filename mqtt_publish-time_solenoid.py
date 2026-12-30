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
VALVE_SENDER_LOG = Path(__file__).resolve().with_name("valveSendMsglog.txt")
VALVE_RECEIVE_LOG = Path(__file__).resolve().with_name("valveResponselog.txt")

dry = True
cap = None
moisture_count = 0
moisture_avg = 0.0

# paho-mqtt 2.x requires a callback API version; 1.x does not accept it
try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    client = mqtt.Client()

def handle_moisture(client, userdata, msg):
	topic = msg.topic
	payload = float( msg.payload.decode("utf-8"))
	
	global moisture_avg
	global moisture_count

	moisture_avg += payload 
	moisture_count += 1

def handle_valve_response(client, userdata, msg):
	topic = msg.topic
	payload = msg.payload.decode('utf-8')
	with VALVE_RECEIVE_LOG.open("a", encoding="utf-8") as log_file:
		log_file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S } topic={topic} payload={payload!r}\n")

def on_connect(client, userdata, flags, reason_code, properties):
	client.subscribe([('irrigation/moisture',0),('irrigation/valve_response',1)])

def on_message(client, userdata, msg):
    # Fallback for any subscribed topic without a specific callback
    print(f"Other [{msg.topic}]: {msg.payload.decode('utf-8')}")

# If your broker requires a login, uncomment and fill in:
# client.username_pw_set("your_username", "your_password")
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
		#if now.hour == 18 and now.minute == 0  and last_triggered_date!= now.date():
		if moisture_count == 4:

			moisture_count = 0
			moisture_avg = moisture_avg / 4
			
			if moisture_avg > 1000:
				dry = False

			payload = f"Hello from the Pi"
			if dry:
				info = client.publish(TOPIC, payload, qos=1)
				info.wait_for_publish()
				print(f"Published to {TOPIC}: {payload}")
			else:
				print(f"Did not publish to {TOPIC}: {payload}")
				with VALVE_RECEIVE_LOG.open("a", encoding="utf-8") as log_file:
					log_file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S } topic={TOPIC} payload=DRY\n")

			with VALVE_SENDER_LOG.open("a", encoding="utf-8") as log_file:
				log_file.write(f"{now:%Y-%m-%d %H:%M:%S} topic={TOPIC} payload={payload!r} DRY='{dry},{cap}'\n")

			n += 1
			last_triggered_date = now.date()
		time.sleep(30)
except KeyboardInterrupt:
    print("\nStopped.")
finally:
    client.loop_stop()
    client.disconnect()

