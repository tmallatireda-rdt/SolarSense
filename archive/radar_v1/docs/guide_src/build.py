"""Builds docs/SolarSense_Architecture_Guide.html (then printed to PDF with Chrome)."""
import html
import json
import re
import sys
from pathlib import Path

import figures as F

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])


def rd(p):
    return (ROOT / p).read_text()


def code(s, lang=""):
    return f'<pre class="code">{html.escape(s.strip(chr(10)))}</pre>'


def between(text, start, end, include_end=False):
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[i:j + (len(end) if include_end else 0)]


def func_c(text, signature):
    """Extracts a C/C++ function body by brace matching."""
    i = text.index(signature)
    j = text.index("{", i)
    depth = 0
    for k in range(j, len(text)):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return text[i:k + 1]
    raise ValueError(signature)


flows = json.loads(rd("nodered/flows.json"))
fn = {n.get("name"): n.get("func") for n in flows if n["type"] == "function"}
turret = rd("firmware/solarsense_turret/solarsense_turret.ino")
node = rd("firmware/solarsense_node/solarsense_node.ino")
vision = rd("vision/vision_service.py")
compose = rd("server/docker-compose.yml")
mconf = rd("server/mosquitto/config/mosquitto.conf")
acl = rd("server/mosquitto/config/acl")
bridge = rd("sim/wokwi_bridge.py")
appjs = rd("dashboard/app.js")


def fig(svg, caption):
    return f'<figure>{svg}<figcaption>{caption}</figcaption></figure>'


CSS = """
@page { size: A4; margin: 13mm 13mm 14mm; @bottom-right { content: counter(page); } }
:root { --ink:#17201d; --muted:#5d6b66; --line:#cfd8d4; --acc:#0f7a55; --soft:#eef4f1; }
* { box-sizing: border-box; }
body { font: 9.7pt/1.48 "Noto Sans","DejaVu Sans",Arial,sans-serif; color: var(--ink); margin: 0; }
h1 { font-size: 24pt; margin: 0 0 4px; color:#0c3d2c; }
h2 { font-size: 15pt; margin: 18px 0 8px; padding: 4px 10px; background: #0f7a55; color: #fff; border-radius: 4px; break-after: avoid; }
h2.l1 { background:#1f6fb2 } h2.l2 { background:#2e7d32 } h2.l3 { background:#ef6c00 } h2.l4 { background:#7b1fa2 }
h3 { font-size: 11.5pt; margin: 14px 0 5px; color: #0c3d2c; border-bottom: 1.5px solid var(--line); padding-bottom: 2px; break-after: avoid; }
h4 { font-size: 10pt; margin: 10px 0 3px; color: #0c3d2c; break-after: avoid; }
p { margin: 4px 0 6px; } ul, ol { margin: 3px 0 7px; padding-left: 19px; } li { margin: 2px 0; }
table { width: 100%; border-collapse: collapse; margin: 6px 0 9px; font-size: 8.8pt; break-inside: avoid; }
th, td { border: 1px solid var(--line); padding: 3px 6px; text-align: left; vertical-align: top; }
th { background: var(--soft); }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.3pt; background: #f1f4f3; padding: 0 3px; border-radius: 3px; }
pre.code { font-family: "DejaVu Sans Mono", monospace; font-size: 7.7pt; line-height: 1.35; background: #f6f8f7; border: 1px solid var(--line);
  border-left: 4px solid var(--acc); border-radius: 4px; padding: 6px 9px; margin: 4px 0 8px; white-space: pre-wrap; break-inside: avoid; }
figure { margin: 6px 0 8px; break-inside: avoid; } figcaption { font-size: 8.3pt; color: var(--muted); margin-top: 2px; }
.sub { color: var(--muted); }
.key { border: 1px solid #b7dcc9; background: #f0f8f4; border-radius: 6px; padding: 6px 10px; margin: 6px 0 9px; break-inside: avoid; }
.key b.t { color:#0c3d2c; }
.warn { border-left: 4px solid #e0a000; background: #fff8e6; padding: 5px 10px; margin: 6px 0 9px; break-inside: avoid; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.pb { break-before: page; }
.cover { border-left: 8px solid var(--acc); padding: 6px 0 6px 16px; margin: 30px 0 18px; }
.qa { break-inside: avoid; margin: 0 0 7px; } .qa b { color: #0c3d2c; }
.toc td { border: none; padding: 1.5px 6px; font-size: 9.5pt; }
"""

H = []
A = H.append

# =========================================================================== cover
A("""
<div class="cover">
<h1>SolarSense – how every piece works</h1>
<div style="font-size:12pt">The 4 IoT layers of the cahier des charges, the code, the wiring, MQTT and Node-RED – explained</div>
<div class="sub" style="margin-top:6px">PFM IoT · Filière SI 3<sup>e</sup> année · FSSM Marrakech 2026/2027 · Groupe 5 – Adnane Erraoufi, Charaf Eddine Naai, Reda Tmallati</div>
</div>
<div class="key"><b class="t">The project in three sentences.</b> A turret sweeps the area with an ultrasonic sensor (or, in phone mode, a phone camera watches it).
When something new appears, the ESP32 locks onto it and tells the PC over <b>MQTT</b>; the PC's AI says what it is.
<b>Node-RED</b> decides whether it is an intrusion, sends the alarm back to the device, to the dashboard and to Telegram, and stores everything in <b>InfluxDB</b>.</div>

<table class="toc">
<tr><td><b>Part 0</b> The big picture – 4 layers, one detection step by step</td><td><b>Part 5</b> Layer 4 – Application (dashboard, Telegram)</td></tr>
<tr><td><b>Part 1</b> Layer 1 – Perception (sensors, actuators, wiring)</td><td><b>Part 6</b> The code, file by file</td></tr>
<tr><td><b>Part 2</b> Layer 2 – Network (ESP32, MQTT, Mosquitto, TLS)</td><td><b>Part 7</b> Simulation and the hybrid modes</td></tr>
<tr><td><b>Part 3</b> Layer 3 – Processing (Node-RED, InfluxDB)</td><td><b>Part 8</b> Questions you may be asked – with answers</td></tr>
<tr><td><b>Part 4</b> Layer 3 – the AI (YOLO, faces, EfficientNet)</td><td><b>Annex</b> Ports, accounts, commands</td></tr>
</table>

<h3>Words you must know</h3>
<table>
<tr><th style="width:17%">Word</th><th>Meaning in this project</th></tr>
<tr><td>ESP32</td><td>Microcontroller with Wi-Fi (Espressif). Runs our C++ firmware (Arduino framework). The "gateway" between the sensors and the network.</td></tr>
<tr><td>MQTT</td><td>Light publish/subscribe messaging protocol over TCP. Clients publish messages on <i>topics</i>; a <i>broker</i> forwards them to the clients subscribed to those topics.</td></tr>
<tr><td>Broker</td><td>The MQTT server. Ours is <b>Mosquitto</b> (Eclipse), running in Docker on the PC. In Wokwi: the public broker <code>broker.hivemq.com</code>.</td></tr>
<tr><td>Topic</td><td>Hierarchical name of a message stream, e.g. <code>solarsense/radar</code>. <code>#</code> = every sub-topic, <code>+</code> = one level.</td></tr>
<tr><td>Payload</td><td>Content of an MQTT message. Ours is always JSON, e.g. <code>{"angle":72,"dist":148}</code>.</td></tr>
<tr><td>Node-RED</td><td>Visual flow-based programming tool (Node.js). Our processing layer: it receives every message, applies the alarm rule and writes the history.</td></tr>
<tr><td>InfluxDB</td><td>Time-series database: each record has a timestamp. Organisation <code>solarsense</code>, bucket <code>radar</code>.</td></tr>
<tr><td>Docker</td><td>Runs Mosquitto, Node-RED and InfluxDB as isolated containers described in <code>server/docker-compose.yml</code>.</td></tr>
<tr><td>TLS</td><td>Encryption of the connection (like HTTPS). MQTT over TLS uses port 8883.</td></tr>
<tr><td>ACL</td><td>Access Control List: which MQTT user may read/write which topic.</td></tr>
<tr><td>YOLOv8n</td><td>Small, fast object detection neural network (80 classes: person, cat, dog, cell phone…). Gives a box + class + confidence.</td></tr>
<tr><td>Wokwi</td><td>Online simulator of microcontrollers; runs the same firmware on a virtual ESP32 with virtual parts.</td></tr>
<tr><td>Lock / track / lost</td><td>The turret states: stop on an object (lock), follow it (track), lose it and return to patrol (lost).</td></tr>
</table>
""")

