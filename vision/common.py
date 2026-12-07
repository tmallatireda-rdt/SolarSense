"""Shared MQTT settings for the SolarSense PC programs.

Two profiles:
  public : Wokwi simulation. Wokwi's virtual Wi-Fi only reaches the internet,
           so everybody meets on the public HiveMQ broker (no password, no TLS,
           unique topic root). For demos/simulation only.
  local  : the real setup. Mosquitto on this PC (Docker), username/password,
           TLS on 8883, WebSockets on 9001 for the dashboard.

Values can be overridden by environment variables or by a .env file at the
project root (SOLARSENSE_PROFILE, MQTT_HOST, MQTT_PORT, MQTT_USER, MQTT_PASS,
MQTT_TLS, MQTT_CA, TOPIC_ROOT, MQTT_WS_URL).
"""
from __future__ import annotations

import json
import os
import ssl
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import paho.mqtt.client as mqtt

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env reader (KEY=VALUE lines); real env vars win."""
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(PROJECT_ROOT / ".env")
_load_dotenv(PROJECT_ROOT / "server" / ".env")   # generated MQTT passwords

PROFILES = {
    "public": dict(host="broker.hivemq.com", port=1883, tls=False, root="solarsense-g5",
                   ws_url="wss://broker.hivemq.com:8884/mqtt", user="", password=""),
    "local": dict(host="localhost", port=1883, tls=False, root="solarsense",
                  ws_url="ws://{browser}:9001", user="", password=""),
}


@dataclass
class MqttSettings:
    profile: str
    host: str
    port: int
    tls: bool
    root: str
    ws_url: str
    user: str = ""
    password: str = ""
    ca_file: str = ""
    topics: dict = field(default_factory=dict)

    def topic(self, name: str) -> str:
        return f"{self.root}/{name}"


def load_settings(profile: str | None = None, role: str = "vision") -> MqttSettings:
    """role = MQTT account to use in the local profile (esp32, vision, app, nodered)."""
    profile = profile or os.environ.get("SOLARSENSE_PROFILE", "public")
    base = dict(PROFILES[profile])
    if profile == "local":
        base["user"] = role
        base["password"] = os.environ.get(f"MQTT_{role.upper()}_PASS", "")
    host = os.environ.get("MQTT_HOST", base["host"])
    s = MqttSettings(
        profile=profile,
        host=host,
        port=int(os.environ.get("MQTT_PORT", base["port"])),
        tls=os.environ.get("MQTT_TLS", str(int(base["tls"]))) in ("1", "true", "yes"),
        root=os.environ.get("TOPIC_ROOT", base["root"]),
        ws_url=os.environ.get("MQTT_WS_URL", base["ws_url"]),   # {browser} = host typed in the browser
        user=os.environ.get("MQTT_USER", base["user"]),
        password=os.environ.get("MQTT_PASS", base["password"]),
        ca_file=os.environ.get("MQTT_CA", str(PROJECT_ROOT / "server/mosquitto/certs/ca.crt")),
    )
    return s


def make_client(s: MqttSettings, name: str) -> mqtt.Client:
    """Create a paho client already configured (credentials, TLS) – not yet connected."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=f"solarsense-{name}-{uuid.uuid4().hex[:6]}")
    if s.user:
        client.username_pw_set(s.user, s.password)
    if s.tls:
        client.tls_set(ca_certs=s.ca_file, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    client.reconnect_delay_set(1, 10)
    return client


def publish_json(client: mqtt.Client, topic: str, payload: dict, qos: int = 0) -> None:
    client.publish(topic, json.dumps(payload, ensure_ascii=False, separators=(",", ":")), qos=qos)
