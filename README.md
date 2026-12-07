# SolarSense – station de détection d'intrusion IoT (PFM IoT, Groupe 5)

A **smart surveillance system** watches an area. One or more cameras (Android or iPhone phones, the PC webcam, IP cameras) see what moves. The PC's AI says what it is (a person, a known group member, a cat, a phone showing a photo…). A real **ESP32** confirms the detection and drives the LEDs and buttons. Node-RED decides whether it is an intrusion, then alerts the dashboard, Telegram and the station itself. Everything is stored in InfluxDB.

Chain: **phone cameras (as many as you want) → YOLOv8n (PC) → ESP32 station → MQTT (Mosquitto, TLS) → Node-RED + InfluxDB → dashboard / Telegram / alarm LED**.

> The first version was a radar turret: an ultrasonic sensor on a servo that tracked targets. The motor/arm was lost, so the project became a fixed detection station. The old version is kept in `archive/radar_v1/`.

```
firmware/solarsense_node/   ESP32 station firmware (real board and Wokwi) + Wokwi circuit
vision/                     Python: cameras → YOLO → identification (faces / EfficientNet), Telegram, web server :5000
dashboard/                  Web app (FR/EN): station state, camera zones, live video of every camera, add/remove cameras by IP, AI result, history, arm/disarm/alarm off
nodered/flows.json          Rules (cahier §6) + history writes to InfluxDB
server/                     Docker: Mosquitto (TLS, passwords, ACL) + Node-RED + InfluxDB
sim/                        node_sim.py (Python twin of the ESP32), Wokwi bridge, dev broker, Node-RED rule runner
archive/radar_v1/           the former radar-turret version (not used)
```

## How a detection works

1. **YOLOv8n** analyses every camera frame (10/s). For each person or animal it sees (or a phone showing one), it publishes `vision {"yolo":"person","dx":-0.2,"zone":"left"}`, 5 times per second.
2. **The ESP32 station** confirms it. It needs ≥ 3 detections less than 0.6 s apart (rule 1), and the system must be armed (rule 2). It then publishes `event {"type":"detect","label":"person","zone":"left"}` and the yellow LED goes solid.
3. **The PC** takes a snapshot and identifies the object in ≈ 0.2 s. A person goes through face recognition: a group member is known, and nobody else is. An animal gets its species from EfficientNet. The result is published as `vision {"desc":"an unknown person","known":false,…}`.
4. **Node-RED rule 5** checks three things: the object is on the watch list, the system is armed, and the face is not known. If all three hold, it publishes `alert {"level":"alarm"}`. The red LED then blinks, the dashboard shows ALARME, and Telegram sends the photo.
5. When nothing has been seen for 1.5 s, the station publishes `event {"type":"clear"}` (rule 4).
6. Touching the wire on GPIO 4 publishes `event {"type":"tamper"}` and raises the alarm if armed. The ARM button and the ALARM OFF button work like the dashboard buttons.

## 1. Full simulation on the PC (no hardware, no Docker, no internet)

```bash
./run_sim.sh            # then open http://localhost:5000
```

This starts:
- a development MQTT broker;
- the Node-RED rules (the real `flows.json` code);
- a simulated camera, where an intruder walks through every 20 s (`PERIOD=8 ./run_sim.sh` for more action);
- `sim/node_sim.py`, the Python twin of the ESP32 firmware.

## 2. Real station (ESP32 + phone) with the database

