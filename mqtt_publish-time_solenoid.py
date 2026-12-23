#!/usr/bin/env python3
"""Publish test messages to a local Mosquitto broker running on this Pi."""

import sys
import time
from datetime import datetime

import paho.mqtt.client as mqtt

BROKER = "localhost"       # broker is on this same Pi
PORT = 1883
TOPIC = "test/topic"


if len(sys.argv) ==  1:
	target_time = "8:00:00"
else:
	target_time = sys.argv[1]
print(target_time)
# paho-mqtt 2.x requires a callback API version; 1.x does not accept it
try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    client = mqtt.Client()

# If your broker requires a login, uncomment and fill in:
# client.username_pw_set("your_username", "your_password")

client.connect(BROKER, PORT, keepalive=60)
client.loop_start()  # handles network traffic in the background

n = 1
t = True

try:
	while True:
		time_str = datetime.now().strftime("%H:%M:%S")
		if (time_str == target_time) & t:
			print("payload")
			payload = f"Hello from the Pi #{n} at {datetime.now():%H:%M:%S}"
			info = client.publish(TOPIC, payload, qos=1)
			info.wait_for_publish()
			print(f"Published to {TOPIC}: {payload}")

			n += 1
			t = False
except KeyboardInterrupt:
    print("\nStopped.")
finally:
    client.loop_stop()
    client.disconnect()

def handle_moisture(client, userdata, message):
	topic = message.topic
	payload = message.payload.decode("utf-8")
	print(f"Received ' {payload}' on topic {'topic'}")
#client.on_message = handle_message