# =========================================================================== part 0
A('<h2 class="pb">Part 0 – The big picture</h2>')
A(fig(F.fig_layers(), "Figure 1 – The 4 layers required by the cahier des charges (§4) and what we put in each one."))
A("""
<table>
<tr><th style="width:15%">Layer (cahier §4)</th><th style="width:28%">Requirement of the subject</th><th>Our answer</th></tr>
<tr><td><b>1. Perception</b></td><td>≥ 2 sensors of different natures and ≥ 1 actuator</td><td>Sensors: ultrasonic HC-SR04P (distance), camera (image), LDR (light) – or in phone mode: phone camera, phone light + sound sensors, 2 buttons, touch sensor. Actuators: servo, buzzer, red/green(/yellow) LEDs, camera flash / phone torch.</td></tr>
<tr><td><b>2. Network / gateway</b></td><td>A microcontroller sending data with a named IoT protocol</td><td>ESP32 on Wi-Fi, JSON over <b>MQTT</b> to Mosquitto (port 8883, TLS + password, ACL). Video goes over HTTP (MJPEG) because MQTT is not made for video streams.</td></tr>
<tr><td><b>3. Processing</b></td><td>History storage and ≥ 1 automatic decision rule</td><td><b>Node-RED</b> applies rule 5 (alarm) and writes every message into <b>InfluxDB</b>. The ESP32 applies rules 1–4 locally (detection, lock, tracking, loss). The Python service runs the AI.</td></tr>
<tr><td><b>4. Application</b></td><td>Real-time interface with history and ≥ 1 command or alert</td><td>Web dashboard (radar, live video, AI answer, history, arm / disarm / alarm-off buttons), Telegram alerts with photo, LEDs + buzzer on the device.</td></tr>
</table>
<h3>One detection, step by step</h3>
<p>The best way to understand the system is to follow one intruder. Each arrow below is one MQTT message (except the database writes, which are HTTP).</p>
""")
A(fig(F.fig_sequence(), "Figure 2 – Sequence of one detection. ① the ESP32 sees a deviation confirmed twice; ② it locks and publishes the event; ③ the PC takes a snapshot and identifies it; ④ it publishes the result; ⑤ Node-RED's rule 5 decides the alarm; ⑥ the device, the dashboard and Telegram react; ⑦ a user stops the alarm; ⑧ the object leaves."))
A("""
<div class="key"><b class="t">Why this split?</b> The ESP32 does what must be fast and local (measuring, turning, following – rules 1 to 4);
the PC does what needs computing power (AI) and a global view (alarm decision, history, users). MQTT links them, so each part can be replaced
(real board ↔ Wokwi ↔ Python twin; ESP32-CAM ↔ phone ↔ webcam) without touching the others: <b>they only have to speak the same topics and JSON</b>.</div>
""")

# =========================================================================== part 1
A('<h2 class="l1 pb">Part 1 – Layer 1: Perception (sensors and actuators)</h2>')
A("""
<p>Perception = the physical world → numbers, and numbers → physical actions. Two hardware versions exist and use the same software chain:</p>
<ul><li><b>Turret version</b> (cahier §9, and the Wokwi simulation): ultrasonic sensor on a servo, LDR, buzzer, LEDs, ESP32-CAM.</li>
<li><b>Phone version</b> (what we can build now without ultrasonic sensor/servo): ESP32 with LEDs, buttons and a touch wire; the Redmi phone is the camera and the light/sound sensor.</li></ul>
<h3>1.1 The sensors – how each one measures</h3>
<table>
<tr><th style="width:17%">Sensor</th><th style="width:15%">Physical quantity</th><th>How it works / how the code reads it</th></tr>
<tr><td><b>HC-SR04P</b> ultrasonic</td><td>distance (2–400 cm, useful ≈ 250)</td><td>A 10 µs HIGH pulse on <b>TRIG</b> makes it emit 8 ultrasonic bursts at 40 kHz. <b>ECHO</b> then stays HIGH for the time the sound took to go and come back. <code>pulseIn(ECHO, HIGH, 25000)</code> measures it in µs. Sound travels 343 m/s = 0.0343 cm/µs, and the path is out-and-back, so <b>d = t × 0.0343 / 2</b>. No echo within 25 ms → 400 cm ("nothing"). The <b>P</b> version works at 3.3 V, the ESP32's logic level (a 5 V ECHO would need a voltage divider).</td></tr>
<tr><td><b>LDR</b> (photoresistor) + 10 kΩ</td><td>light level</td><td>Its resistance drops when lit. In a voltage divider the middle point voltage changes with light; the ESP32 reads it with its 12-bit ADC (<code>analogRead</code>, 0–4095) on <b>GPIO 34</b> – an ADC1 pin, because ADC2 cannot be used while Wi-Fi is on. Converted to 0–100 %; &lt; 30 % = night.</td></tr>
<tr><td><b>Camera</b> (ESP32-CAM OV2640, phone or webcam)</td><td>image</td><td>Sends an MJPEG stream (a sequence of JPEG images over HTTP). The PC reads it with OpenCV (<code>cv2.VideoCapture(url)</code>). Not on the ESP32: an image needs far more computing than the ESP32 has.</td></tr>
<tr><td><b>Phone light + sound</b> (phone mode)</td><td>lux, dB</td><td>The IP Webcam app exposes <code>/sensors.json</code>. The PC reads it once per second, converts lux to % on a log scale (1 lx→10 %, 1000 lx→100 %) and forwards it to the ESP32 node.</td></tr>
<tr><td><b>Push buttons</b> (phone mode)</td><td>a press</td><td>Between the GPIO and GND, with the ESP32's <b>internal pull-up</b> (<code>INPUT_PULLUP</code>): released = HIGH, pressed = LOW. The code detects the falling edge with a 40 ms debounce (contacts bounce for a few ms).</td></tr>
<tr><td><b>Touch wire</b> (phone mode)</td><td>capacitance</td><td>GPIO 4 is a capacitive touch channel (T0). <code>touchRead()</code> returns a value that <b>drops</b> when a finger adds capacitance. At start-up the code measures a baseline; 3 readings below 60 % of it = "tamper".</td></tr>
</table>
<h3>1.2 The actuators</h3>
<table>
<tr><th style="width:17%">Actuator</th><th>How the code drives it</th></tr>
<tr><td><b>Servo MG90S</b></td><td>Position set by a PWM signal at 50 Hz: a pulse of 0.5 ms ≈ 0°, 2.4 ms ≈ 180° (<code>turret.attach(13, 500, 2400)</code>, library ESP32Servo). Needs its own 5 V 2 A supply on the real board – motor current peaks would reset the ESP32 – with a <b>common ground</b>.</td></tr>
<tr><td><b>LEDs</b> + 220 Ω</td><td><code>digitalWrite(pin, HIGH)</code>. The resistor limits the current: (3.3 V − ≈2 V LED) / 220 Ω ≈ 6 mA, safe for the GPIO (max ≈ 40 mA, recommended ≤ 20 mA).</td></tr>
<tr><td><b>Buzzer</b></td><td>Active buzzer (real board): HIGH = sound. Passive buzzer (Wokwi): needs a square wave → a separate PWM channel at 2.2 kHz (<code>ESP32PWM</code>), chosen with <code>BUZZER_PASSIVE</code>.</td></tr>
<tr><td><b>Flash / torch</b></td><td>Rule 6 (night): the PC turns on the ESP32-CAM LED (<code>/control?var=led_intensity</code>) or the phone torch (<code>/enabletorch</code>) while it takes the snapshot.</td></tr>
</table>
<h3>1.3 Wiring – turret version (the Wokwi circuit <code>diagram.json</code>)</h3>
""")
A(fig(F.fig_turret_wiring(), "Figure 3 – Turret wiring (Wokwi style). Highlighted ESP32 pins are used. All grounds are common (GND bus and rail). Wire colours: red = power, black = ground, other colours = signals."))
A("""
<table>
<tr><th>Part</th><th>Part pin</th><th>ESP32</th><th>Why this pin</th></tr>
<tr><td>HC-SR04P</td><td>TRIG / ECHO / VCC / GND</td><td>GPIO 5 / GPIO 18 / 5V (3V3 for the P) / GND</td><td>Any digital pins; 18 is a plain input-capable GPIO</td></tr>
<tr><td>Servo</td><td>PWM / V+ / GND</td><td>GPIO 13 / 5 V rail / GND</td><td>PWM-capable pin (all ESP32 output pins can do PWM via LEDC)</td></tr>
<tr><td>Buzzer</td><td>+ / −</td><td>GPIO 25 / GND</td><td></td></tr>
<tr><td>Red LED "ALARM"</td><td>anode via 220 Ω</td><td>GPIO 26</td><td>solid = locked, blinking = alarm</td></tr>
<tr><td>Green LED "ARMED"</td><td>anode via 220 Ω</td><td>GPIO 27</td><td>on = armed and watching</td></tr>
<tr><td>LDR module</td><td>AO / VCC / GND</td><td>GPIO 34 / 3V3 / GND</td><td>ADC1 input-only pin – works with Wi-Fi on</td></tr>
</table>
<h3>1.4 Wiring – phone version (<code>firmware/solarsense_node</code>)</h3>
""")
A(fig(F.fig_node_wiring(), "Figure 4 – Phone-mode node: 3 LEDs, 2 buttons, a touch wire. The phone is not wired: it talks to the PC over Wi-Fi (camera stream + sensors)."))
A("""
<table>
<tr><th>Part</th><th>ESP32</th><th>Behaviour</th></tr>
<tr><td>Green LED "ARMED" + 220 Ω</td><td>GPIO 27</td><td>on = armed (off during an alarm)</td></tr>
<tr><td>Yellow LED "TARGET" + 220 Ω</td><td>GPIO 25</td><td>blinks slowly = the camera sees something; solid = locked</td></tr>
<tr><td>Red LED "ALARM" + 220 Ω</td><td>GPIO 26 (+ on-board LED GPIO 2)</td><td>blinks fast = alarm decided by Node-RED or tamper</td></tr>
<tr><td>Button ARM / DISARM</td><td>GPIO 32 ↔ GND</td><td>toggles armed, publishes event armed/disarmed</td></tr>
<tr><td>Button ALARM OFF (and the BOOT button)</td><td>GPIO 33 ↔ GND (GPIO 0)</td><td>stops the alarm, publishes event alarm_off</td></tr>
<tr><td>Bare wire</td><td>GPIO 4 (touch T0)</td><td>touched = event tamper (+ alarm if armed)</td></tr>
</table>
<div class="warn"><b>Common questions on wiring.</b> Why a resistor on each LED? To limit the current. Why no resistor on the buttons? The ESP32 has internal pull-ups (≈45 kΩ). Why a separate supply for the servo? Its current peaks (up to ~700 mA) make the 3.3 V regulator drop and the ESP32 reset. Why common ground? Signals are voltages measured against ground – without a shared reference the servo would not understand the PWM.</div>
""")

