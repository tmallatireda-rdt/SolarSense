# SolarSense – Installation guide (from the cahier des charges)

Machine: Ubuntu 24.04, 16 GB RAM, Intel UHD (no NVIDIA GPU), Docker + Python 3.12 + Node 18 + VS Code already installed.

## What the spec needs, by layer

| Layer | Tool | Status on this PC |
|---|---|---|
| Firmware | Arduino IDE 2 (or PlatformIO) + ESP32 board package | missing |
| Firmware libs | PubSubClient, ArduinoJson, ESP32Servo | missing |
| Simulation | Wokwi (web, or VS Code extension) | web OK |
| Broker | Mosquitto (TLS 8883 + WebSockets) | missing |
| Rules / flows | Node-RED + node-red-contrib-influxdb | missing |
| History | InfluxDB 2.x | missing |
| AI / video | Python venv: opencv-python, ultralytics, flask, paho-mqtt, requests, ollama | missing |
| Local vision LLM | Ollama + gemma3:4b / qwen2.5vl:3b | missing |
| Alerts | Telegram bot (BotFather) | to create |
| Code hosting | Git + GitHub repo | git OK |

## Step 0 – System prep

```bash
sudo apt update
sudo apt install -y build-essential python3-venv python3-pip openssl mosquitto-clients
sudo usermod -aG dialout,docker $USER   # serial upload to ESP32 + docker without sudo
# log out and back in (or reboot) for groups to apply
```

## Step 1 – Arduino IDE + ESP32 support

1. Download Arduino IDE 2 AppImage from https://www.arduino.cc/en/software
   ```bash
   sudo apt install -y libfuse2t64
   chmod +x ~/Downloads/arduino-ide_*_Linux_64bit.AppImage
   ```
