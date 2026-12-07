#!/usr/bin/env python3
"""Runs the Node-RED rules (nodered/flows.json) without Node-RED, for the simulation.

MQTT <-> this script <-> node sim/nodered_lite.js (executes the real function nodes).
In the real setup the same flows.json runs inside the Node-RED Docker container.

    python sim/nodered_lite.py [--profile public|local]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "vision"))
from common import load_settings, make_client  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", choices=["public", "local"], default=None)
    ap.add_argument("--flows", default=str(HERE.parent / "nodered" / "flows.json"))
    args = ap.parse_args()

    s = load_settings(args.profile, role="nodered")
    env = dict(os.environ, TOPIC_ROOT=s.root, INFLUX_TOKEN="")
    proc = subprocess.Popen(["node", str(HERE / "nodered_lite.js"), args.flows], env=env, text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1)
    client = make_client(s, "nodered-lite")

    def on_connect(c, _u, _f, rc, _p):
        print(f"[rules] MQTT connected to {s.host}:{s.port} root '{s.root}' rc={rc}")
        c.subscribe(s.topic("#"))

    def on_message(_c, _u, msg):
        if msg.topic.endswith("/status"):
            return                       # only used for history (InfluxDB), not by the rules
        try:
            payload = json.loads(msg.payload)
        except ValueError:
            return
        proc.stdin.write(json.dumps({"topic": msg.topic, "payload": payload}) + "\n")
        proc.stdin.flush()

    def pump():
        for line in proc.stdout:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if "publish" in o:
                p = o["publish"]
                client.publish(p["topic"], json.dumps(p["payload"], ensure_ascii=False), qos=1)
                print(f"[rules] -> {p['topic']} {json.dumps(p['payload'], ensure_ascii=False)}")
            elif "status" in o:
                st = o["status"]
                if st.get("text"):
                    print(f"[rules] ({st['node']}) {st['text']}")
            elif "log" in o:
                print(f"[rules] {o['log']}")

    threading.Thread(target=pump, daemon=True).start()
    client.on_connect, client.on_message = on_connect, on_message
    client.connect(s.host, s.port, keepalive=20)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
