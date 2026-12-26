import json
import threading
from datetime import timedelta
from django.utils import timezone
import paho.mqtt.client as mqtt

from .models import KistiSwitch, DeviceUptimeSession

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883

TOPIC_STATUS = "smartswitch/+/status"
TOPIC_HEARTBEAT = "smartswitch/+/heartbeat"

_client = None
_started = False
_lock = threading.Lock()


def cleanup_old_sessions():
    """৭ দিনের পুরোনো হার্টবিট সেশন ডিলিট করবে"""
    cutoff = timezone.now() - timedelta(days=7)
    DeviceUptimeSession.objects.filter(last_seen__lt=cutoff).delete()


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[KISTI_MQTT] Connected to Broker!")
        client.subscribe(TOPIC_STATUS)
        client.subscribe(TOPIC_HEARTBEAT)
        print(f"[KISTI_MQTT] Subscribed to {TOPIC_STATUS} & {TOPIC_HEARTBEAT}")
    else:
        print(f"[KISTI_MQTT] Connection failed with code {rc}")


def on_message(client, userdata, msg):
    topic = msg.topic
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        device_id = payload.get("device_id")
        if not device_id:
            return

        switch = KistiSwitch.objects.filter(device_id=device_id).first()
        if not switch:
            return

        now = timezone.now()

        # ১. Status আপডেট (ডিভাইস থেকে কনফার্মেশন এলে Relay ON/OFF আপডেট)
        if topic.endswith("/status"):
            relay_val = str(payload.get("relay", "0"))
            is_on = relay_val in ("1", "ON", "on", "true", "True")
            if switch.relay_state != is_on:
                switch.relay_state = is_on
                switch.save(update_fields=["relay_state"])
                print(f"[KISTI_MQTT] {device_id} confirmed relay -> {'ON' if is_on else 'OFF'}")

        # ২. Heartbeat আপডেট, ৭ দিনের সেশন ট্র্যাকিং ও পেন্ডিং কমান্ড অটো-রিট্রাই
        elif topic.endswith("/heartbeat"):
            switch.last_heartbeat = now
            switch.save(update_fields=["last_heartbeat"])

            last_session = switch.uptime_sessions.first()
            # ৯০ সেকেন্ডের মধ্যে আগের হার্টবিট থাকলে একই সেশন চালু রাখবে, নাহলে নতুন সেশন বানাবে
            if last_session and (now - last_session.last_seen) <= timedelta(seconds=90):
                last_session.last_seen = now
                last_session.save(update_fields=["last_seen"])
            else:
                DeviceUptimeSession.objects.create(
                    switch=switch,
                    online_since=now,
                    last_seen=now
                )
                cleanup_old_sessions()

            # পেন্ডিং কমান্ড থাকলে (desired_state != relay_state) অটোমেটিক আবার পাঠাবে
            if switch.desired_state != switch.relay_state:
                print(f"[KISTI_MQTT] Pending cmd for {device_id}! Sending relay -> {'ON' if switch.desired_state else 'OFF'}")
                send_switch_command(device_id, switch.desired_state)

    except Exception as e:
        print(f"[KISTI_MQTT] Error processing message on {topic}: {e}")


def start_kisti_mqtt():
    global _client, _started
    with _lock:
        if _started:
            return
        _started = True

    def _run():
        global _client
        client = mqtt.Client(client_id="kisti_switch_backend_local")
        client.on_connect = on_connect
        client.on_message = on_message
        _client = client
        try:
            client.connect(MQTT_BROKER, MQTT_PORT, 60)
            client.loop_forever()
        except Exception as e:
            print(f"[KISTI_MQTT] Connection error: {e}")

    t = threading.Thread(target=_run, daemon=True)
    t.start()


def send_switch_command(device_id, turn_on: bool) -> bool:
    """অ্যাপ থেকে কমান্ড এলে বা রিট্রাই করার সময় EC800M মডিউলে পাঠানোর ফাংশন"""
    if _client is None:
        return False
    topic = f"smartswitch/{device_id}/cmd"
    payload = json.dumps({"relay": "1" if turn_on else "0"})
    try:
        result = _client.publish(topic, payload)
        return result.rc == mqtt.MQTT_ERR_SUCCESS
    except Exception as e:
        print(f"[KISTI_MQTT] Publish error: {e}")
        return False