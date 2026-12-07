# SolarSense – ESP32 station: from the box to a working board

PFM IoT · FSSM Marrakech 2026/2027 · Groupe 5 · software version **v6** (2026-12-06)

This guide is for the group member who has the ESP32. It takes you from a new board to a station that talks to the SolarSense server. For the whole project, see `START_HERE.md` and `README.md`.

## How it fits together

```
phone camera(s) ──video──► PC (YOLO AI + dashboard + Mosquitto + Node-RED + InfluxDB)
                                   ▲  MQTT over Wi-Fi (TLS, port 8883)
                                   ▼
                     ESP32 station (this board): LEDs, buttons, touch wire
```

The ESP32 doesn't run the AI. It receives the PC's detections over MQTT, confirms them (≥ 3 detections in 0.6 s, system armed), then drives the LEDs. The ESP32 and the PC must be on **the same Wi-Fi network**.

## 1. Parts

- ESP32 DevKit (ESP32-WROOM-32, 30 or 38 pins) and a **data** USB cable. Some cables only charge: if the PC doesn't see the board, try another cable.
- Breadboard and jumper wires
- 3 LEDs (green, yellow, red) and 3 × 220 Ω resistors
- 2 push buttons
- 1 bare wire (the touch / tamper sensor)

## 2. Wiring

