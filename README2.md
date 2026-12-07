# SolarSense v5 – how to run it

Fixed intrusion-detection station · PFM IoT · FSSM Marrakech 2026/2027 · Groupe 5

## What's new in v5

- **Smart surveillance system with as many cameras as you want.** Add phones (Android IP Webcam, iPhone DroidCam), the PC webcam or IP cameras from the dashboard by their IP address, and remove them with ✕. YOLO watches every camera; the strongest detection goes to the ESP32, and the AI result says which camera saw it. The list is saved in `vision/cameras.json`.
- **New dashboard look:** solid 3D Arm / Disarm / Stop-alarm buttons and a bright-green 3D "MQTT connected" badge.
- **Presentation kit** in `presentation/`: pitch decks (FR/EN, PPTX + PDF) and two short promo videos (FR 23 s, EN 21 s).

There are three ways to run it. They range from "nothing but a PC" to "the real station".

| Mode | What you need | Command |
|---|---|---|
| **A. Full simulation** | A Linux PC with Python 3.10+ | `./run_sim.sh` |
| **B. Real station** | PC with Docker, ESP32, LEDs/buttons, Android phone | `BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh` |
| **C. Wokwi** (simulated ESP32 in the browser) | PC with Docker, a webcam, internet | `./run_wokwi.sh`, then ▶ in Wokwi |

Every mode serves the dashboard on **http://localhost:5000**. From a phone on the same Wi-Fi, use `http://<pc-ip>:5000`. The FR/EN button is in the top right.

---

## 0. One-time install (all modes)

```bash
unzip SolarSense_v5.zip && cd SolarSense
python3 -m venv .venv
.venv/bin/pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu   # CPU-only PyTorch (smaller)
.venv/bin/pip install -r requirements.txt
```

The first time an animal is identified, the EfficientNet-B0 weights (about 20 MB) download automatically. This needs internet once.

---

## A. Full simulation (no hardware, no Docker)

```bash
./run_sim.sh                  # a simulated intruder walks through every 20 s
PERIOD=8 ./run_sim.sh         # more action: one every 8 s
SOURCE=0 ./run_sim.sh         # real laptop webcam + the real AI (walk in front of it)
```

This starts the following:
- `sim/mini_broker.py`: a small MQTT broker (ports 1883 and 9001);
- `sim/nodered_lite.py`: the **real** rules from `nodered/flows.json`;
- `vision/vision_service.py`: camera, AI and the dashboard;
- `sim/node_sim.py`: the Python twin of the ESP32 firmware.

**What you should see:**
- **A person or an animal** walks in. The zone lights up yellow, then "DETECTED", then ALARM (red banner) and the AI result.
- **A cup or a phone with nothing on it** gives "info: not in watch list" in the history, with no alarm.
- **The Arm / Disarm / Alarm off buttons** on the dashboard work. Disarmed means no detection is raised.

Press Ctrl+C to stop everything. The logs are in `sim/logs/`.

> If the Docker stack from mode B is running, stop its broker first (`docker stop solarsense-mosquitto`). Both use port 1883.

---

## B. Real station (ESP32 + phone + database)

**1. Server (once).** This needs Docker.

```bash
cd server && ./setup.sh && cd ..
```

`setup.sh` does the following:
- creates `server/.env`, which holds every password (the dashboard login is `DASH_USER` / `DASH_PASS`);
- creates the TLS certificates;
- starts Mosquitto (8883 TLS, 9001 WebSockets), Node-RED (:1880) and InfluxDB (:8086, bucket `detections`).

**2. Wiring.** Each LED goes through a 220 Ω resistor. The buttons go to GND (they use the internal pull-up).

```
GPIO 27 → 220 Ω → green LED  (armed)    → GND
GPIO 25 → 220 Ω → yellow LED (presence) → GND
GPIO 26 → 220 Ω → red LED    (alarm)    → GND
GPIO 32 → button ARM/DISARM → GND
GPIO 33 → button ALARM OFF  → GND
GPIO 4  → bare wire (touch / anti-tamper)
```

**3. Flash the ESP32.**

```bash
cp firmware/solarsense_node/secrets.example.h firmware/solarsense_node/secrets.h
```

Then edit `secrets.h` and fill in:
- your Wi-Fi name and password;
- `MQTT_HOST`, the PC's IP;
- `MQTT_PASS`, which is `MQTT_ESP32_PASS` from `server/.env`;
- the content of `server/mosquitto/certs/ca.crt`.

Then flash the board:

