"""Publish operator commands to devices via MQTT (ECE firmware subscribes to ims/device/{id}/cmd)."""

from __future__ import annotations

import json
import logging
import uuid
from urllib.parse import urlparse

import paho.mqtt.publish as publish

from app.config import settings

log = logging.getLogger(__name__)


def _broker_host_port() -> tuple[str, int]:
    url = settings.mqtt_url or "mqtt://localhost:1883"
    if url.startswith("mqtt://"):
        url = url[7:]
    if ":" in url:
        h, p = url.split(":", 1)
        return h, int(p.split("/")[0])
    return url, 1883


def publish_device_command(*, device_external_id: str, action: str, requested_by: str) -> None:
    """Fire-and-forget publish. Raises on failure so API can return 503."""
    topic = f"ims/device/{device_external_id}/cmd"
    host, port = _broker_host_port()
    payload = {
        "schema": 1,
        "action": action,
        "requested_by": requested_by,
        "request_id": str(uuid.uuid4()),
    }
    body = json.dumps(payload)
    publish.single(topic, body, hostname=host, port=port, qos=1)
    log.info("MQTT publish %s -> %s", topic, action)
