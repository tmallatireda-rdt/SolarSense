#!/usr/bin/env python3
"""SolarSense – bridge between the Wokwi simulation (public broker) and our own broker.

The ESP32 simulated on wokwi.com can only reach the internet, so it talks to the
public broker broker.hivemq.com (topic root "solarsense-g5"). This script copies its
messages into our Mosquitto (Docker, topic root "solarsense"), where Node-RED applies
the rules and writes the history into InfluxDB, exactly as with the real board.

    public  solarsense-g5/status, /event   ──►  local solarsense/status, /event
    public  solarsense-g5/alert, /cmd, /vision  ◄──  local solarsense/alert, /cmd, /vision

Each topic goes in one direction only, so no message can loop.

    .venv/bin/python sim/wokwi_bridge.py
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vision"))
from common import load_settings, make_client  # noqa: E402

UP = ("status", "event")                 # Wokwi -> our broker (Node-RED, InfluxDB, dashboard)
DOWN = ("alert", "cmd", "vision")        # our broker -> Wokwi (alarm LED, arm/disarm, camera detections)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true", help="do not print the status messages")
    args = ap.parse_args()

    pub = load_settings("public")
    loc = load_settings("local", role="nodered")     # account allowed to read/write solarsense/#
    count = {"up": 0, "down": 0}

    public = make_client(pub, "bridge-pub")
    local = make_client(loc, "bridge-loc")

    def on_pub_connect(c, _u, _f, rc, _p=None):
        print(f"[public] {'connected to' if rc == 0 else 'FAILED'} {pub.host}:{pub.port} ({rc})")
        for t in UP:
            c.subscribe(pub.topic(t))

    def on_loc_connect(c, _u, _f, rc, _p=None):
        print(f"[local ] {'connected to' if rc == 0 else 'FAILED'} {loc.host}:{loc.port} as {loc.user} ({rc})")
        for t in DOWN:
            c.subscribe(loc.topic(t))

    def up(_c, _u, m):
        name = m.topic.rsplit("/", 1)[-1]
        local.publish(loc.topic(name), m.payload, qos=m.qos)
        count["up"] += 1
        if name == "event" or not args.quiet and count["up"] % 20 == 1:
            print(f"  Wokwi → DB   {name}: {m.payload.decode(errors='replace')[:110]}")

    def down(_c, _u, m):
        name = m.topic.rsplit("/", 1)[-1]
        public.publish(pub.topic(name), m.payload, qos=m.qos)
        count["down"] += 1
        if "dx" not in m.payload.decode(errors="replace") or "desc" in m.payload.decode(errors="replace"):
            print(f"  PC → Wokwi   {name}: {m.payload.decode(errors='replace')[:110]}")

    public.on_connect, public.on_message = on_pub_connect, up
    local.on_connect, local.on_message = on_loc_connect, down
    local.connect(loc.host, loc.port, 30)
    public.connect(pub.host, pub.port, 30)
    local.loop_start()
    public.loop_start()
    print("Bridge running – Ctrl+C to stop")
    try:
        while True:
            time.sleep(30)
            print(f"[bridge] {count['up']} messages Wokwi→PC, {count['down']} PC→Wokwi")
    except KeyboardInterrupt:
        pass
    finally:
        public.loop_stop()
        local.loop_stop()


if __name__ == "__main__":
    main()
