#!/usr/bin/env bash
# SolarSense – full simulation on this PC, no hardware, no Docker, no internet needed.
#   dev broker (1883/9001) + rules (nodered/flows.json) + vision service (simulated camera)
#   + virtual detection station (sim/node_sim.py = Python twin of the ESP32 firmware)
# Open http://localhost:5000   (Ctrl+C stops everything)
# Real camera: SOURCE=0 ./run_sim.sh (laptop webcam) or SOURCE=http://<phone-ip>:8080/video
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
export SOLARSENSE_PROFILE=local DASH_PASS="${DASH_PASS:-}"   # no dashboard password for the local demo
LOGS=sim/logs; mkdir -p "$LOGS"
pids=()
cleanup() { kill "${pids[@]}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

$PY -u sim/mini_broker.py              > "$LOGS/broker.log" 2>&1 & pids+=($!)
sleep 1
$PY -u sim/nodered_lite.py             > "$LOGS/rules.log"  2>&1 & pids+=($!)
$PY -u vision/vision_service.py --source "${SOURCE:-sim}" --sim-period "${PERIOD:-20}" > "$LOGS/vision.log" 2>&1 & pids+=($!)
sleep 1
echo "Dashboard: http://localhost:5000   (logs in $LOGS/)"
$PY -u sim/node_sim.py & pids+=($!)
wait "${pids[-1]}"
