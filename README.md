# SolarSense – IoT intrusion-detection station

PFM IoT – Groupe 5 – FSSM Marrakech, 2026/2027

Cameras watch an area and an AI on the PC says what it sees (an unknown person, a group member, an animal…).
An **ESP8266 station** confirms the detection, watches a doorway with an **HC-SR04 ultrasonic tripwire** and drives
LEDs and a siren. **Node-RED** decides whether it is an intrusion, **InfluxDB** keeps the history, and the alarm
reaches the **web dashboard** and **Telegram** (with the photo). All messages travel over **MQTT** (Mosquitto, TLS).

```
cameras ─► YOLOv8n + identification (PC) ─► MQTT (Mosquitto, TLS) ─► Node-RED rules ─► InfluxDB
                                              ▲        │                       │
               ESP8266 station ───────────────┘        └──► dashboard :5000 ◄──┘──► Telegram
               (LEDs, siren, button, HC-SR04)
```

## Repository

```
firmware/solarsense_node/   station firmware (ESP8266 NodeMCU; also builds for ESP32 / Wokwi) + Wokwi circuit
firmware/esp_wifi.sh        put the station on a Wi-Fi network: certificate, settings, flashing, log
firmware/make_secrets.sh    writes secrets.h (Wi-Fi, MQTT, CA certificate) – called by esp_wifi.sh
vision/                     Python service: cameras, YOLOv8n, identification (faces / EfficientNet),
                            snapshots, Telegram, web server and API for the dashboard
dashboard/                  web app (FR/EN): station state, live cameras, AI results, history, arm / disarm / alarm off
nodered/flows.json          decision rules and history writes to InfluxDB
server/                     Docker: Mosquitto (TLS, passwords, ACL) + Node-RED + InfluxDB, setup and certificates
sim/                        offline simulation: dev broker, rule runner, Python twin of the station, Wokwi bridge
run_sim.sh                  full demo without hardware
run_wokwi.sh                real system (Docker + AI + dashboard, optional public-broker bridge)
```

Passwords, TLS keys and Wi-Fi settings are **not** in the repository: `server/setup.sh` and
`firmware/esp_wifi.sh` generate them on each PC (`server/.env`, `secrets.h`).

## Hardware

| Part | ESP8266 pin | Role |
|---|---|---|
| Green LED + resistor | D1 | armed |
| Yellow LED + resistor | D2 | something seen (camera or ultrasonic) |
| Red LED + resistor | RX (GPIO3) | alarm |
| Push button → GND | D7 | arm / disarm; during an alarm: alarm off |
| HC-SR04 | VCC → VIN (5 V), TRIG → D0, ECHO → 1 kΩ → D6, GND → G | tripwire |
| Passive buzzer | D8 → 100 Ω → buzzer → D5 (push-pull) | two-tone siren |
| FLASH key of the board | D3 | alarm off |

Serial runs TX-only (115200 baud), which frees RX for the red LED. Keep D3 and D4 free (boot pins).
Phone cameras use the *IP Webcam* app (Android) or any MJPEG / RTSP URL.

## Install (once per PC)

Linux with Docker, Python 3.10+, `arduino-cli` with the `esp8266:esp8266` core and the libraries
PubSubClient and ArduinoJson.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd server && ./setup.sh && cd ..      # passwords (server/.env), TLS certificates, Docker containers
```

Dashboard login: `admin` / `DASH_PASS` from `server/.env`.

## Run

**Simulation (no hardware, no Docker):**

```bash
./run_sim.sh                          # http://localhost:5000 – an intruder passes every 20 s
```

**Real station:**

1. Put the PC and the station on the same **2.4 GHz** Wi-Fi, plug the board in, then:
   ```bash
   firmware/esp_wifi.sh "WiFi name" ["password"]
   ```
   It issues the broker certificate for the PC's IP, writes `secrets.h`, flashes the firmware and waits for
   `>> CONNECTED`. On a hotspot that isolates devices, use `--public` (public broker + bridge, no TLS).
2. Start the server side:
   ```bash
   BRIDGE=0 SOURCE=none ./run_wokwi.sh   # cameras saved in the dashboard
   BRIDGE=0 ./run_wokwi.sh               # + the laptop webcam
   SOURCE=none ./run_wokwi.sh            # station in --public mode (bridge on)
   ```
3. Open `http://localhost:5000` (or `http://<pc-ip>:5000` from a phone) and add cameras by IP.

Node-RED: `http://localhost:1880` · InfluxDB: `http://localhost:8086`

## Decision rules

| Rule | Where | Condition | Action |
|---|---|---|---|
| 1 Confirmation | station | ≥ 7 consecutive YOLO detections (≈ 1.3 s) | presence confirmed |
| 2 Armed | station | system armed | `event detect`, yellow LED |
| 4 Lost | station | nothing seen for 1.5 s | `event clear` |
| 5 Alarm | Node-RED | watched object, armed, face not known | `alert` level alarm |
| 6 Night | station + PC | phone light < 30 % | torch on |
| 7 Intrusion | station + Node-RED | HC-SR04: < 80 cm and 20 cm closer than the empty scene for 0.5 s, armed | local siren + `alert` alarm |

The alarm runs until it is stopped (button, FLASH key or dashboard); new alarms are then ignored for 60 s.

## MQTT topics (root `solarsense`)

| Topic | Publisher | Content |
|---|---|---|
| `status` | station, 2/s | state, armed, alarm, light, sound, distance |
| `event` | station | detect, clear, armed, disarmed, intrusion, tamper, alarm_off, online, ready |
| `vision` | PC | YOLO detections (5/s), identification results, phone sensors |
| `alert` | Node-RED | alarm / info |
| `cmd` | dashboard | `{"armed":true}`, `{"armed":false}`, `{"alarm":"off"}` |

Each client has its own user and per-topic ACL (`server/mosquitto/config/acl`); only the dashboard may publish commands.

## Telegram and known faces

```bash
.venv/bin/python vision/telegram_setup.py <BOT_TOKEN>   # members press START in the bot, then run this
.venv/bin/python vision/telegram_setup.py --test        # test alarm with a photo
.venv/bin/python vision/enroll_face.py <Name>           # a known face never raises the alarm
```

Every alarm message has buttons **Stop the alarm · Disarm · Arm**; the bot also understands `/stop`, `/arm`,
`/disarm` and `/status`. It answers only the registered chats and publishes the command with the `app` MQTT account;
the station's confirmation is sent back to the chat.

## Wokwi

Create an ESP32 project on wokwi.com, paste `firmware/solarsense_node/solarsense_node.ino` and `diagram.json`,
add PubSubClient and ArduinoJson, run `./run_wokwi.sh` on the PC and start the simulation.

## Team

Adnane ERRAOUFI (project lead) · Charaf Eddine NAAI · Reda TMALLATI  
Supervised by Pr. Abdelali GRIF, Pr. Amal SATIF, Pr. Abdelmoula ABOUHILAL