2. File → Preferences → Additional boards manager URLs:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Boards Manager → install **esp32 by Espressif Systems**.
4. Library Manager → install **PubSubClient** (Nick O'Leary), **ArduinoJson** (Benoit Blanchon, v7), **ESP32Servo** (Kevin Harrington).
5. Boards to select: `ESP32 Dev Module` (DevKit) and `AI Thinker ESP32-CAM` (camera).
6. ESP32-CAM firmware start point: File → Examples → ESP32 → Camera → **CameraWebServer** (set model `CAMERA_MODEL_AI_THINKER`, put Wi-Fi creds). Stream = `http://<cam-ip>:81/stream`.

Note: `radar/sketch.ino` targets Arduino Uno (`Servo.h`, pins 3–9). It must be ported to ESP32: `ESP32Servo.h`, ESP32 GPIOs, WiFi + MQTT.

## Step 2 – Backend stack with Docker (Mosquitto + Node-RED + InfluxDB)

Folder layout:
```
server/
  docker-compose.yml
  mosquitto/config/mosquitto.conf
  mosquitto/config/passwd
  mosquitto/config/acl
  mosquitto/certs/  (ca.crt, server.crt, server.key)
```

`docker-compose.yml`:
```yaml
services:
  mosquitto:
    image: eclipse-mosquitto:2
    ports: ["1883:1883", "8883:8883", "9001:9001"]
    volumes:
      - ./mosquitto/config:/mosquitto/config
      - ./mosquitto/certs:/mosquitto/certs
      - mosq-data:/mosquitto/data
    restart: unless-stopped
  influxdb:
    image: influxdb:2.7
    ports: ["8086:8086"]
    environment:
      DOCKER_INFLUXDB_INIT_MODE: setup
      DOCKER_INFLUXDB_INIT_USERNAME: admin
      DOCKER_INFLUXDB_INIT_PASSWORD: change-me-please
      DOCKER_INFLUXDB_INIT_ORG: solarsense
      DOCKER_INFLUXDB_INIT_BUCKET: radar
    volumes: [influx-data:/var/lib/influxdb2]
    restart: unless-stopped
  nodered:
    image: nodered/node-red:4.0
    ports: ["1880:1880"]
    volumes: [nodered-data:/data]
    depends_on: [mosquitto, influxdb]
    restart: unless-stopped
volumes: {mosq-data: {}, influx-data: {}, nodered-data: {}}
```

TLS certificates (self-signed CA; replace 192.168.1.X with the PC's LAN IP):
```bash
cd server/mosquitto/certs
openssl req -new -x509 -days 365 -nodes -keyout ca.key -out ca.crt -subj "/CN=SolarSense-CA"
openssl req -new -nodes -keyout server.key -out server.csr -subj "/CN=192.168.1.X"
printf "subjectAltName=IP:192.168.1.X,DNS:localhost" > san.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 365 -extfile san.ext
chmod 644 server.key
```
The content of `ca.crt` gets pasted into the ESP32 sketch (`WiFiClientSecure::setCACert`).

`mosquitto.conf`:
```
persistence true
persistence_location /mosquitto/data/
allow_anonymous false
password_file /mosquitto/config/passwd
acl_file /mosquitto/config/acl

listener 1883 localhost
listener 8883
cafile /mosquitto/certs/ca.crt
certfile /mosquitto/certs/server.crt
keyfile /mosquitto/certs/server.key

listener 9001
protocol websockets
```
(For the dashboard, WebSockets on 9001 is simplest on the LAN; add `certfile/keyfile` to it for wss — the browser must then trust the CA.)

Users + per-topic rights (only `app` may publish on `solarsense/cmd`):
```bash
docker run --rm -v $PWD/mosquitto/config:/c eclipse-mosquitto:2 mosquitto_passwd -c -b /c/passwd esp32 PASS1
docker run --rm -v $PWD/mosquitto/config:/c eclipse-mosquitto:2 mosquitto_passwd -b /c/passwd nodered PASS2
docker run --rm -v $PWD/mosquitto/config:/c eclipse-mosquitto:2 mosquitto_passwd -b /c/passwd vision PASS3
docker run --rm -v $PWD/mosquitto/config:/c eclipse-mosquitto:2 mosquitto_passwd -b /c/passwd app PASS4
```
`acl`:
```
user esp32
topic write solarsense/radar
topic write solarsense/event
topic read  solarsense/alert
topic read  solarsense/cmd
user nodered
topic readwrite solarsense/#
user vision
topic write solarsense/vision
topic read  solarsense/event
user app
topic read  solarsense/#
topic write solarsense/cmd
```

Start & test:
```bash
cd server && docker compose up -d
mosquitto_sub -h localhost -p 8883 --cafile mosquitto/certs/ca.crt -u app -P PASS4 -t 'solarsense/#' -v
```
- Node-RED: http://localhost:1880 → Manage palette → install `node-red-contrib-influxdb` (and `node-red-contrib-telegrambot` if alerts are sent from Node-RED).
- InfluxDB: http://localhost:8086 → create an API token for Node-RED.

## Step 3 – Ollama + vision models

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull gemma3:4b       # ~3.3 GB
ollama pull qwen2.5vl:3b    # ~3.2 GB  (second size for the comparison)
ollama pull moondream       # ~1.7 GB  fast fallback
ollama run gemma3:4b "hello"
```
Warning: no GPU here → CPU inference. A 3–4B vision model may take >5 s per image on this CPU; measure early. If too slow, use `moondream` or the online-API fallback mentioned in §7.

## Step 4 – Python AI service

```bash
cd ~/Documents/9raya/iot/projects
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install opencv-python ultralytics flask paho-mqtt requests ollama python-telegram-bot python-dotenv
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"   # downloads weights (~6 MB)
```
ultralytics pulls PyTorch (CPU, ~1–2 GB). To keep it smaller, install CPU torch first:
`pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`

## Step 5 – Telegram bot

1. In Telegram, talk to **@BotFather** → `/newbot` → keep the token.
2. Each member sends a message to the bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` to read each `chat.id`.
3. Store token + allowed chat IDs in `.env` (never commit it).

## Step 6 – Dashboard

Plain HTML/JS served by Flask (or Node-RED static), using:
- MQTT.js over WebSockets (`https://unpkg.com/mqtt@5.10.1/dist/mqtt.min.js`)
- `<canvas>` for the radar, `<img src="http://<cam-ip>:81/stream">` for live video.

## Step 7 – Wokwi

- Web: https://wokwi.com → new ESP32 project (the existing `radar/` is an Uno project).
- Wokwi's simulated ESP32 reaches the internet via `Wokwi-GUEST` Wi-Fi, but NOT your LAN broker. For the sim, either use a public test broker (`test.mosquitto.org:8883`) or the **Wokwi VS Code extension** + Wokwi private gateway to reach the local Mosquitto.

## Step 8 – GitHub

```bash
cd ~/Documents/9raya/iot/projects && git init
printf ".venv/\n.env\n*.pt\nserver/mosquitto/certs/*.key\nserver/mosquitto/config/passwd\n" > .gitignore
gh auth login   # or create the repo on github.com
```

## Hardware shopping list (§9)
ESP32 DevKit, ESP32-CAM + ESP32-CAM-MB, HC-SR04P (3.3 V version), MG90S servo, LDR + 10 kΩ, active buzzer, red + green LEDs + 2×220 Ω, 5 V 2 A supply (common ground), breadboard, jumper wires, turret support.