# =========================================================================== part 2
A('<h2 class="l2 pb">Part 2 – Layer 2: Network (ESP32, MQTT, Mosquitto, TLS)</h2>')
A("""
<h3>2.1 The ESP32 as gateway</h3>
<p>The ESP32 connects to Wi-Fi (<code>WiFi.begin(SSID, PASS)</code>), then opens a TCP connection to the broker with the <b>PubSubClient</b> library
(over <code>WiFiClientSecure</code> when TLS is on). Messages are built with <b>ArduinoJson</b>. The settings (Wi-Fi, broker, user, CA certificate) come from
<code>secrets.h</code> (git-ignored); without it the defaults target Wokwi (Wi-Fi <code>Wokwi-GUEST</code>, public broker).</p>
""")
A(code(func_c(turret, "void connectMqtt()")))
A("""
<p>Important details: a unique <b>client ID</b> (built from the chip's MAC address – two clients with the same ID kick each other off),
<b>keep-alive 15 s</b> (if the broker hears nothing for 1.5 × 15 s, it closes the connection), <b>buffer 512 bytes</b> (PubSubClient's default 256 is too small for our JSON),
retry every 2 s without blocking the loop, and re-subscription after every reconnection (subscriptions are lost with a clean session).</p>

<h3>2.2 MQTT – the protocol, explained with our system</h3>
<table>
<tr><th style="width:18%">Concept</th><th>Explanation</th><th style="width:30%">In SolarSense</th></tr>
<tr><td>Publish / subscribe</td><td>Senders never address receivers: they publish on a topic; the broker delivers to every client subscribed to a matching topic. Senders and receivers don't know each other (decoupling in space and time).</td><td>The ESP32 does not know Node-RED, the dashboard or the AI exist.</td></tr>
<tr><td>Broker</td><td>Central server that receives, filters and forwards messages, authenticates clients, applies ACLs.</td><td>Mosquitto 2 in Docker.</td></tr>
<tr><td>Topic + wildcards</td><td>UTF-8 levels separated by <code>/</code>. <code>#</code> = all remaining levels, <code>+</code> = exactly one level.</td><td>Root <code>solarsense</code> (Wokwi: <code>solarsense-g5</code>). Node-RED, AI and dashboard subscribe to <code>solarsense/#</code>.</td></tr>
<tr><td>QoS 0</td><td>"At most once": sent once, no acknowledgment. Fast; a message can be lost if the connection drops.</td><td>radar (5/s – losing one is harmless), events, dx stream. PubSubClient can only publish QoS 0.</td></tr>
<tr><td>QoS 1</td><td>"At least once": the receiver answers PUBACK, the sender repeats until it gets it (duplicates possible).</td><td>alert (Node-RED), AI result, dashboard commands.</td></tr>
<tr><td>QoS 2</td><td>"Exactly once": 4-step handshake. Slowest.</td><td>Not needed (an alarm received twice is harmless: one alarm per lock).</td></tr>
<tr><td>Effective QoS</td><td>Delivery to a subscriber uses min(publish QoS, subscription QoS).</td><td>alert is published QoS 1, the ESP32 subscribes QoS 0 → delivered QoS 0.</td></tr>
<tr><td>Retain</td><td>The broker keeps the last message of a topic and gives it to new subscribers.</td><td>Not used (a stale alarm must not be replayed).</td></tr>
<tr><td>Keep-alive / PINGREQ</td><td>Client sends a ping when idle, so both sides detect a dead connection.</td><td>ESP32 15 s, Node-RED 30 s, Python 20 s.</td></tr>
<tr><td>Last Will (LWT)</td><td>Message the broker publishes if a client disappears.</td><td>Not used yet (a possible improvement: "turret offline").</td></tr>
<tr><td>Clean session</td><td>No state is kept between connections.</td><td>Yes everywhere → the code re-subscribes on every connect.</td></tr>
</table>
""")
A(fig(F.fig_mqtt_map(), "Figure 5 – Who publishes and who subscribes to what. Each client uses its own MQTT account (esp32, vision, nodered, app)."))
A("""
<h3>2.3 The topics and their JSON</h3>
<table>
<tr><th style="width:12%">Topic</th><th style="width:17%">Publisher → subscribers</th><th style="width:9%">Rate / QoS</th><th>Payload (real example) and meaning</th></tr>
<tr><td><code>radar</code></td><td>ESP32 → Node-RED, AI, dashboard</td><td>≈ 28/s turret, 5/s node · QoS 0</td><td><code>{"angle":72,"dist":148,"mode":"track","obj":true,"armed":true,"light":63,"alarm":false}</code> – one sample of the sweep. <code>obj</code> = deviation from the reference map. Phone node adds <code>"src":"phone"</code> and <code>"sound"</code>.</td></tr>
<tr><td><code>event</code></td><td>ESP32 → Node-RED, AI, dashboard</td><td>on change · QoS 0</td><td><code>{"type":"lock","angle":72,"dist":148,"armed":true,"night":false}</code>. Types: online, ready, detect, lock, lost, armed, disarmed (+ tamper, alarm_off in phone mode).</td></tr>
<tr><td><code>vision</code></td><td>AI → Node-RED, ESP32, dashboard</td><td>5/s (dx) + 1 per lock · QoS 0/1</td><td>Tracking stream <code>{"yolo":"person","conf":0.92,"dx":-0.12,"h":0.7}</code> (dx = horizontal offset of the box, −0.5 left … +0.5 right). Result <code>{"yolo":"person","desc":"an unknown person","known":false,"stage":"light","latency_ms":207,"snapshot":"snap_…jpg"}</code>. Phone sensors <code>{"phone":{"light_pct":45,"sound_db":52}}</code>.</td></tr>
<tr><td><code>alert</code></td><td>Node-RED → ESP32, AI (Telegram), dashboard</td><td>1 per decision · QoS 1</td><td><code>{"level":"alarm","label":"person","desc":"an unknown person","angle":72}</code> or <code>{"level":"info","reason":"not in watch list",…}</code>.</td></tr>
<tr><td><code>cmd</code></td><td>Dashboard → ESP32, Node-RED</td><td>on click · QoS 1</td><td><code>{"armed":false}</code> · <code>{"alarm":"off"}</code> · <code>{"recalibrate":true}</code>.</td></tr>
</table>
<p class="sub">Why JSON? Self-describing, readable in every language (ArduinoJson, Python <code>json</code>, JavaScript <code>JSON.parse</code>, Node-RED's "parsed JSON" option), and a new field never breaks an old receiver. The cost (a few dozen bytes) is negligible on Wi-Fi.</p>

<h3>2.4 Mosquitto configuration (line by line)</h3>
""")
A(code(mconf))
A("""
<ul>
<li><b>allow_anonymous false + password_file</b>: every client must log in. Passwords are stored hashed (PBKDF2-SHA512) by <code>mosquitto_passwd</code> (done by <code>server/setup.sh</code> from <code>server/.env</code>).</li>
<li><b>4 listeners</b>: 1883 plain (published only on 127.0.0.1 – for the containers and local tests), <b>8883 TLS</b> (ESP32 and Python), <b>9001 WebSockets</b> (browsers cannot open raw TCP sockets, they need MQTT inside WebSockets), 9443 secure WebSockets.</li>
<li><b>per_listener_settings false</b>: the same users and ACL apply to all listeners.</li>
</ul>
<h4>The ACL file – who may do what (cahier §8: "only the application may publish commands")</h4>
""")
A(code(acl))
A("""
<p>If the ESP32 tried to publish on <code>solarsense/cmd</code>, Mosquitto would silently drop the message. Each program has the minimum rights it needs (principle of least privilege).</p>
<h3>2.5 TLS – how the connection is encrypted</h3>
""")
A(fig(F.fig_tls(), "Figure 6 – TLS on port 8883 with our own certificate authority (CA)."))
A("""
<p>We are our own certificate authority: <code>server/make_certs.sh</code> creates <code>ca.key</code>/<code>ca.crt</code> once, then signs a <code>server.crt</code> whose
<i>Subject Alternative Name</i> contains the PC's IP address. The ESP32 holds <code>ca.crt</code> (<code>net.setCACert(MQTT_CA_CERT)</code>): it accepts the broker only if its certificate was signed by our CA
→ protection against eavesdropping (encryption) and against a fake broker (authentication of the server). The password is sent only after the channel is encrypted.
When the PC changes network, its IP changes → re-issue <code>server.crt</code>; the CA stays, so the ESP32 firmware stays valid.</p>
<h3>2.6 Video does not go through MQTT</h3>
<p>The camera stream is HTTP MJPEG (<code>multipart/x-mixed-replace</code>: an endless HTTP response made of JPEG images). MQTT is designed for small messages; 10–30 images/s of 30–100 kB would flood the broker and every subscriber. Only the <i>results</i> of the image analysis (a few bytes) go on MQTT.</p>
<h3>2.7 Wokwi and the bridge</h3>
<p>A simulated ESP32 on wokwi.com can only reach the internet, not our PC. It therefore uses the public broker <code>broker.hivemq.com</code> (root <code>solarsense-g5</code>).
<code>sim/wokwi_bridge.py</code> connects to both brokers and copies <code>radar</code>, <code>event</code> from public → local and <code>alert</code>, <code>cmd</code>, <code>vision</code> from local → public.
Each topic goes in one direction only, so no message can loop.</p>
""")
A(code(between(bridge, "    def up(_c, _u, m):", "    public.on_connect")))