| ESP32 pin | Connect to | Role |
|---|---|---|
| GPIO 27 | 220 Ω → **green** LED (+, long leg) → GND | ON = armed and watching |
| GPIO 25 | 220 Ω → **yellow** LED → GND | blinking = something seen, steady = detection confirmed |
| GPIO 26 | 220 Ω → **red** LED → GND | blinking = ALARM |
| GPIO 32 | push button → GND | ARM / DISARM |
| GPIO 33 | push button → GND | ALARM OFF (the board's **BOOT** button does the same) |
| GPIO 4  | bare wire, other end free | touch it = "tamper" (alarm if armed) |
| GND     | the breadboard's − rail | common ground |

The buttons don't need resistors, because the firmware turns on the internal pull-ups. The on-board blue LED (GPIO 2) blinks while the board looks for Wi-Fi, then copies the red LED. The circuit is also in `firmware/solarsense_node/diagram.json`: paste it into wokwi.com to see it.

## 3. Install the tools (once)

### Arduino IDE 2 (Windows, macOS or Linux)

1. Install Arduino IDE 2 from arduino.cc.
2. **File → Preferences → Additional boards manager URLs**: add
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. **Tools → Board → Boards Manager**: search for `esp32` and install **"esp32 by Espressif Systems"**. Tested with version **4.0.0**; any 3.x or newer works.
4. **Tools → Manage Libraries**: install **PubSubClient** (by Nick O'Leary, 2.8) and **ArduinoJson** (by Benoit Blanchon, version **7**.x).
5. **USB driver**: if no port appears when the board is plugged in, install the driver for the chip next to the USB socket. For **CP2102**, use the Silicon Labs "CP210x VCP" driver. For **CH340**, use the WCH "CH340/CH341" driver. Linux needs no driver, but you may need `sudo usermod -aG dialout $USER`, then log out and back in.

### Or arduino-cli (Linux, command line)

```bash
arduino-cli core update-index --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install esp32:esp32 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli lib install PubSubClient ArduinoJson
```

## 4. Create `secrets.h` (Wi-Fi + server details)

The board needs four things: your Wi-Fi name and password, the server PC's IP address, the ESP32's MQTT password, and the server's certificate (`ca.crt`). Put them in `firmware/solarsense_node/secrets.h`. That file is private: **never commit it or post it in a group chat.** Pick one of the three options.

**Option A – automatic (recommended).** On the PC that runs the server, after `server/setup.sh`:

```bash
./firmware/make_secrets.sh "WiFi name" "WiFi password"
```

The script reads the password from `server/.env`, the certificate from `server/mosquitto/certs/ca.crt`, and the PC's IP from that certificate. It writes `secrets.h` ready to flash. If someone else runs the server, ask them to run this command and send you the file privately, then put it in `firmware/solarsense_node/`.

**Option B – by hand.** Copy `secrets.example.h` to `secrets.h` and fill in `WIFI_SSID`, `WIFI_PASS`, `MQTT_HOST` (the server PC's IP), `MQTT_PASS` (`MQTT_ESP32_PASS` in `server/.env`), and paste the contents of `ca.crt` between the `-----BEGIN/END CERTIFICATE-----` lines.

**Option C – quick test with no server (public broker).**

```bash
./firmware/make_secrets.sh --public "WiFi name" "WiFi password"
```

The board connects to the public test broker `broker.hivemq.com` with no encryption. Use this only to check that the board, Wi-Fi and MQTT work. On a PC, `./run_wokwi.sh` (with its bridge) forwards these messages to the server. Some school or office networks block port 1883, so this option may not work there.

## 5. Flash

1. Open `firmware/solarsense_node/solarsense_node.ino` in the Arduino IDE. Keep the folder name: it must match the `.ino` name.
2. **Tools → Board → esp32 → "ESP32 Dev Module"**. **Tools → Port**: pick the new port (Windows `COM3`/`COM5`…, Linux `/dev/ttyUSB0`, macOS `/dev/cu.usbserial-…`).
3. Click **Upload** (→). If you see `Failed to connect to ESP32 … waiting for packet header`, **hold the BOOT button** when "Connecting…" appears, and release it once the percentages start.

With arduino-cli:

```bash
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/solarsense_node
arduino-cli upload  -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 firmware/solarsense_node
```

## 6. Check that it works

Open **Tools → Serial Monitor** at **115200 baud**, then press the board's **EN/RST** button. You should see:

```
Touch sensor: enabled (base 60)
Wi-Fi: connecting to MyWiFi.....
Wi-Fi OK, IP 192.168.1.42
SolarSense detection station starting
MQTT connected to 192.168.1.19:8883 (root "solarsense")
[event] {"type":"online",...}
```

At start-up the green, yellow and red LEDs light one after the other (LED test). Then:

| Test | Expected result |
|---|---|
| Green LED on | the station is armed |
| Press the ARM button (32) | `[button] ARM / DISARM`, the green LED goes off or on |
| Touch the GPIO 4 wire while armed | `[touch] tamper`, the red LED blinks |
| Press ALARM OFF (33) or BOOT | `[button] ALARM OFF`, the red LED stops |
| Walk in front of the phone camera (server running) | yellow LED blinks, then goes steady, then `[detect] person confirmed`. An unknown face → red LED + ALARME on the dashboard |

The dashboard at `http://<pc-ip>:5000` shows "station online", and the Arm/Disarm/Stop buttons there act on the board.

## 7. Run the whole system (on the server PC)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once
cd server && ./setup.sh && cd ..                                       # once (Docker)
BRIDGE=0 SOURCE=http://<phone-ip>:8080/video ./run_wokwi.sh           # every time
```

The phone runs the **IP Webcam** app (Android, "Start server") or **DroidCam** (iPhone, `IP:4747`). More cameras can be added from the dashboard. With option C, run `./run_wokwi.sh` without `BRIDGE=0`.

## 8. Problems

| Symptom | Fix |
|---|---|
| No port in the IDE | Use a data cable and install the CP210x/CH340 driver (§3). |
| `Failed to connect … packet header` | Hold BOOT during "Connecting…". |
| `Wi-Fi: connecting…` forever, the blue LED blinks | Check the Wi-Fi name and password (case matters). The ESP32 only uses **2.4 GHz**, not 5 GHz. Phone hotspot: turn on "maximise compatibility" / 2.4 GHz. |
| `MQTT failed, rc=-2` | The board can't reach the PC. Check that they're on the same Wi-Fi and that `MQTT_HOST` is the PC's current IP. Start Docker (`docker ps` should list `solarsense-mosquitto`). Some networks isolate devices from each other: use a phone hotspot. |
| `rc=-2` and the PC's IP changed | On the PC: `server/make_certs.sh && docker restart solarsense-mosquitto`, then `./firmware/make_secrets.sh …` and flash again. The certificate must match the IP. |
| `rc=4` or `rc=5` | Wrong MQTT password: `MQTT_PASS` must equal `MQTT_ESP32_PASS` in the server's `server/.env`. |
| Touch fires on its own, or never | Use a shorter wire and don't let it touch other wires. Restart the board without touching the wire: it measures its reference value at start-up. |
| LED never lights | The LED is backwards (the long leg goes toward the resistor/GPIO), or the resistor isn't in the same rows. |

## What is in this folder

| Path | What it is |
|---|---|
| `README_ESP32.md` | This guide |
| `START_HERE.md`, `README.md`, `README2.md` | Whole-project guides (setup, MQTT topics, AI, what's new) |
| `firmware/solarsense_node/` | **ESP32 firmware** (`.ino`), `secrets.example.h`, Wokwi circuit |
| `firmware/make_secrets.sh` | Creates `secrets.h` from the server's passwords and certificate |
| `server/` | Docker: Mosquitto (TLS + ACL), Node-RED, InfluxDB, `setup.sh`, `make_certs.sh` |
| `nodered/` | Node-RED rules (cahier §6) |
| `vision/` | Cameras + YOLOv8n + face recognition + dashboard server (models included) |
| `dashboard/` | Web app (FR/EN) |
| `sim/` | Python twin of the ESP32, Wokwi bridge, offline simulation |
| `cahier/` | The subject (cahier des charges) |
| `presentation/` | Pitch decks FR/EN and promo videos |
| `archive/radar_v1/` | Old radar-turret version (reference only) |

Not included, on purpose: passwords (`server/.env`), `secrets.h`, TLS keys, face photos, and the Python venv. `server/setup.sh` and `firmware/make_secrets.sh` create them.