```bash
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/solarsense_node
arduino-cli upload  -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 firmware/solarsense_node
```

The libraries needed are **PubSubClient** and **ArduinoJson**.

**4. Phone.** Install **IP Webcam** (Android) and enable its light and sound sensors. Press "Start server" and note its address.

**5. Run.**

```bash
BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh
NODE=sim BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh   # no ESP32 at hand: Python twin instead
```

**6. Optional extras.**
- **Register a family member** (they will not trigger the alarm): `.venv/bin/python vision/enroll_face.py Reda`
- **Telegram**: put `TELEGRAM_TOKEN=` and `TELEGRAM_CHAT_IDS=id1,id2` in `server/.env`.

**If the PC changes network:** run `server/make_certs.sh && docker restart solarsense-mosquitto`, then put the new IP in `secrets.h`.

---

## C. Wokwi (the simulated half of the hybrid project)

1. On wokwi.com, create a new **ESP32** project.
2. Paste `firmware/solarsense_node/solarsense_node.ino` and `diagram.json`.
3. Add the **PubSubClient** and **ArduinoJson** libraries.
4. On the PC, run `./run_wokwi.sh`. It uses the laptop webcam; `SOURCE=sim ./run_wokwi.sh` runs without a camera. The script starts Docker, the AI and a bridge between the public broker that Wokwi uses and our Mosquitto.
5. Press ▶ in Wokwi. Use its buttons to arm or disarm and to stop the alarm.

---

## Why v4 is faster than the radar version

The first SolarSense was a **radar turret**: an ultrasonic sensor (HC-SR04) on a servo that swept 15°–165°. When it found something, it turned towards it, locked on, and only then asked the camera's AI what it was. The servo was lost, so v4 is a **fixed station where the camera itself is the detector**. That change made both the detection and the AI response faster.

### 1. Detection: the camera sees the whole area at once

| | Radar turret (v1–v3) | Detection station (v4) |
|---|---|---|
| Sensor | 1 ultrasonic beam (~15° wide) | Camera, whole field of view |
| Scan | Servo steps 3° every 35 ms: **≈ 1.8 s per sweep** (51 steps). A target just behind the beam waits **up to ≈ 3.6 s** to be hit. | **Every frame, 10 per second.** Nothing to wait for. |
| Start-up | 2 reference sweeps (≈ 3.6 s) to learn the empty room | Ready immediately |
| What it knows | "Something is 20 cm closer than before", at one angle | "A **person**, on the **left**, 91 % sure" |
| False triggers | Any moving thing: curtain, door, chair | Only people, animals and phones are reported |
| Confirmation | Track, then turn the servo to the target, then lock | **3 sightings in ≈ 0.4–0.6 s** |

In v4, a person who enters the frame is seen by YOLOv8n in **≈ 0.07 s** and confirmed by the ESP32 in **≈ 0.5 s**. The radar first had to sweep onto the person, which took up to several seconds, and a person walking across could leave the beam before it locked.

### 2. AI: identification starts immediately and is light

- **No servo to wait for.** In v3, identification started only after the `lock`: the turret turned and paused 0.15 s to let the servo settle before the snapshot. In v4 it starts on the `detect` event, and YOLO has already found the object's box.
- **A small model on the cropped box, not a large model on the whole image.** The first design used a local vision LLM (moondream, **≈ 30 s** per image; gemma3, ≈ 90 s). v4 uses YOLO's box and one small specialised model:
  - **a person**: face recognition (YuNet + SFace), which gives a family member's name or "unknown person";
  - **an animal or a phone screen**: EfficientNet-B0 (species, or what the screen shows).

  **≈ 0.2 s in total, 150× faster than the LLM.** The LLM is still there for comparison: `--stage2 llm`.
- **The ESP32 confirms on the YOLO stream itself.** It needs no sensor of its own, so there is no second measurement to wait for.

### Result (measured on our laptop, CPU only)

| Step | Time |
|---|---|
| YOLOv8n per frame | ≈ 0.07 s |
| Confirmation by the ESP32 (3 sightings) | ≈ 0.4–0.6 s |
| Identification (faces / EfficientNet) | ≈ 0.2 s |
| **From entering the frame to "unknown person → ALARM"** | **≈ 1 s** |

The cahier des charges requires a detection response under 1 s, identification under 5 s and video at 10 fps or more. v4 meets all three. The radar's sweep alone could take longer than 1 s.

The radar timings are computed from the old firmware's settings (`archive/radar_v1/solarsense_turret/`). The v4 timings were measured on our laptop.