# =========================================================================== part 3
A('<h2 class="l3 pb">Part 3 – Layer 3: Processing (Node-RED and InfluxDB)</h2>')
A("""
<h3>3.1 Node-RED in 5 notions</h3>
<table>
<tr><th style="width:16%">Notion</th><th>Meaning</th></tr>
<tr><td>Flow</td><td>A tab containing nodes connected by wires. Stored as JSON in <code>nodered/flows.json</code> (in our Git repository, loaded by the Docker container at start).</td></tr>
<tr><td>Node</td><td>A box that receives a message, does one thing, and sends message(s) on its output(s). Types used: mqtt in/out, switch, delay, function, http request, debug.</td></tr>
<tr><td>msg</td><td>The JavaScript object travelling on wires. <code>msg.topic</code> = MQTT topic, <code>msg.payload</code> = content (already parsed from JSON by the mqtt in node). Nodes add properties (<code>msg.measurement</code>, <code>msg.fields</code>…).</td></tr>
<tr><td>Context</td><td>Memory kept between messages. <code>flow.get/set</code> = shared by all nodes of the tab. We store <code>armed</code>, <code>lockId</code>, <code>lockAngle</code>, <code>alarmedLocks</code>.</td></tr>
<tr><td>Environment</td><td><code>${MQTT_HOST}</code>, <code>env.get('INFLUX_TOKEN')</code>… come from <code>docker-compose.yml</code>: no password is written inside the flow.</td></tr>
</table>
<h3>3.2 Our flow</h3>
""")
A(fig(F.fig_nodered(), "Figure 7 – The SolarSense flow as it appears in the Node-RED editor (http://localhost:1880). Under some nodes: their live status."))
A("""
<table>
<tr><th style="width:21%">Node</th><th>What it does</th></tr>
<tr><td><b>mqtt in</b> "all SolarSense topics"</td><td>Subscribes to <code>${MQTT_SUB}</code> = <code>solarsense/#</code> on broker <code>mosquitto:1883</code> (the container name, inside the Docker network) as user <code>nodered</code>; output "parsed JSON".</td></tr>
<tr><td><b>switch</b> "by topic"</td><td>5 outputs, one regular expression each on <code>msg.topic</code>: <code>/radar$</code>, <code>/event$</code>, <code>/vision$</code>, <code>/cmd$</code>, <code>/alert$</code>.</td></tr>
<tr><td><b>delay</b> "max 5/s"</td><td>Rate limit, <i>drop</i> mode: keeps at most 5 radar messages per second (the turret sends ≈ 28/s) – enough for the history, 6× less data.</td></tr>
<tr><td><b>function</b> ×6</td><td>JavaScript – detailed below.</td></tr>
<tr><td><b>mqtt out</b> "publish alert"</td><td>Publishes the alert built by rule 5 (QoS 1).</td></tr>
<tr><td><b>http request</b> "InfluxDB write"</td><td>Sends the line-protocol text to InfluxDB's REST API (URL, method and headers are set by the previous function).</td></tr>
<tr><td><b>switch</b> "error?" + debug</td><td>InfluxDB answers <b>204</b> (No Content) on success; anything else is shown in the debug panel.</td></tr>
</table>
<h3>3.3 RULE 5 – the alarm decision (the heart of the processing layer)</h3>
""")
A(code(fn["RULE 5 – alarm decision"]))
A("""
<ol>
<li><b>Filter</b>: the 5 Hz tracking stream has no <code>desc</code> → ignored. Only identification results go further.</li>
<li><b>Watch list</b>: a regular expression over the YOLO class and the description (English and French words, word boundaries <code>\\b</code> so "cat" does not match "category").</li>
<li><b>Conditions for an alarm</b>: in the list <b>AND</b> armed <b>AND</b> not a recognised group member (<code>known</code>) <b>AND</b> not already alarmed for this lock.</li>
<li><b>One alarm per lock</b>: <code>lock_id</code> (set when the lock arrives) is remembered in <code>alarmedLocks</code> (last 20). The AI may send two results for one lock (fast + slow stage) → only one alarm.</li>
<li><b>Two outputs</b>: <code>return [alert, hist]</code> – output 1 to MQTT (alarm or info with a reason), output 2 to the database.</li>
</ol>
<h3>3.4 The other functions</h3>
<div class="grid2"><div>
""")
A(code(fn["events (lock/lost/armed)"]))
A(code(fn["commands (arm/disarm/alarm off)"]))
A("</div><div>")
A(code(fn["radar → history"]))
A(code(fn["alerts → history"]))
A("""<p class="sub">Every function only <b>describes</b> a record (measurement, tags, fields). One common function turns it into InfluxDB format – one place to change if the database changes.</p></div></div>""")
A(code(fn["→ InfluxDB line protocol"]))
A("""
<h3>3.5 InfluxDB – the data model</h3>
<table>
<tr><th style="width:16%">Notion</th><th>Meaning</th><th style="width:32%">Ours</th></tr>
<tr><td>Organisation</td><td>Workspace</td><td><code>solarsense</code></td></tr>
<tr><td>Bucket</td><td>Database with a retention period</td><td><code>radar</code> (infinite retention)</td></tr>
<tr><td>Measurement</td><td>≈ table</td><td>radar, event, vision, alert, cmd</td></tr>
<tr><td>Tag</td><td>Indexed string – used to filter/group quickly</td><td>mode, type, yolo, level</td></tr>
<tr><td>Field</td><td>The values (number, boolean, string) – not indexed</td><td>angle, dist, desc, conf…</td></tr>
<tr><td>Timestamp</td><td>Every point has one (here in ms, set by Node-RED)</td><td><code>Date.now()</code></td></tr>
<tr><td>Token</td><td>API key used in <code>Authorization: Token …</code></td><td><code>INFLUX_TOKEN</code> in server/.env</td></tr>
</table>
<p><b>Line protocol</b> – what Node-RED actually sends (one line = one point):</p>
""")
A(code("""radar,mode=track angle=72,dist=148,obj=true,light=63,armed=true,alarm=false 1764412345678
event,type=lock angle=72,dist=148,armed=true,night=false 1764412345901
vision,yolo=person conf=0.92,desc="an unknown person",stage="light",latency_ms=207,angle=72 1764412346110
alert,level=alarm label="person",desc="an unknown person",angle=72 1764412346125
cmd armed=false 1764412360000"""))
A("""<p>Format: <code>measurement,tag=value field=value,field=value timestamp</code>. Strings are in quotes, spaces/commas in tags are escaped with <code>\\</code> (the <code>esc()</code> function).
Reading uses the <b>Flux</b> language; e.g. the dashboard's history:</p>""")
A(code(between(vision, "    flux = f'''", "'''", True)))
A("""<p class="sub"><code>pivot</code> turns one row per field into one row per point (all fields as columns), like a SQL table.</p>
<h3>3.6 The Docker stack</h3>""")
A(code(between(compose, "  nodered:", "    depends_on")))
A("""<p>Three containers on one Docker network: they reach each other by name (<code>mosquitto:1883</code>, <code>influxdb:8086</code>). Ports published on <code>127.0.0.1</code> are reachable only from the PC itself (Node-RED editor, database);
8883/9001 are open to the LAN for the ESP32 and the phones. <code>../nodered:/data</code> mounts the repository folder, so <code>flows.json</code> is the versioned file.
Secrets come from <code>server/.env</code> (never committed).</p>
<h3>3.7 Where each decision rule of §6 is implemented</h3>
<table>
<tr><th style="width:24%">Rule (cahier §6)</th><th>Turret firmware</th><th>Phone-mode node</th><th>PC</th></tr>
<tr><td>1. Detection, confirmed on 2 measurements</td><td><code>stepPatrol()</code>: |d − ref| &gt; 20 cm and d &lt; 250, measured twice</td><td><code>decide()</code>: ≥ 3 YOLO detections &lt; 0.6 s apart</td><td>–</td></tr>
<tr><td>2. Lock only if armed</td><td><code>if (armed) startTrack()</code></td><td><code>&amp;&amp; armed</code></td><td>–</td></tr>
<tr><td>3. Tracking ±10° + camera dx</td><td><code>stepTrack()</code></td><td>angle = 90° − dx·60°</td><td>YOLO publishes dx 5×/s</td></tr>
<tr><td>4. Loss: nothing ±25° for 1.5 s or d &gt; 250</td><td><code>stepTrack()</code> → <code>loseTarget()</code></td><td>no detection for 1.5 s</td><td>–</td></tr>
<tr><td>5. Alarm if in watch list</td><td colspan="2">reacts to <code>alert</code>: buzzer/LED</td><td><b>Node-RED RULE 5</b></td></tr>
<tr><td>6. Night → flash</td><td>LDR → <code>"night":true</code> in the lock event</td><td>phone light % → night</td><td><code>set_flash()</code> during the snapshot</td></tr>
</table>
""")

