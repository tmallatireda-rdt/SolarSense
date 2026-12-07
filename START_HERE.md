# SolarSense – start here (intrusion-detection station prototype kit)

PFM IoT · FSSM Marrakech 2026/2027 · Groupe 5

## What is in this zip

| Path | What it is |
|------|------------|
| `cahier/` | The subject (cahier des charges v2). |
| `firmware/solarsense_node/` | ESP32 **detection station** firmware: LEDs, buttons, touch wire. The Redmi phone is the camera. Also runs in Wokwi. |
| `archive/radar_v1/` | The former radar-turret version (motor lost), kept for reference only. |
| `server/` | Docker stack (Mosquitto, Node-RED, InfluxDB) and the setup scripts. |
| `nodered/` | The Node-RED flow (rule 5 and the history). |
| `vision/` | Camera, AI (YOLOv8n, faces, EfficientNet), Telegram, and the dashboard web server. The models are included. |
| `dashboard/` | The web application. |
| `sim/` | `node_sim.py` (Python twin of the ESP32), the Wokwi bridge, and the offline simulation tools. |
| `README.md` | Overview, how a detection works, MQTT topics, and all the ways to run it. |

Not included, on purpose: passwords (`server/.env`), `secrets.h`, TLS keys, face photos, and the Python venv. Step 1 below creates them on your PC.

## Parts for the prototype

ESP32 DevKit (USB), breadboard, 3 LEDs (green, yellow, red), 3 × 220 Ω resistors, 2 push buttons, jumper wires, and an Android phone with the **IP Webcam** app. Everything is on the same Wi-Fi network.:

```
GPIO 27 → 220 Ω → green LED → GND
GPIO 25 → 220 Ω → yellow LED (presence) → GND
GPIO 26 → 220 Ω → red LED → GND
GPIO 32 → button "ARM" → GND
GPIO 33 → button "ALARM OFF" → GND
GPIO 4 → bare wire (touch / tamper)
```

## 1. PC setup (once, Linux, needs Docker)

```bash
cd SolarSense
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd server && ./setup.sh && cd ..   # creates server/.env, the TLS certs and the passwords, then starts Docker
```

`server/.env` now holds every password. The dashboard login is `DASH_USER` / `DASH_PASS`.

## 2. Flash the ESP32 node

Step-by-step guide for a first-time flash (Arduino IDE, drivers, checks, problems): **`README_ESP32.md`**.

Quickest way: generate `secrets.h` on the PC that runs the server:

```bash
./firmware/make_secrets.sh "WiFi name" "WiFi password"
```

Or by hand:

```bash
cp firmware/solarsense_node/secrets.example.h firmware/solarsense_node/secrets.h
```

Edit `secrets.h` and set these values:
- your Wi-Fi name and password;
- `MQTT_HOST` = the PC's IP (`./server/make_certs.sh` prints it);
- `MQTT_PASS` = `MQTT_ESP32_PASS` from `server/.env`;
- the contents of `server/mosquitto/certs/ca.crt`, pasted into `MQTT_CA_CERT`.

Then compile and upload. This uses the Arduino IDE or `arduino-cli`, with the esp32 core and the PubSubClient and ArduinoJson libraries:

```bash
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/solarsense_node
arduino-cli upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 firmware/solarsense_node
```

## 3. Run

1. Start IP Webcam on the phone ("Start server") and note its address.
2. Run:

   ```bash
   BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh
   ```

3. Open the dashboard at http://localhost:5000, or at `http://<pc-ip>:5000` from the phone.
4. More cameras: under the video, type another phone's IP (Android IP Webcam `IP:8080`, iPhone DroidCam `IP:4747`) and click **Ajouter**. The AI watches every camera.

Other modes:
- Wokwi in the browser plus the database: `./run_wokwi.sh`, then press ▶ in Wokwi.
- No hardware at all: `SOURCE=0 ./run_sim.sh`.

More details are in `README.md`.

If the PC changes network, run `server/make_certs.sh && docker restart solarsense-mosquitto` and update `MQTT_HOST` in `secrets.h`.