1. Run `server/setup.sh` once. It creates `server/.env` (passwords) and the TLS certificates, then starts Mosquitto (8883 TLS, 9001 WebSockets), Node-RED (:1880) and InfluxDB (:8086, bucket `detections`).
2. Prepare the ESP32:
   1. Copy `firmware/solarsense_node/secrets.example.h` to `secrets.h`.
   2. Fill in the Wi-Fi settings, `MQTT_HOST` (the PC's IP), `MQTT_ESP32_PASS` from `server/.env`, and the contents of `server/mosquitto/certs/ca.crt`.
   3. Flash the board.
   4. Wiring: LEDs on 27 (green), 25 (yellow) and 26 (red), each through 220 Ω; buttons on 32 and 33 to GND; a bare wire on 4.
3. On the phone, start the **IP Webcam** app and enable its light and sound sensors.
4. Run `BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh`.
   No ESP32 at hand? Add `NODE=sim` to use the Python twin instead.
5. Open the dashboard at `http://<pc-ip>:5000` (works on a phone too). Log in with `DASH_USER` / `DASH_PASS` from `server/.env`. The FR/EN button is in the top right.
6. Telegram: put `TELEGRAM_TOKEN=` and `TELEGRAM_CHAT_IDS=id1,id2,id3` in `server/.env`.

### Several cameras

Any number of cameras can watch at the same time. In the dashboard, under the video, type a camera's address and an optional name (for example `192.168.1.23:8080` and "Entrée"), then click **Ajouter / Add**. **Webcam PC** adds the laptop camera. Each camera gets its own live tile with a ✕ to remove it.

- Android: **IP Webcam** app, type `IP:8080` (light/sound sensors and the night torch come from the first Android phone).
- iPhone: **DroidCam** app, type `IP:4747` (video only). iVCam does not work: it has no web stream.
- IP camera: type its full `http://…` or `rtsp://…` URL.

YOLO checks every camera in turn. The strongest detection goes to the ESP32, so an intruder seen by any camera is confirmed and identified; the AI result and the history say which camera saw it. Cameras added from the dashboard are saved in `vision/cameras.json` and come back after a restart. `SOURCE=none` starts with only those saved cameras.

## 3. Wokwi (the simulated half of the hybrid project)

1. On wokwi.com, create a new ESP32 project.
2. Paste `firmware/solarsense_node/solarsense_node.ino` and `diagram.json`.
3. Add the libraries **PubSubClient** and **ArduinoJson**.
4. On the PC, run `./run_wokwi.sh` (laptop webcam). It also starts the bridge between the public broker and our Mosquitto.
5. Press ▶ in Wokwi.

The webcam detections reach the simulated station. Use the Wokwi buttons to arm/disarm and to stop the alarm.

## AI on this laptop (measured)

- **YOLOv8n**: ≈ 0.07 s per frame, 80 object classes. Only people, animals and phones can start a detection.
- **Identification on `detect`** (`--stage2 light`, the default):
  - for a person: YuNet + SFace face recognition against `vision/faces/<Name>/`;
  - for an animal or a screen: EfficientNet-B0 on the YOLO box.
  - It takes **≈ 0.2 s** in total.
  - To register a member: `.venv/bin/python vision/enroll_face.py Reda`
- **Vision LLM** (`--stage2 llm --llm moondream`) is kept for the §7 comparison: ≈ 30 s per image on this CPU.

## MQTT topics (root `solarsense`; `solarsense-g5` on the public broker)

| Topic | From → to | Example |
|---|---|---|
| `status` | ESP32 → Node-RED, app (2/s) | `{"state":"watch","obj":true,"label":"person","zone":"left","armed":true,"alarm":false,"light":63,"sound":48,"night":false,"src":"phone"}` |
| `event` | ESP32 → Node-RED, vision, app | `{"type":"detect","label":"person","zone":"left","armed":true,"night":false}`. Types: detect, clear, armed, disarmed, tamper, alarm_off, online, ready |
| `vision` | PC → ESP32, Node-RED, app | detection stream `{"yolo":"person","conf":0.91,"dx":-0.21,"zone":"left","h":0.6}` · result `{"desc":"an unknown person","known":false,"stage":"light","latency_ms":230,"detect_id":…}` · phone sensors `{"phone":{"light_pct":45,"sound_db":52}}` |
| `alert` | Node-RED → ESP32, vision, app | `{"level":"alarm","label":"person","desc":"an unknown person","zone":"left"}` |
| `cmd` | App → ESP32, Node-RED | `{"armed":true}` · `{"alarm":"off"}` |

**When the PC changes network** (new IP address): run `server/make_certs.sh`, then `docker restart solarsense-mosquitto`. Then put the new IP in `secrets.h` as `MQTT_HOST`.