# =========================================================================== part 4 AI
A('<h2 class="l3 pb">Part 4 – Layer 3: the AI (vision service)</h2>')
A("""
<p><code>vision/vision_service.py</code> is one Python program with several threads sharing one state object (<code>ST</code>, protected by a lock):</p>
""")
A(fig(F.fig_vision(), "Figure 8 – Threads of the vision service."))
A("""
<h3>4.1 Two stages</h3>
<table>
<tr><th style="width:18%">Stage</th><th>Model</th><th>Speed (this laptop, CPU)</th><th>Role</th></tr>
<tr><td>Continuous</td><td><b>YOLOv8n</b> (Ultralytics, pre-trained on COCO, 80 classes), image resized to 416 px</td><td>≈ 0.07–0.15 s / image → 10 analyses/s</td><td>Box + class + confidence on every frame; dx for tracking; in phone mode the detections that start a lock.</td></tr>
<tr><td>On lock (default <code>--stage2 light</code>)</td><td>Person → <b>YuNet</b> face detector + <b>SFace</b> face recognizer (OpenCV) against <code>vision/faces/&lt;Name&gt;/</code>. Animal / screen → <b>EfficientNet-B0</b> (ImageNet, 1000 classes) on the YOLO box only.</td><td>≈ 0.05–0.15 s → whole lock → result ≈ 0.2–0.3 s</td><td>"Reda (known face)" (no alarm), "an unknown person", "a Labrador retriever (dog)", "a cell phone showing a tabby cat".</td></tr>
<tr><td>Optional <code>--stage2 llm</code></td><td>Local vision LLM via Ollama (moondream, gemma3…)</td><td>≈ 30 s (moondream) to &gt; 90 s</td><td>Free sentence. Too slow on CPU → used for the comparison of §7 only.</td></tr>
</table>
<p><b>Face recognition</b>: SFace turns a face into a 128-number vector (embedding). Two photos of the same person give close vectors: cosine similarity ≥ 0.363 (OpenCV's recommended threshold) = same person.
Enrolment = <code>vision/enroll_face.py Reda</code> saves 5 photos; their vectors are computed at start-up.</p>
<p><b>Why crop to the YOLO box?</b> A whole-image classifier is confused by the background (the person photo came out as "suit", the horse as "camel"). On the box only, it describes the object itself.</p>
<h3>4.2 What happens on a lock (function <code>identify()</code>)</h3>
<ol><li>If <code>night</code>: torch/flash on, wait 0.4 s.</li><li>Copy the newest frame, save it as <code>vision/snapshots/snap_….jpg</code> (sent with Telegram, shown in the dashboard).</li>
<li>Stage 2 on the best YOLO box → <code>desc</code>, <code>known</code>.</li><li>Publish one <code>vision</code> message with <code>lock_id</code>, <code>latency_ms</code>, <code>snapshot</code> (QoS 1).</li></ol>
<p>Only one slow LLM request at a time: a new lock during a running LLM request keeps its YOLO label (avoids a queue of time-outs).</p>
<h3>4.3 Tracking stream and video</h3>
<p>While tracking (or always in phone mode) the best box is published 5×/s as <code>{"yolo","conf","dx","h"}</code>. dx = (box centre − image centre) / width.
The turret converts it into degrees: <code>targetAngle −= dx × 60° × 0.8</code> (60° ≈ camera field of view, 0.8 = damping against overshoot).
The video panel is drawn separately (<code>render_jpeg</code>) from the newest frame + the latest boxes, so it stays fluid (~12 fps) even when the AI is slower.</p>
""")

