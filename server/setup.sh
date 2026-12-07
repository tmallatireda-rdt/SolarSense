#!/usr/bin/env bash
# First-time setup: hash MQTT passwords, then start the stack.
set -euo pipefail
cd "$(dirname "$0")"
# No .env yet (new PC): generate random passwords. To share ONE database between PCs,
# copy server/.env from the PC that ran setup.sh first instead.
if [ ! -f .env ]; then
  r() { openssl rand -hex 12; }
  cat > .env <<EOT
# SolarSense secrets — do NOT commit
MQTT_ESP32_PASS=$(r)
MQTT_NODERED_PASS=$(r)
MQTT_VISION_PASS=$(r)
MQTT_APP_PASS=$(r)
INFLUX_ADMIN_PASS=$(r)
INFLUX_TOKEN=$(openssl rand -hex 32)
DASH_USER=admin
DASH_PASS=$(r)
NODERED_ADMIN_PASS=$(r)
EOT
  chmod 600 .env
  echo "server/.env created with random passwords (dashboard login: admin / DASH_PASS)"
fi
# TLS certificate for the broker (needed for Mosquitto to start)
[ -f mosquitto/certs/server.crt ] || ./make_certs.sh
source .env
C=mosquitto/config
touch $C/passwd && : > $C/passwd
for u in esp32 nodered vision app; do
  var="MQTT_${u^^}_PASS"
  docker run --rm -v "$PWD/$C:/c" eclipse-mosquitto:2 mosquitto_passwd -b /c/passwd "$u" "${!var}"
done
chmod 644 $C/passwd $C/acl
# Node-RED editor login (user admin / NODERED_ADMIN_PASS) – bcrypt hash read by settings.js
if [ ! -s ../nodered/.admin_hash ]; then
  docker run --rm --entrypoint node -w /usr/src/node-red nodered/node-red:4.0 \
    -e "console.log(require('bcryptjs').hashSync(process.argv[1], 8))" "$NODERED_ADMIN_PASS" > ../nodered/.admin_hash
fi
docker compose up -d
docker compose ps
echo "Node-RED : http://localhost:1880"
echo "InfluxDB : http://localhost:8086  (admin / see .env)"
