#!/usr/bin/env python3
"""SolarSense – virtual detection station (Python twin of firmware/solarsense_node).

Same decision logic and same MQTT messages as the ESP32 firmware, so the whole chain
(Node-RED, InfluxDB, AI, dashboard) can be tested without the board:

  subscribes <root>/vision   camera detections {"yolo","dx",...} and phone sensors {"phone":{...}}
             <root>/alert    {"level":"alarm"} -> alarm on (red LED)
             <root>/cmd      {"armed":bool} / {"alarm":"off"}
  publishes  <root>/status   2x/s {"state","obj","label","zone","armed","alarm","light","sound","night","src"}
             <root>/event    detect / clear / armed / disarmed / online / ready

  rule 1  >= 3 detections less than 0.6 s apart = confirmed
  rule 2  only when armed                       -> "detect"
  rule 4  nothing seen for 1.5 s                -> "clear"

    python sim/node_sim.py [--profile public|local]
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vision"))
from common import load_settings, make_client, publish_json  # noqa: E402

CONFIRM_DETECTIONS = 3
SEEN_GAP = 0.6
CLEAR_TIMEOUT = 1.5
ALARM_TIMEOUT = 30
STATUS_PERIOD = 0.5
NIGHT_LIGHT_PCT = 30
ZONE_EDGE = 0.17


class Station:
    def __init__(self, client, s):
        self.c, self.s = client, s
        self.lock = threading.Lock()
        self.state, self.armed, self.alarm, self.alarm_since = "watch", True, False, 0.0
        self.label, self.dx, self.seen, self.last_seen = "", 0.0, 0, 0.0
        self.light, self.sound = None, None

    # -- helpers -----------------------------------------------------------------
    def zone(self) -> str:
        return "left" if self.dx < -ZONE_EDGE else ("right" if self.dx > ZONE_EDGE else "center")

    def seen_now(self) -> bool:
        return self.seen > 0 and time.time() - self.last_seen < SEEN_GAP

    def night(self) -> bool:
        return self.light is not None and self.light < NIGHT_LIGHT_PCT

    def event(self, typ: str, with_target: bool = False) -> None:
        p = dict(type=typ)
        if with_target:
            p.update(label=self.label, zone=self.zone())
        p.update(armed=self.armed, night=self.night())
        publish_json(self.c, self.s.topic("event"), p)
        print(f"[station] event {json.dumps(p)}")

    def status(self) -> None:
        obj = self.seen_now()
        p = dict(state="detected" if self.state == "detected" else "watch", obj=obj)
        if obj:
            p.update(label=self.label, zone=self.zone())
        p.update(armed=self.armed, alarm=self.alarm, night=self.night(), src="phone")
        if self.light is not None:
            p["light"] = self.light
        if self.sound is not None:
            p["sound"] = round(self.sound)
        publish_json(self.c, self.s.topic("status"), p)

    # -- MQTT --------------------------------------------------------------------
    def on_message(self, _c, _u, msg) -> None:
        try:
            doc = json.loads(msg.payload)
        except ValueError:
            return
        kind = msg.topic.rsplit("/", 1)[-1]
        with self.lock:
            if kind == "cmd":
                if isinstance(doc.get("armed"), bool):
                    self.set_armed(doc["armed"])
                if doc.get("alarm") == "off" and self.alarm:
                    self.alarm = False
                    print("[station] alarm off (remote command)")
            elif kind == "alert" and doc.get("level") == "alarm" and self.armed:
                self.alarm, self.alarm_since = True, time.time()
                print(f"[station] ALARM ON – {doc.get('label')}")
            elif kind == "vision":
                if isinstance(doc.get("phone"), dict):
                    self.light = doc["phone"].get("light_pct", self.light)
                    self.sound = doc["phone"].get("sound_db", self.sound)
                elif "dx" in doc and "desc" not in doc:
                    now = time.time()
                    self.seen = self.seen + 1 if now - self.last_seen < SEEN_GAP else 1
                    self.last_seen, self.dx, self.label = now, float(doc["dx"]), doc.get("yolo", "?")

    def set_armed(self, on: bool) -> None:
        self.armed = on
        self.event("armed" if on else "disarmed")
        if not on:
            self.alarm = False
            if self.state == "detected":
                self.event("clear", True)
                self.state = "watch"

    # -- decision (same as decide() in the firmware) --------------------------------
    def step(self) -> None:
        with self.lock:
            now = time.time()
            if self.alarm and now - self.alarm_since > ALARM_TIMEOUT:
                self.alarm = False
            if self.state == "watch":
                if self.seen >= CONFIRM_DETECTIONS and self.seen_now() and self.armed:   # rules 1 + 2
                    self.event("detect", True)
                    self.state = "detected"
            elif now - self.last_seen > CLEAR_TIMEOUT:                                  # rule 4
                self.event("clear", True)
                self.state, self.seen = "watch", 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", choices=["public", "local"], default=None)
    args = ap.parse_args()
    s = load_settings(args.profile, role="esp32")
    client = make_client(s, "node-sim")
    st = Station(client, s)

    def on_connect(c, _u, _f, rc, _p):
        print(f"[station] MQTT connected to {s.host}:{s.port} root '{s.root}' rc={rc}")
        for t in ("vision", "alert", "cmd"):
            c.subscribe(s.topic(t))
        st.event("online")
        st.event("ready")

    client.on_connect, client.on_message = on_connect, st.on_message
    client.connect(s.host, s.port, keepalive=15)
    client.loop_start()
    last = 0.0
    try:
        while True:
            st.step()
            if time.time() - last >= STATUS_PERIOD:
                last = time.time()
                with st.lock:
                    st.status()
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()


if __name__ == "__main__":
    main()