# =========================================================================== part 5
A('<h2 class="l4 pb">Part 5 – Layer 4: Application</h2>')
A(fig(F.fig_dashboard(), "Figure 9 – How the dashboard gets its data: HTTP for the page, video and history; MQTT over WebSocket for everything live."))
A("""
<h3>5.1 The dashboard (<code>dashboard/</code> served by Flask on :5000)</h3>
<ol>
<li>The browser loads <code>index.html</code>, <code>style.css</code>, <code>app.js</code> and <b>mqtt.min.js</b> (MQTT client written in JavaScript) after a login (HTTP Basic, <code>DASH_USER</code>/<code>DASH_PASS</code>).</li>
<li><code>GET /api/config</code> returns the broker WebSocket URL, the topic root and the <code>app</code> account. Then <code>mqtt.connect('ws://&lt;pc&gt;:9001')</code> and <code>subscribe('solarsense/#')</code>.</li>
<li>Each message is dispatched by the last level of its topic to a handler (radar, event, vision, alert).</li>
<li><code>GET /api/history</code> → last 100 events/AI results/commands/alerts from InfluxDB (Flux query of §3.5).</li>
<li><code>&lt;img src="/video"&gt;</code> displays the MJPEG stream with the YOLO boxes.</li>
<li>Buttons publish on <code>solarsense/cmd</code> with QoS 1: <code>{"armed":true|false}</code>, <code>{"alarm":"off"}</code>, <code>{"recalibrate":true}</code>.</li>
</ol>
""")
A(code(between(appjs, "  function connect() {", "  // -------------------------------------------------------------- handlers")))
A("""
<p><b>The radar drawing</b> (HTML canvas, redrawn ~60×/s with <code>requestAnimationFrame</code>): each radar sample becomes a dot at polar coordinates
(x = cx + r·cos(180° − angle), y = cy − r·sin(180° − angle), r proportional to the distance, 250 cm = full radius), green normally, red when <code>obj</code>; dots fade over 4 s like a real radar screen.
The sweep line follows the current angle; in track mode the target is drawn with a crosshair.</p>
<h3>5.2 Telegram</h3>
<p>When an <code>alert</code> with level <code>alarm</code> arrives, the vision service calls <code>https://api.telegram.org/bot&lt;TOKEN&gt;/sendPhoto</code> with the snapshot and a caption
("🚨 SolarSense: person at 72° …"), only to the chat IDs listed in <code>TELEGRAM_CHAT_IDS</code> (the group members – cahier §8). The token comes from BotFather and stays in <code>.env</code>.</p>
<h3>5.3 Security summary (cahier §8)</h3>
<table>
<tr><th style="width:26%">Threat</th><th>Protection</th></tr>
<tr><td>Someone reads the MQTT traffic</td><td>TLS on 8883 (ESP32, Python). WebSocket 9001 is LAN-only; 9443 (wss) is available with <code>--https</code>.</td></tr>
<tr><td>Unknown client connects</td><td><code>allow_anonymous false</code>, one password per program (hashed in Mosquitto).</td></tr>
<tr><td>A device sends fake commands</td><td>ACL: only user <code>app</code> may write <code>solarsense/cmd</code>.</td></tr>
<tr><td>Someone opens the dashboard</td><td>Login + password; Node-RED editor has its own login and listens on 127.0.0.1 only.</td></tr>
<tr><td>Secrets on GitHub</td><td><code>server/.env</code>, <code>secrets.h</code>, private keys and face photos are git-ignored and excluded from the zip.</td></tr>
<tr><td>Telegram spam</td><td>Messages only to the whitelisted chat IDs.</td></tr>
</table>
<p class="sub">Known limits: the public broker used by the Wokwi demo has no password (simulation only); the dashboard uses plain HTTP on the LAN unless started with <code>--https</code>.</p>
""")

