#!/usr/bin/env bash
# (Re)issue the Mosquitto TLS certificate for this PC's current LAN IP.
# The CA (ca.crt/ca.key) is created once and then kept, so the ca.crt pasted in the
# ESP32 firmware stays valid when the PC changes network. Run after changing network:
#   server/make_certs.sh && docker restart solarsense-mosquitto
# Then use the printed IP as MQTT_HOST in firmware/solarsense_node/secrets.h (or run firmware/make_secrets.sh).
set -euo pipefail
cd "$(dirname "$0")/mosquitto/certs"
IP="${1:-$(ip -4 route get 1.1.1.1 | grep -oP 'src \K\S+')}"
if [ ! -f ca.key ]; then
  openssl req -new -x509 -days 1095 -nodes -keyout ca.key -out ca.crt -subj "/CN=SolarSense-CA" 2>/dev/null
  echo "new CA created – paste ca.crt into secrets.h"
fi
openssl req -new -nodes -keyout server.key -out server.csr -subj "/CN=$IP" 2>/dev/null
printf "subjectAltName=IP:%s,IP:127.0.0.1,DNS:localhost,DNS:mosquitto" "$IP" > san.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 365 -extfile san.ext 2>/dev/null
chmod 644 server.key
echo "server certificate issued for $IP (MQTT_HOST for the ESP32)"
