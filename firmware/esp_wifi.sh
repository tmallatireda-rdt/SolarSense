#!/usr/bin/env bash
# Connect the ESP8266 station to a Wi-Fi network in ONE command, and flash SolarSense.
#
#   firmware/esp_wifi.sh "WiFi name"                 # password taken from this PC's saved Wi-Fi (NetworkManager)
#   firmware/esp_wifi.sh "WiFi name" "password"
#   firmware/esp_wifi.sh --public "WiFi name" ["password"]   # hotspots that isolate devices (e.g. S24):
#                                                            # public broker; then run with BRIDGE=1
# The PC must be on the SAME Wi-Fi (normal mode). Board on USB (PORT=/dev/ttyUSB0 by default).
# It: re-issues the broker certificate if the PC's IP changed · writes secrets.h · keeps a copy
# secrets_<mode>_<wifi>.h.bak · compiles + flashes · shows the board's log until it is connected.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
PORT="${PORT:-/dev/ttyUSB0}"
MODE=tls; if [ "${1:-}" = "--public" ]; then MODE=public; shift; fi
[ $# -ge 1 ] || { sed -n 2,11p "$0"; exit 1; }
SSID="$1"; WPASS="${2:-}"
if [ -z "$WPASS" ]; then
  WPASS=$(nmcli -s -g 802-11-wireless-security.psk connection show "$SSID" 2>/dev/null || true)
  [ -n "$WPASS" ] || { echo "No saved password for \"$SSID\" on this PC: give it as 2nd argument."; exit 1; }
fi
[ -e "$PORT" ] || { echo "Board not found on $PORT: plug the USB cable in."; exit 1; }
dk() { if docker ps >/dev/null 2>&1; then docker "$@"; else sg docker -c "docker $*"; fi; }

if [ "$MODE" = tls ]; then
  NOW=$(ip -4 route get 1.1.1.1 | grep -oP 'src \K\S+')
  CERT=$(openssl x509 -in server/mosquitto/certs/server.crt -noout -subject | grep -oP 'CN\s*=\s*\K[0-9.]+' || true)
  if [ "$NOW" != "$CERT" ]; then
    echo ">> PC is now $NOW (certificate was for ${CERT:-?}): new broker certificate"
    server/make_certs.sh >/dev/null
    dk start solarsense-mosquitto >/dev/null; dk restart solarsense-mosquitto >/dev/null
  fi
  firmware/make_secrets.sh "$SSID" "$WPASS" >/dev/null
else
  firmware/make_secrets.sh --public "$SSID" "$WPASS" >/dev/null
fi
SAFE=$(printf '%s' "$SSID" | tr -c 'A-Za-z0-9_-' '_')
cp firmware/solarsense_node/secrets.h "firmware/solarsense_node/secrets_${MODE}_${SAFE}.h.bak"
echo ">> Settings written for \"$SSID\" ($MODE). Compiling + flashing (≈1 min)…"
arduino-cli compile --fqbn esp8266:esp8266:nodemcuv2 -u -p "$PORT" firmware/solarsense_node 2>&1 | grep -E "error|Hash of data verified" || true
echo ">> Board log (30 s):"
PY="$ROOT/.venv/bin/python"; export PYTHONPATH="${PYTHONPATH:-}:/usr/lib/python3/dist-packages"
"$PY" - "$PORT" "$MODE" <<'PYEOF'
import serial, sys, time
s = serial.Serial(sys.argv[1], 115200, timeout=0.5)
end, buf = time.time() + 30, b""
while time.time() < end:
    line = s.readline()
    if not line:
        continue
    t = line.decode(errors="replace").strip()
    if t.strip(". "):
        print("   " + t[-120:])
    if '"ready"' in t:
        cmd = "BRIDGE=0 SOURCE=none ./run_wokwi.sh" if sys.argv[2] == "tls" else "SOURCE=none ./run_wokwi.sh   (bridge ON)"
        print(">> CONNECTED. Start the server side:  " + cmd); break
    if "MQTT failed" in t:
        buf += b"x"
        if len(buf) >= 3:
            print(">> Wi-Fi OK but no broker: is Docker running? Hotspot isolating devices? -> try --public"); break
PYEOF