# =========================================================================== part 6 code
A('<h2 class="pb">Part 6 – The code, file by file</h2>')
A("""
<table>
<tr><th style="width:36%">File</th><th>Role</th></tr>
<tr><td><code>firmware/solarsense_turret/solarsense_turret.ino</code></td><td>Turret firmware (real board and Wokwi): state machine, HC-SR04, servo, LDR, buzzer, LEDs, MQTT.</td></tr>
<tr><td><code>firmware/solarsense_turret/diagram.json</code>, <code>wokwi.toml</code></td><td>Wokwi circuit; VS Code simulator settings.</td></tr>
<tr><td><code>firmware/solarsense_node/solarsense_node.ino</code></td><td>Phone-mode node: confirms camera detections, lock/lost, LEDs, buttons, touch.</td></tr>
<tr><td><code>firmware/*/secrets.h</code> (git-ignored)</td><td>Wi-Fi, broker address, user/password, CA certificate for the real board.</td></tr>
<tr><td><code>server/docker-compose.yml</code>, <code>setup.sh</code>, <code>make_certs.sh</code></td><td>The 3 containers; first-time setup (passwords, hashes); TLS certificates.</td></tr>
<tr><td><code>server/mosquitto/config/mosquitto.conf</code>, <code>acl</code></td><td>Broker listeners and security; per-topic rights.</td></tr>
<tr><td><code>nodered/flows.json</code>, <code>settings.js</code></td><td>The Node-RED flow (rules + history); editor login.</td></tr>
<tr><td><code>vision/vision_service.py</code></td><td>Camera, YOLO, identification, phone sensors, Telegram, Flask web server.</td></tr>
<tr><td><code>vision/light_id.py</code>, <code>enroll_face.py</code></td><td>Fast stage 2 (faces + EfficientNet); face enrolment.</td></tr>
<tr><td><code>vision/common.py</code></td><td>Shared MQTT settings: profiles <i>public</i> (Wokwi) / <i>local</i> (Mosquitto), accounts, TLS.</td></tr>
<tr><td><code>vision/benchmark_llm.py</code></td><td>Measures accuracy and time of the vision LLMs (§7 evaluation).</td></tr>
<tr><td><code>dashboard/index.html</code>, <code>app.js</code>, <code>style.css</code></td><td>The web application.</td></tr>
<tr><td><code>sim/wokwi_bridge.py</code></td><td>Public broker ↔ our Mosquitto (Wokwi + database).</td></tr>
<tr><td><code>sim/turret_sim.py</code></td><td>Python twin of the turret firmware (same states, same JSON) – testing without hardware.</td></tr>
<tr><td><code>sim/mini_broker.py</code>, <code>nodered_lite.py/.js</code></td><td>Tiny MQTT broker and a runner of the real Node-RED function code, for the offline simulation.</td></tr>
<tr><td><code>run_sim.sh</code>, <code>run_wokwi.sh</code></td><td>One-command launchers (offline simulation; Wokwi/phone + database).</td></tr>
</table>
<h3>6.1 Turret firmware – the state machine</h3>
""")
A(fig(F.fig_turret_states(), "Figure 10 – States of the turret firmware. loop() calls one step every 35 ms (servo settle + one ping)."))
A("""<p><code>loop()</code> never blocks: it keeps Wi-Fi/MQTT alive, then every <code>STEP_PERIOD_MS</code> = 35 ms it measures once and moves one step according to the mode.
A sweep 15°→165° in 3° steps = 51 positions ≈ 1.8 s. <b>Calibration</b> keeps, for each angle, the smallest distance over 2 sweeps (walls, furniture = background).
Then any reading that differs by more than 20 cm from the map, below 250 cm, and confirmed by a second ping, is a new object.</p>""")
A(code(func_c(turret, "float measureCm()")))
A(code(func_c(turret, "void stepPatrol()")))
A(code(func_c(turret, "void stepTrack()")))
A("""<p><b>Tracking</b>: a local scan from target−10° to target+10° in 5° steps; at the end, the target moves to the closest deviating echo (smoothed 60/40),
then the camera correction is applied. If nothing is found, the window widens to ±25°; 1.5 s without a hit = lost.</p>
<h4>Receiving MQTT messages</h4>""")
A(code(func_c(turret, "void onMessage(")))
A("""<p><code>onMessage</code> is called by <code>mqtt.loop()</code> for every message of the subscribed topics. It parses the JSON and changes the state:
cmd (arm/disarm/alarm off/recalibrate), alert (start the alarm only if armed), vision (store the latest dx with its time – used only if fresher than 600 ms).</p>
<h3>6.2 Phone-mode node firmware</h3>""")
A(fig(F.fig_node_states(), "Figure 11 – The node replaces the ultrasonic detection by the camera detections received over MQTT."))
A(code(func_c(node, "void decide()")))
A(code(func_c(node, "void readInputs()")))
A("""<p>The node publishes the same topics as the turret: radar 5×/s with <code>"src":"phone"</code> (the needle sweeps the camera's field 60°–120° while watching, and points to the target while tracking),
events detect/lock/lost/armed/disarmed/tamper/alarm_off. Because <code>src</code> is "phone", the PC publishes YOLO detections continuously (only people, animals and phones – <code>TARGETS</code>),
and the node itself decides the lock: <b>the decision stays on the device</b>, as with the turret.</p>
<h3>6.3 Vision service – key code</h3>""")
A(code(between(vision, "    def on_message(c, _u, msg):", "    client.on_connect, client.on_message")))
A('<h2 class="pb">Part 7 – Simulation and the hybrid modes</h2>')
A("""
<p>The cahier asks for a <b>hybrid</b> project: real hardware + Wokwi simulation. Everything below uses the same topics, so the rest of the chain is identical.</p>
<table>
<tr><th style="width:21%">Mode</th><th>Device side</th><th>Broker</th><th>Command</th></tr>
<tr><td><b>Real turret</b></td><td>ESP32 + HC-SR04P + servo + LDR + buzzer + LEDs, ESP32-CAM or phone</td><td>Mosquitto TLS 8883</td><td>flash <code>solarsense_turret</code> with secrets.h; <code>BRIDGE=0 SOURCE=… ./run_wokwi.sh</code></td></tr>
<tr><td><b>Phone mode</b> (current hardware)</td><td>ESP32 node (LEDs, buttons, touch) + Redmi (IP Webcam)</td><td>Mosquitto TLS 8883</td><td>flash <code>solarsense_node</code>; <code>BRIDGE=0 SOURCE=http://192.168.1.10:8080/video ./run_wokwi.sh</code></td></tr>
<tr><td><b>Wokwi web + database</b></td><td>simulated turret on wokwi.com</td><td>HiveMQ public → bridge → Mosquitto</td><td><code>./run_wokwi.sh</code> then ▶ in Wokwi</td></tr>
<tr><td><b>Wokwi VS Code</b></td><td>simulated turret, private gateway</td><td>Mosquitto 1883 via host.wokwi.internal</td><td>compile with -D flags, F1 → Wokwi: Start</td></tr>
<tr><td><b>Offline</b></td><td>Python twin <code>turret_sim.py</code></td><td>mini_broker.py</td><td><code>SOURCE=0 ./run_sim.sh</code></td></tr>
</table>
<p>The Python twin and the mini tools exist so the PC side can be developed and demonstrated without any hardware or internet – and they reuse the real code:
<code>nodered_lite.js</code> executes the function code taken from <code>flows.json</code> itself.</p>
""")

