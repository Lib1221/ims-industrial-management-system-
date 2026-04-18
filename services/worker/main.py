#!/usr/bin/env python3
"""
MQTT → IMS API ingestion. Subscribes to ims/zone/{slug}/telemetry (matches docs/mqtt-contract-v1.md).

Environment:
  IMS_API_BASE         API root (default http://127.0.0.1:8000)
  MQTT_BROKER          hostname (default 127.0.0.1)
  MQTT_PORT            port (default 1883)
  IMS_DEVICE_API_KEY   optional; sent as X-Device-Api-Key when API DEVICE_API_KEY is set
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    import paho.mqtt.client as mqtt
except ImportError:
    print("Install paho-mqtt: pip install paho-mqtt", file=sys.stderr)
    sys.exit(1)


def ingest_payload(api_base: str, zone_slug: str, payload: dict) -> None:
    body = {
        "device_id": payload.get("device_id"),
        "zone_id": zone_slug,
        "temperature_c": payload.get("temperature_c"),
        "smoke_ppm": payload.get("smoke_ppm"),
        "flame": payload.get("flame"),
    }
    if not body["device_id"]:
        print("skip: missing device_id", payload)
        return

    raw = json.dumps(body).encode("utf-8")
    url = f"{api_base.rstrip('/')}/api/v1/telemetry"
    headers = {"Content-Type": "application/json"}
    device_key = os.environ.get("IMS_DEVICE_API_KEY") or os.environ.get("DEVICE_API_KEY")
    if device_key:
        headers["X-Device-Api-Key"] = device_key
    req = Request(url, data=raw, headers=headers, method="POST")
    urlopen(req, timeout=10)


def main() -> None:
    api_base = os.environ.get("IMS_API_BASE", "http://127.0.0.1:8000")
    host = os.environ.get("MQTT_BROKER", "127.0.0.1")
    port = int(os.environ.get("MQTT_PORT", "1883"))

    def on_msg(_c: mqtt.Client, _u: dict | None, msg: mqtt.MQTTMessage) -> None:
        parts = msg.topic.split("/")
        if len(parts) < 4 or parts[0] != "ims" or parts[1] != "zone":
            return
        zone_slug = parts[2]
        try:
            data = json.loads(msg.payload.decode("utf-8"))
            ingest_payload(api_base, zone_slug, data)
        except json.JSONDecodeError as e:
            print("mqtt json error:", e)
        except (HTTPError, URLError, TimeoutError, OSError) as e:
            print("http ingest error:", e)

    cid = os.environ.get("MQTT_CLIENT_ID", "ims-worker")
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=cid,
    )
    client.on_message = on_msg

    print(f"MQTT worker connecting to {host}:{port}, forwarding to {api_base}")
    client.connect(host, port, keepalive=60)
    client.subscribe("ims/zone/+/telemetry", qos=1)
    client.loop_forever()


if __name__ == "__main__":
    main()
