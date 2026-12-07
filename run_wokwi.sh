#!/usr/bin/env bash
# SolarSense – detection station (real ESP32 or Wokwi) + our database.
#   Docker: Mosquitto + Node-RED (rules) + InfluxDB (history)
#   sim/wokwi_bridge.py : public broker (Wokwi) <-> our Mosquitto
#   vision/vision_service.py : camera + AI + dashboard on http://localhost:5000
# Usage:  ./run_wokwi.sh                (laptop webcam)
#         SOURCE=sim ./run_wokwi.sh     (no camera: simulated image)
#         SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh   (Android "IP Webcam")
#         BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh   (REAL ESP32 station, no Wokwi)
#         NODE=sim BRIDGE=0 SOURCE=... ./run_wokwi.sh   (no ESP32 at all: Python twin of the station)
#         SOURCE=none ./run_wokwi.sh   (only the cameras saved from the dashboard, vision/cameras.json)
# More cameras (phones by IP) can be added live from the dashboard, under the video.
# Ctrl+C stops the bridge and the dashboard (the Docker stack keeps running).
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
LOGS=sim/logs; mkdir -p "$LOGS"

# docker without sudo: plain "docker" once you have logged out/in, "sg docker" before that
if docker ps >/dev/null 2>&1; then DOCKER="docker"; else DOCKER="sg docker -c docker"; fi
dk() { if [ "$DOCKER" = docker ]; then docker "$@"; else sg docker -c "docker $*"; fi; }

if ss -ltnp 2>/dev/null | grep -q ':1883 .*python'; then
  echo "Port 1883 is used by the offline simulation (run_sim.sh). Stop it first (Ctrl+C in its terminal)."; exit 1
fi
echo "1/3 Starting Mosquitto + InfluxDB + Node-RED (Docker)…"
dk start solarsense-mosquitto solarsense-influxdb solarsense-nodered >/dev/null
sleep 3

export SOLARSENSE_PROFILE=local
pids=()
cleanup() { kill "${pids[@]}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

if [ "${BRIDGE:-1}" = 1 ]; then
  echo "2/3 Starting the Wokwi bridge (log: $LOGS/bridge.log)…"
  $PY -u sim/wokwi_bridge.py > "$LOGS/bridge.log" 2>&1 & pids+=($!)
else
  echo "2/3 No Wokwi bridge (real ESP32 talks to Mosquitto directly)"; : > "$LOGS/bridge.log"
fi
if [ "${NODE:-}" = sim ]; then
  echo "   + virtual detection station (sim/node_sim.py, log: $LOGS/node.log)"
  $PY -u sim/node_sim.py > "$LOGS/node.log" 2>&1 & pids+=($!)
fi
echo "3/3 Starting camera + AI + dashboard (log: $LOGS/vision.log)…"
$PY -u vision/vision_service.py --source "${SOURCE:-0}" > "$LOGS/vision.log" 2>&1 & pids+=($!)
sleep 4
echo
echo "Dashboard : http://localhost:5000   (login: DASH_USER / DASH_PASS in server/.env)"
echo "Node-RED  : http://localhost:1880   InfluxDB : http://localhost:8086"
echo "Now press ▶ in Wokwi. Bridge messages below (Ctrl+C to stop):"
echo
if [ "${BRIDGE:-1}" = 1 ]; then tail -n +1 -f "$LOGS/bridge.log"; else tail -n +1 -f "$LOGS/vision.log"; fi