# =========================================================================== part 8 Q&A
QA = [
 ("What are the 4 layers and what is in each?", "Perception (sensors HC-SR04P, camera, LDR / phone sensors, buttons, touch; actuators servo, buzzer, LEDs, flash), Network (ESP32 Wi-Fi, MQTT JSON to Mosquitto with TLS/ACL; video over HTTP), Processing (Node-RED rules + InfluxDB history + Python AI), Application (web dashboard, Telegram, LEDs/buzzer)."),
 ("Why MQTT and not HTTP?", "MQTT keeps one open connection and pushes messages instantly in both directions (the device also receives alerts and commands), with tiny headers (2 bytes minimum) – good for a microcontroller and real time. HTTP is request/response: the ESP32 would have to poll for commands. Publish/subscribe also decouples: we added the dashboard, the AI and the database without changing the firmware."),
 ("What is the role of the broker? What happens if it stops?", "It receives every message and forwards it to matching subscribers, authenticates clients and applies ACLs. If it stops, nothing is exchanged: the ESP32 keeps measuring and retries every 2 s, and everything resumes automatically when it comes back (clients re-subscribe on reconnect). It is a single point of failure – acceptable for a prototype."),
 ("Which QoS do you use and why?", "QoS 0 for the high-rate radar/tracking data (a lost sample is replaced 0.2 s later); QoS 1 for alerts, AI results and commands (must arrive; a duplicate is harmless). QoS 2 is not needed. PubSubClient publishes only QoS 0, and delivery QoS = min(publish, subscription)."),
 ("What does # mean in solarsense/#?", "Multi-level wildcard: every topic below solarsense (radar, event, vision, alert, cmd). + would match exactly one level."),
 ("How is the communication secured?", "TLS on port 8883 with our own CA (the ESP32 verifies the broker certificate), one password per program (allow_anonymous false), ACL per topic (only the app may publish cmd), dashboard login, Node-RED editor on localhost with login, secrets out of Git."),
 ("Why does the dashboard use port 9001?", "A browser cannot open a raw TCP socket, only HTTP/WebSocket. Mosquitto's 9001 listener carries MQTT inside WebSockets; mqtt.js speaks it."),
 ("Why is the video not sent over MQTT?", "It is a heavy continuous stream (10–30 JPEG images/s). MQTT is meant for small messages; the broker would forward every image to every subscriber. The camera serves MJPEG over HTTP; only analysis results go on MQTT."),
 ("Explain rule 5.", "In Node-RED: when an identification result arrives (vision with desc), if the YOLO class or description matches the watch list (people, animals, drone…), the system is armed, the face is not a registered member, and no alarm was raised for this lock yet → publish alert level alarm; otherwise alert level info with the reason. Both go to the history."),
 ("How do you avoid false alarms?", "Rule 1: confirmation on 2 consecutive pings (turret) or 3 consecutive camera detections (node); reference map so static objects are ignored; 250 cm limit; AI identification before the alarm (a chair or a curtain moving does not ring); one alarm per lock; disarm mode; known faces ignored."),
 ("How is distance computed?", "d = echo time (µs) × 0.0343 / 2 – speed of sound 343 m/s, divided by 2 for the return trip. pulseIn timeout 25 ms ≈ 4 m → no echo = 400 cm."),
 ("How does the turret know an object is new?", "During calibration it stores the closest distance at each angle (2 sweeps) – the background. A reading that differs by more than 20 cm, under 250 cm, confirmed twice, is a new object."),
 ("How does tracking work?", "Local scan ±10° around the target in 5° steps; re-centre on the closest deviating echo; plus the camera correction: the YOLO box offset dx × 60° × 0.8. Lost after 1.5 s without a hit (window widened to ±25°)."),
 ("What does Node-RED store and how?", "Every radar sample (max 5/s), event, AI result, alert and command, as InfluxDB points (measurement, tags, fields, ms timestamp) sent in line protocol with an HTTP POST to /api/v2/write; InfluxDB answers 204."),
 ("Difference between a tag and a field in InfluxDB?", "Tags are indexed strings for filtering/grouping (mode, type, yolo, level); fields are the measured values, not indexed (angle, dist, desc…)."),
 ("Why rate-limit the radar to 5/s?", "The turret sends ≈ 28 samples/s; 5/s is enough to replay the history and divides storage and writes by ~6. The live dashboard still gets every sample directly from MQTT."),
 ("Where is flow context used?", "armed (updated from events and commands), lockId and lockAngle (set on each lock), alarmedLocks (last 20 lock IDs that already raised an alarm)."),
 ("What AI do you use, and why not only an LLM?", "YOLOv8n on every frame (box, class, dx) and, on a lock, face recognition (YuNet + SFace) for people and EfficientNet-B0 on the box for animals/screens: ≈ 0.2 s on our CPU. A local vision LLM (moondream) takes ≈ 30 s on this laptop – too slow for the < 5 s requirement; we keep it as an option and for the comparison."),
 ("How does face recognition work?", "YuNet finds the face, SFace converts it into a 128-value vector; cosine similarity with the enrolled members' vectors ≥ 0.363 → same person. Known face → known:true → rule 5 gives no alarm."),
 ("What is dx?", "(centre of the YOLO box − centre of the image) / image width: −0.5 = left edge, 0 = centre, +0.5 = right edge. Converted to degrees with the camera's field of view (≈ 60°)."),
 ("Why does the ESP32 not run the AI?", "≈ 520 KB of RAM and a 240 MHz CPU: far too small for YOLO/face recognition at a useful speed. The cahier itself puts the AI on the PC."),
 ("Why GPIO 34 for the LDR?", "It is on ADC1. ADC2 pins cannot be read while Wi-Fi is active on the ESP32. GPIO 34 is also input-only, which is fine for a sensor."),
 ("What is the 220 Ω resistor for? The 10 kΩ?", "220 Ω limits the LED current (~6 mA). 10 kΩ forms a voltage divider with the LDR so the light level becomes a voltage the ADC can read."),
 ("Why a separate power supply for the servo?", "Motor current peaks (hundreds of mA) would make the ESP32's supply drop and reset it. Grounds must be connected so the PWM signal has the same reference."),
 ("What changes between Wokwi and the real board?", "Only the settings in secrets.h (Wi-Fi, broker address/port, TLS, user/password, topic root) and two hardware flags (passive vs active buzzer, LDR direction). The same .ino file runs on both."),
 ("How does the Wokwi simulation reach your database?", "Wokwi only reaches the internet → public broker HiveMQ; sim/wokwi_bridge.py copies radar/event to our Mosquitto and alert/cmd/vision back. From Mosquitto on, it is the real chain."),
 ("Why is the project hybrid?", "The device is real (ESP32 with LEDs/buttons/touch now, turret parts when available) and the same firmware logic is simulated in Wokwi; both publish the same MQTT topics, so the processing and application layers are identical."),
 ("What happens if Wi-Fi drops?", "connectWifi() reconnects; connectMqtt() retries every 2 s; the broker removes the client after 1.5 × keep-alive. Messages published while offline are lost (QoS 0) – the state is re-sent with the next samples."),
 ("What latency do you get?", "Lock → identification ≈ 0.2–0.3 s, → alarm on the device ≈ 0.3 s; cahier requirements: detection → lock < 1 s, identification < 5 s, detection → alert < 2 s. Video ≈ 12 fps on the dashboard (≥ 10 required)."),
 ("How do you arm/disarm?", "Dashboard button → cmd {armed:false} (QoS 1, only user app may publish) → the ESP32 stops tracking and publishes event disarmed; Node-RED updates flow armed and stores the command. In phone mode the physical button does the same from the device."),
 ("Why Docker?", "One command starts the three servers with the right versions and configuration on any PC; their configuration is versioned in the repository; isolated from the system."),
 ("What would you improve?", "MQTT Last Will for an 'offline' status; retained 'armed' state; HTTPS for the dashboard by default; Grafana dashboards on InfluxDB; a GPU for the LLM stage; a real radar or lidar instead of the HC-SR04 (≈ 2.5 m, wide 15–30° beam)."),
]
A('<h2 class="pb">Part 8 – Questions you may be asked</h2>')
for i, (q, a) in enumerate(QA, 1):
    A(f'<div class="qa"><b>{i}. {html.escape(q)}</b><br>{html.escape(a)}</div>')

# =========================================================================== annex
A('<h2>Annex – ports, accounts, commands</h2>')
A("""
<div class="grid2"><div>
<table><tr><th>Port</th><th>Service</th><th>Reachable from</th></tr>
<tr><td>1883</td><td>MQTT plain</td><td>PC only (containers, tests)</td></tr>
<tr><td>8883</td><td>MQTT over TLS</td><td>LAN (ESP32, Python)</td></tr>
<tr><td>9001</td><td>MQTT over WebSocket</td><td>LAN (browsers)</td></tr>
<tr><td>9443</td><td>MQTT over secure WebSocket</td><td>LAN (--https)</td></tr>
<tr><td>1880</td><td>Node-RED editor</td><td>PC only</td></tr>
<tr><td>8086</td><td>InfluxDB UI / API</td><td>PC only</td></tr>
<tr><td>5000</td><td>Dashboard (Flask)</td><td>LAN</td></tr>
<tr><td>8080</td><td>IP Webcam (phone)</td><td>LAN</td></tr>
</table></div><div>
<table><tr><th>MQTT user</th><th>Used by</th><th>Rights</th></tr>
<tr><td>esp32</td><td>turret / node</td><td>write radar, event · read cmd, alert, vision</td></tr>
<tr><td>nodered</td><td>Node-RED, bridge</td><td>read/write solarsense/#</td></tr>
<tr><td>vision</td><td>AI service</td><td>write vision · read all</td></tr>
<tr><td>app</td><td>dashboard</td><td>read all · write cmd</td></tr>
</table>
<p class="sub">All passwords: <code>server/.env</code> (never on GitHub).</p>
</div></div>
""")
A(code("""./run_wokwi.sh                                              # Wokwi (web) + database + laptop webcam
BRIDGE=0 SOURCE=http://192.168.1.10:8080/video ./run_wokwi.sh   # real ESP32 node + phone camera
SOURCE=0 ./run_sim.sh                                       # offline simulation
sg docker -c "docker ps"                                     # are Mosquitto / Node-RED / InfluxDB running?
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/solarsense_node
arduino-cli upload  -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32 firmware/solarsense_node
.venv/bin/python vision/enroll_face.py Reda                 # register a face
.venv/bin/python vision/light_id.py vision/test_images/*.jpg # test the AI on images"""))

page = f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>SolarSense – how every piece works</title><style>{CSS}</style></head><body>{''.join(H)}</body></html>"
OUT.write_text(page)
print("written", OUT, len(page) // 1024, "KB")
