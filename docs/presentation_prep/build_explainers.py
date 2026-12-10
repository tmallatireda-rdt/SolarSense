#!/usr/bin/env python3
"""Builds the two explanatory pages used to prepare the presentation:
  SolarSense_1_Project_Explained.html   – the whole project as a story (what, why, how, results, demo, Q&A)
  SolarSense_2_Technical_Reference.html – everything in the repository (files, pins, topics, rules, commands)
    python3 docs/presentation_prep/build_explainers.py
Figures come from docs/rapport_src/figures.py and docs/wiring_src/build_wiring_full.py (always in sync)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "docs/rapport_src"))
import figures as F  # noqa: E402


def wiring_svg():
    p = ROOT / "docs/wiring_src/build_wiring_full.py"
    full = p.read_text(encoding="utf-8")
    g = {"__file__": str(p)}
    exec(full.split("\nLOGO = ")[0], g)
    css = full.split('CSS = """', 1)[1].split('"""', 1)[0] + full.split('CSS += """', 1)[1].split('"""', 1)[0]
    keep = "".join(l + "\n" for l in css.splitlines()
                   if l.startswith((".h ", ".lab", ".rl", ".pin", ".chip", ".title-b", ".wl", ".cl", ".leg", ".tiny", ".railtag", ".spin")))
    return g["svg"](99).replace(">", f"><style>{keep}</style>", 1)


def T(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


CSS = """
:root{--ink:#1d2733;--mut:#5a6673;--line:#e3e6ea;--acc:#0f8b6d;--acc2:#2f6fd6}
*{box-sizing:border-box}
body{margin:0;font:15px/1.6 "DejaVu Sans",system-ui,sans-serif;color:var(--ink);background:#f6f7f9}
nav{position:fixed;top:0;left:0;bottom:0;width:250px;overflow:auto;background:#101820;color:#cfd8e3;padding:18px 14px;font-size:13px}
nav img{width:56px;display:block;margin-bottom:8px} nav b{color:#fff;font-size:15px}
nav a{display:block;color:#cfd8e3;text-decoration:none;padding:3px 6px;border-radius:4px} nav a:hover{background:#1f2c3a;color:#fff}
main{margin-left:250px;max-width:1050px;padding:28px 36px 80px}
h1{font-size:30px;margin:0 0 4px} .sub{color:var(--mut);margin:0 0 20px}
h2{font-size:22px;margin:38px 0 10px;padding-top:10px;border-top:2px solid #1f2a36}
h3{font-size:17px;margin:22px 0 6px;color:#123c6b}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:8px 0 14px;background:#fff}
th{background:#1f2a36;color:#fff;font-weight:normal;text-align:left;padding:6px 8px}
td{border-bottom:1px solid var(--line);padding:6px 8px;vertical-align:top}
code{background:#eef1f4;padding:1px 5px;border-radius:4px;font-size:12.5px}
pre{background:#1f2a36;color:#e6edf3;padding:12px 14px;border-radius:8px;overflow:auto;font-size:12.5px;line-height:1.45}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}
.fig{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px;margin:12px 0}
.fig svg{width:100%;height:auto;display:block} .cap{color:var(--mut);font-size:12.5px;text-align:center;margin-top:4px}
.key{background:#e9f7f2;border-left:4px solid var(--acc);padding:10px 14px;border-radius:4px;margin:10px 0}
.note{background:#eef5ff;border-left:4px solid var(--acc2);padding:10px 14px;border-radius:4px;margin:10px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.stat b{display:block;font-size:24px;color:var(--acc)} .stat span{color:var(--mut);font-size:13px}
.slide{background:#fff;border:1px solid var(--line);border-left:5px solid var(--acc);border-radius:8px;padding:8px 12px;margin:8px 0}
details{background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:6px 0} summary{cursor:pointer;font-weight:bold}
@media print{nav{display:none}main{margin:0}}
"""


def page(title, sub, sections):
    nav = "".join(f'<a href="#{sid}">{t}</a>' for sid, t, _ in sections)
    body = "".join(f'<h2 id="{sid}">{t}</h2>{html}' for sid, t, html in sections)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{CSS}</style></head><body>
<nav><img src="../../dashboard/solarsense_shield_radar_logo.png" alt=""><b>SolarSense</b><br><span>{title.split('–')[-1].strip()}</span><hr>{nav}</nav>
<main><h1>{title}</h1><p class="sub">{sub}</p>{body}</main></body></html>"""


# =====================================================================================  FILE 1
ARCH, SEQ, WIRE = F.architecture(), F.sequence(), wiring_svg()

P1 = [
("pitch", "1. In one minute", """
<div class="key"><b>SolarSense is a smart intrusion-detection station.</b> Cameras watch an area, an AI on the PC says
<i>what</i> it sees (a stranger, a group member, a cat…), an ESP8266 station confirms the detection and drives LEDs and a siren,
an ultrasonic sensor acts as an invisible tripwire, Node-RED decides whether it is an intrusion, and the owner gets the alarm
<b>with a photo on Telegram</b>. Everything travels over MQTT (secured with TLS) and is stored in InfluxDB.</div>
<div class="grid">
<div class="stat"><b>0.37 s</b><span>median time from detection to alarm decision</span></div>
<div class="stat"><b>≈ 0.2 s</b><span>AI identification (face / species) on a laptop CPU</span></div>
<div class="stat"><b>4 sensors</b><span>camera, ultrasonic, light, sound (+ button)</span></div>
<div class="stat"><b>4 layers</b><span>perception · network · processing · application</span></div>
</div>
<p><b>Chain:</b> phone/PC cameras → YOLOv8n + identification (PC) → ESP8266 station (+ HC-SR04) → MQTT / Mosquitto (TLS) →
Node-RED rules + InfluxDB → web dashboard · Telegram · siren and LEDs.</p>
"""),
("context", "2. Context and team", T(["", ""], [
    ["Course", "PFM (projet de fin de module) – Internet of Things, FSSM Marrakech, 2026/2027, <b>Groupe 5</b>"],
    ["Supervisors", "Pr. Abdelali GRIF · Pr. Amal SATIF · Pr. Abdelmoula ABOUHILAL"],
    ["Adnane ERRAOUFI (project lead)", "coordination, requirements (cahier des charges), Node-RED rules, InfluxDB history, report"],
    ["Charaf Eddine NAAI", "perception layer: station firmware (ESP32 then ESP8266), wiring, Wokwi simulation, MQTT on the station, hardware tests"],
    ["Reda TMALLATI", "AI (YOLO, identification) and Python service, web dashboard, security (TLS, passwords, ACL, Docker), measurements, Telegram"],
]) + "<p>The requirement of the module: a complete IoT chain with at least two sensors of different natures, a network layer, "
"processing/decision rules, an application, security and tests.</p>"),
("problem", "3. The problem and our answer", """
<div class="grid">
<div class="card"><h3>Problem</h3>A normal camera only records: someone must watch the images. A motion detector raises an alarm,
but cannot tell a burglar from the family cat or from a member of the household → many false alarms, alarms nobody sees.</div>
<div class="card"><h3>Our answer</h3><b>Detect</b> fast (YOLO + ultrasonic), <b>confirm</b> on several measurements (no alarm on one frame),
<b>identify</b> (known face? which animal?), <b>decide</b> with clear rules, <b>alert</b> remotely with the photo, <b>keep a history</b>.</div>
</div>"""),
("story", "4. How the project evolved (our challenges)", """
<p>This is a good slide for the presentation: every problem was solved without breaking the rest of the chain, because all versions
keep <b>the same MQTT topics and JSON messages</b>.</p>
""" + T(["Step", "What happened", "What we did"], [
    ["1. Validated plan", "Radar turret: HC-SR04 on a servo sweeping 15°–165°, ESP32-CAM filming the target", "Built and simulated in Wokwi (kept in <code>archive/radar_v1/</code>)"],
    ["2. Servo lost", "The servo and its arm were lost: no more turret", "Became a <b>fixed station</b>: a phone camera replaces the ESP32-CAM, the image does the detection"],
    ["3. ESP32 boards dead", "Both ESP32 DevKits sent 0 bytes; one heated (short circuit)", "Ported the firmware to an <b>ESP8266 NodeMCU</b> (same source file, <code>#ifdef ESP8266</code>)"],
    ["4. Hotspot isolation", "The phone hotspot blocks devices from seeing each other: the board can't reach the PC broker", "Public broker + <b>bridge</b> on the PC; on normal routers: direct TLS"],
    ["5. TLS on ESP8266", "BearSSL refused the certificate (\"rc=-2\")", "Certificate now also carries the IP as a DNS name; NTP time + build-time fallback"],
    ["6. Slow AI", "Vision LLM (moondream) ≈ 30 s per image on the CPU", "Two-stage AI: YOLO alarms in < 1 s, light identification ≈ 0.2 s (LLM kept as option)"],
    ["7. Ultrasonic back", "We got an HC-SR04 again", "Used as a <b>tripwire</b> (no servo): learns the empty scene, alarm if something comes closer"],
    ["8. Quiet buzzer", "Passive buzzer barely audible on one 3.3 V pin", "<b>Push-pull</b> between D8 and D5 (×2 voltage swing); red LED moved to RX"],
    ["9. Remote alert", "Telegram was coded but never configured", "Bot <b>@solarsense_g5_alarm_bot</b>; photo of the AI or fresh photos of all cameras"],
])),
("arch", "5. Architecture – the four layers", f"""
<div class="fig">{ARCH}<div class="cap">Architecture (figure from the report)</div></div>
""" + T(["Layer", "Elements", "Role"], [
    ["Perception", "phone camera(s) (IP Webcam / DroidCam), PC webcam, phone light + sound sensors, HC-SR04, LEDs, buzzer, button, phone torch", "measure the world and act on it"],
    ["Network / gateway", "ESP8266 on Wi-Fi, MQTT broker Mosquitto (TLS 8883, WebSocket 9001/9443), HTTP MJPEG for video", "carry small JSON messages; video goes over HTTP (too heavy for MQTT)"],
    ["Processing", "Python vision service (YOLOv8n + identification), Node-RED (rules), InfluxDB (history)", "detect, identify, decide, store"],
    ["Application", "web dashboard (FR/EN), Telegram bot", "show, command (arm/disarm/stop), alert remotely"],
])),
("flow", "6. What happens during an intrusion", f"""
<h3>Path A – seen by a camera (AI decides)</h3>
<div class="fig">{SEQ}<div class="cap">Sequence of a detection followed by an alarm (figure from the report)</div></div>
<ol>
<li>The PC analyses every camera image with <b>YOLOv8n</b> and publishes what it sees 5 times a second (<code>vision</code> topic: label, confidence, position).</li>
<li>The <b>ESP8266 station</b> counts these detections: ≥ 7 in a row (≈ 1.3 s) and the system must be armed → yellow LED, <code>event detect</code>.</li>
<li>The PC takes a snapshot and <b>identifies</b> it in ≈ 0.2 s: face recognition for a person (known member or unknown), species for an animal, \"a phone showing a cat\" for a screen.</li>
<li><b>Node-RED rule 5</b>: object in the watch list + armed + not a known face → <code>alert</code> level alarm.</li>
<li>The station flashes the red LED and sounds the siren; the dashboard shows a red banner; <b>Telegram</b> gets the photo + description.</li>
<li>Nothing seen for 1.5 s → <code>event clear</code>. Everything is written into InfluxDB.</li>
</ol>
<h3>Path B – the ultrasonic tripwire (no AI needed)</h3>
<ol>
<li>At start-up the HC-SR04 measures the empty scene (e.g. a wall at 209 cm).</li>
<li>Something closer than 80 cm <i>and</i> 20 cm closer than the background for 0.5 s → yellow LED, <b>immediate local alarm</b>, <code>event intrusion</code> with the distance.</li>
<li><b>Node-RED rule 7</b> turns it into an alarm alert → Telegram sends a fresh photo from every live camera (one album).</li>
</ol>
<div class="note">Two independent paths: the station can raise an alarm even if the PC's AI is busy, and the AI can identify what the tripwire cannot.</div>
"""),
("hw", "7. Hardware", T(["Part", "Connected to", "Job"], [
    ["ESP8266 NodeMCU v1.0 (ESP-12E, CP2102, 4 MB, 3.3 V, 2.4 GHz Wi-Fi)", "USB / charger", "the field node: confirms, decides locally, drives LEDs + siren"],
    ["Green LED", "D1", "armed"], ["Yellow LED", "D2", "something seen (camera or ultrasonic)"], ["Red LED", "RX (GPIO3)", "alarm (flashes until stopped)"],
    ["Push button", "D7 → GND", "arm / disarm; during an alarm: stop it (then 60 s snooze)"],
    ["HC-SR04 ultrasonic sensor", "VCC VIN 5 V · TRIG D0 · ECHO → 1 kΩ → D6 · GND", "invisible tripwire, 2 cm – 4 m"],
    ["Passive buzzer", "between D8 and D5 (push-pull)", "two-tone siren 2.2 / 3 kHz"],
    ["Smartphone(s)", "Wi-Fi (IP Webcam :8080 / DroidCam :4747)", "camera, light %, sound dB, torch at night"],
    ["Laptop (i5-10310U, no GPU)", "same Wi-Fi", "Docker (Mosquitto, Node-RED, InfluxDB), AI, dashboard"],
]) + f"""<div class="fig">{WIRE}<div class="cap">Complete wiring (board in the breadboard, HC-SR04 on 4 female–male wires)</div></div>
<div class="note">Why a resistor on ECHO? The HC-SR04 runs on 5 V, so ECHO sends 5 V; the ESP8266 accepts 3.3 V. The 1 kΩ limits the current.
Why push-pull? D8 and D5 switch in opposite directions, the buzzer sees +3.3 V / −3.3 V: twice the swing, ~4× the power.</div>"""),
("sw", "8. Software – who does what", T(["Component", "Technology", "What it does"], [
    ["Station firmware", "C++ / Arduino (PubSubClient, ArduinoJson), BearSSL TLS", "rules 1, 2, 4, 6 and the tripwire; LEDs, siren, button; publishes status 2×/s and events"],
    ["Vision service", "Python, OpenCV, Ultralytics YOLOv8n, Flask", "one thread per camera, YOLO round-robin, identification, snapshots, dashboard web server :5000, Telegram"],
    ["Identification (stage 2)", "OpenCV YuNet + SFace (faces), EfficientNet-B0 (species)", "\"Reda (known face)\" / \"unknown person\" / \"a tabby cat\" in ≈ 0.2 s; option: Ollama moondream (≈ 30 s)"],
    ["Broker", "Eclipse Mosquitto 2 (Docker)", "passwords, per-topic ACL, TLS 8883, WebSocket 9001 / 9443"],
    ["Rules + history", "Node-RED 4 (Docker)", "rule 5 (alarm decision), rule 7 (intrusion/tamper), writes everything to InfluxDB"],
    ["Database", "InfluxDB 2.7 (Docker)", "time series: status, events, vision results, alerts, commands"],
    ["Dashboard", "HTML/JS, MQTT over WebSocket (FR/EN)", "station state, zones, live video of every camera, add cameras by IP, history, Arm/Disarm/Stop"],
    ["Telegram", "Bot API (sendPhoto / sendMediaGroup)", "alarm with photo to the registered members only, 30 s anti-spam"],
    ["Simulation", "Wokwi (ESP32), Python twin, mini broker, Node-RED lite", "the whole chain without hardware (<code>./run_sim.sh</code>)"],
])),
("rules", "9. Decision rules", T(["Rule", "Where", "Condition", "Action"], [
    ["1 Confirmation", "station", "≥ 7 consecutive YOLO detections (≈ 1.3 s), gap < 1 s", "presence confirmed"],
    ["2 Armed", "station", "system armed", "<code>event detect</code>, yellow LED"],
    ["4 Lost", "station", "nothing seen for 1.5 s", "<code>event clear</code>"],
    ["5 Alarm (AI)", "Node-RED", "watch list (person, animals…), armed, face not known, one alarm per detection", "<code>alert</code> alarm, else info"],
    ["6 Night", "station + PC", "phone light < 30 %", "<code>night:true</code>, torch on"],
    ["7 Intrusion", "station + Node-RED", "HC-SR04: < 80 cm and 20 cm closer than the scene for 0.5 s, armed (also tamper)", "local alarm + <code>alert</code> alarm"],
    ["Stop", "station", "button, FLASH key or dashboard (no automatic stop)", "<code>alarm_off</code>, 60 s snooze"],
]) + "<p>Rule 3 (follow the target with the servo) disappeared with the turret; it is replaced by the zone (left / centre / right).</p>"),
("sec", "10. Security", T(["Threat", "Protection"], [
    ["Someone reads or fakes messages", "MQTT users + passwords, <b>per-topic ACL</b> (only <code>app</code> may send commands, only <code>esp32</code> may publish status/events)"],
    ["Sniffing on the Wi-Fi", "<b>TLS</b> on 8883 (station) and 9443 (dashboard) with our own CA; the CA is compiled into the firmware"],
    ["Dashboard open to anyone", "login (DASH_USER / DASH_PASS)"],
    ["Secrets leaked", "random passwords in <code>server/.env</code>, <code>secrets.h</code> generated, both excluded from packages/git"],
    ["Alerts to strangers", "the bot only writes to the chat IDs in <code>TELEGRAM_CHAT_IDS</code>"],
    ["Weak point", "public-broker mode (hotspots that isolate devices) is not encrypted → tests only"],
])),
("results", "11. Results", T(["Measure", "Result"], [
    ["Detection → alarm decision", "median 0.37 s, mean 0.41 s, max 4.3 s (77 detections)"],
    ["Light identification", "≈ 0.2 s (21–335 ms)"], ["YOLOv8n", "≈ 70 ms / image (≈ 14 img/s)"], ["Dashboard video", "≈ 12 fps"],
    ["Classification on 6 test images", "6/6 correct (YOLO+light) · moondream 6/6 but ≈ 30 s each"],
    ["HC-SR04", "stable 208–210 cm on a wall; intrusion → alert verified end to end"],
    ["Telegram", "test alarm with photo received"], ["TLS on home routers", "connects in a few seconds"],
]) + T(["Requirement", "Target", "Obtained"], [
    ["Decision after detection", "< 1 s", "0.37 s ✔"], ["Local AI identification", "< 5 s", "0.2 s ✔"], ["Video", "≥ 10 fps", "12 fps ✔"],
    ["False alarms", "multi-measure confirmation", "7 frames / 5 ultrasonic readings ✔"], ["≥ 2 sensors of different natures", "2", "4 ✔"],
    ["Secure communication", "credentials + TLS", "✔ (except isolating hotspot)"], ["AI evaluation", "≈ 40 images", "6 images ✘ (to finish)"],
])),
("limits", "12. Limits and future work", """<div class="grid"><div class="card"><h3>Limits</h3><ul>
<li>AI needs the PC; several cameras slow it down (no GPU).</li><li>Evaluation done on 6 images instead of 40.</li>
<li>No member faces enrolled yet → every person is \"unknown\".</li><li>HC-SR04 sees a narrow cone (≈ 15°): a tripwire, not a room scan.</li>
<li>Passive buzzer still modest; hotspot mode not encrypted.</li></ul></div>
<div class="card"><h3>Future work</h3><ul><li>Finish the 40-image evaluation, compare two YOLO sizes.</li>
<li>Enroll faces; Telegram commands (arm, disarm, photo).</li><li>PIR sensor; active 5 V buzzer.</li>
<li>Dedicated router for end-to-end TLS; new servo for the turret.</li>
<li>AI on a Raspberry Pi 5 / Jetson and a small <b>solar panel</b> – the reason for the name.</li></ul></div></div>"""),
("demo", "13. Demo script for the presentation", """<ol>
<li><b>Before:</b> start Docker + dashboard (<code>BRIDGE=0 SOURCE=none ./run_wokwi.sh</code>), plug the station, open the dashboard on the projector and Telegram on a phone.</li>
<li>Show the station: green LED = armed. Show the dashboard: station online, live camera tiles.</li>
<li><b>Camera path:</b> walk in front of the camera → yellow LED, AI result \"unknown person\" → red LED + siren + red banner → Telegram photo arrives.</li>
<li>Press the <b>button</b> → alarm stops (60 s snooze). Show the history (InfluxDB) with the snapshot.</li>
<li><b>Ultrasonic path:</b> put a hand 20 cm in front of the HC-SR04 → immediate siren, Telegram album \"INTRUSION – 20 cm\".</li>
<li><b>Disarm</b> from the dashboard → green LED off, walking in front does nothing. Re-arm.</li>
<li>Optional: show Node-RED (rules as a flow) and the ACL/TLS config for the security question.</li>
</ol><div class="note">Backup if the hardware fails: <code>./run_sim.sh</code> runs the whole chain with a simulated camera and station.</div>"""),
("qa", "14. Questions the jury may ask", "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in [
    ("Why MQTT and not HTTP?", "Publish/subscribe: one message reaches every subscriber (station, Node-RED, dashboard, Python) with a permanent light connection; HTTP would need polling."),
    ("Why not send the video over MQTT?", "Video is heavy and continuous; MQTT is for small messages. Video goes over HTTP (MJPEG) from the phone to the PC; only results travel on MQTT."),
    ("Why does the ESP8266 confirm instead of the PC?", "The station is the field node: it confirms locally (rule 1), keeps working with the button and the tripwire even if the PC is busy, and drives the actuators directly."),
    ("How do you avoid false alarms?", "7 consecutive YOLO detections, per-class confidence thresholds, known faces don't alarm, one alarm per detection, ultrasonic needs 5 readings and a 20 cm difference from the learned background."),
    ("What does the HC-SR04 measure?", "It sends a 40 kHz pulse and times the echo: distance = time × 343 m/s ÷ 2. TRIG starts a measurement, ECHO stays high for the travel time."),
    ("Why a resistor on ECHO?", "ECHO outputs 5 V, the ESP8266 is a 3.3 V chip; the 1 kΩ limits the current into the pin's protection diode to about 1 mA."),
    ("What is push-pull?", "The buzzer sits between two pins that are always opposite (one high, one low): it sees ±3.3 V instead of 0/3.3 V, twice the swing, about four times the power."),
    ("How is it secured?", "Passwords per client, per-topic ACL, TLS with our own certificate authority, dashboard login, secrets out of git, Telegram only to registered chats."),
    ("Why is TLS off on the hotspot?", "The hotspot isolates devices, so the board cannot reach the PC; we go through a public broker + bridge. On a normal router the board uses TLS directly."),
    ("Why YOLO + light identification instead of an LLM?", "The LLM takes ≈ 30 s per image on our CPU; YOLO + face recognition/EfficientNet answer in ≈ 0.2 s with the same accuracy on our tests."),
    ("Where is the data stored?", "InfluxDB (time-series database), bucket detections: status, events, AI results, alerts, commands, each with a timestamp."),
    ("What happens if the PC goes down?", "The station keeps its LEDs, button and ultrasonic alarm; camera identification and Telegram stop until the PC is back."),
    ("Why the name SolarSense?", "The station is meant to run on a small solar panel at the edge of a site; that is in the future work."),
])),
("slides", "15. Suggested slide outline (for tomorrow)", "".join(f'<div class="slide"><b>{i}. {t}</b> – {d}</div>' for i, (t, d) in enumerate([
    ("Title", "SolarSense – smart intrusion detection station · Groupe 5 · supervisors · logo"),
    ("Problem", "cameras record but nobody watches; motion detectors cry wolf"),
    ("Our solution", "detect → confirm → identify → decide → alert with photo"),
    ("Architecture", "4 layers figure"), ("Hardware", "station photo/wiring: ESP8266, HC-SR04, LEDs, buzzer, button + phone"),
    ("Detection flow", "two paths: camera + AI, ultrasonic tripwire"), ("AI", "YOLOv8n + face recognition / EfficientNet, 0.2 s vs 30 s LLM"),
    ("Rules", "rules 1, 2, 4, 5, 6, 7 table"), ("Node-RED + InfluxDB", "flow screenshot + history"),
    ("Dashboard + Telegram", "screenshots: live cameras, alarm banner, Telegram photo"),
    ("Security", "users, ACL, TLS, secrets"), ("Results", "0.37 s, 0.2 s, 12 fps, tests table"),
    ("Challenges", "turret → station, ESP32 → ESP8266, hotspot isolation, quiet buzzer"),
    ("Limits & future", "40-image evaluation, faces, solar panel"), ("Demo", "live"), ("Questions", "thank you"),
], 1))),
]

# =====================================================================================  FILE 2
TREE = [
    ("firmware/solarsense_node/solarsense_node.ino", "the station program (ESP8266 and ESP32 from one file)"),
    ("firmware/solarsense_node/secrets.h", "generated Wi-Fi + MQTT settings and CA certificate (never shared); copies <code>secrets_*.h.bak</code> per network"),
    ("firmware/solarsense_node/diagram.json", "Wokwi circuit of the ESP32 version"),
    ("firmware/esp_wifi.sh", "one command: connect the board to a Wi-Fi (certificate, secrets, flash, log)"),
    ("firmware/make_secrets.sh", "writes secrets.h (TLS mode or <code>--public</code>)"),
    ("firmware/flash_manual.sh", "ESP32 flashing with BOOT held"),
    ("firmware/sensor_buzzer_test · buzzer_test · buzzer_loud_test · board_test", "small test programs"),
    ("vision/vision_service.py", "cameras, YOLO, identification, snapshots, Telegram, dashboard web server and API"),
    ("vision/light_id.py", "fast stage 2: YuNet + SFace faces, EfficientNet-B0 species"),
    ("vision/common.py", "settings profiles (public/local), .env loading, MQTT client helper"),
    ("vision/enroll_face.py", "take photos of a member with the webcam → <code>vision/faces/&lt;Name&gt;/</code>"),
    ("vision/telegram_setup.py", "Telegram bot setup (finds chats) and <code>--test</code>"),
    ("vision/benchmark_llm.py · benchmark_results.csv", "LLM vs light identification timing"),
    ("vision/cameras.json · snapshots/ · models/ · test_images/ · yolov8n.pt", "saved cameras, alarm photos, ONNX models, test images, YOLO weights"),
    ("dashboard/ (index.html, app.js, style.css)", "web app served by the vision service"),
    ("nodered/flows.json · settings.js · flows_cred.json", "Node-RED rules and history (mounted into the container)"),
    ("server/docker-compose.yml · setup.sh · make_certs.sh · mosquitto/", "Docker stack, first-time setup, TLS certificates, broker config + ACL"),
    ("server/.env", "all secrets (MQTT passwords, Influx token, dashboard login, Telegram token + chats)"),
    ("sim/ (mini_broker.py, nodered_lite.*, node_sim.py, wokwi_bridge.py)", "offline simulation and the public-broker bridge"),
    ("run_sim.sh · run_wokwi.sh", "start the simulation / the real system"),
    ("docs/", "report PDF, wiring guides (PDF + HTML), test pages, this preparation folder"),
    ("archive/radar_v1/", "the former radar-turret version"),
    ("dist/", "zipped packages, pitch decks (FR/EN), promo videos"),
]
P2 = [
("tree", "1. Repository map", T(["Path", "Purpose"], [[f"<code>{a}</code>", b] for a, b in TREE])),
("fw", "2. Station firmware", """
<h3>States and behaviour</h3><p>Two states: <code>watch</code> and <code>detected</code>. Loop: Wi-Fi → MQTT → read inputs → ultrasonic → decide → status every 500 ms → LEDs/siren.</p>
""" + T(["Constant", "Value", "Meaning"], [
    ["CONFIRM_DETECTIONS", "7", "consecutive camera detections to confirm (≈ 1.3 s at 5/s)"], ["SEEN_GAP_MS", "1000", "max gap between two detections"],
    ["CLEAR_TIMEOUT_MS", "1500", "rule 4"], ["ALARM_TIMEOUT_MS", "0", "no automatic stop"], ["ALARM_SNOOZE_MS", "60000", "ignore alarms after a manual stop"],
    ["STATUS_PERIOD_MS", "500", "status messages"], ["NIGHT_LIGHT_PCT", "30", "rule 6"], ["ZONE_EDGE", "0.17", "left / centre / right"],
    ["ULTRA_PERIOD_MS / CONFIRM", "100 / 5", "10 measurements/s, 0.5 s to confirm"], ["ULTRA_TRIP_CM / MARGIN_CM", "80 / 20", "tripwire distance"],
    ["ULTRA_REARM_MS", "5000", "max one intrusion event per 5 s"], ["SIREN_HZ_HIGH / LOW", "3000 / 2200", "two-tone siren"],
]) + T(["Function", "ESP8266 pin", "ESP32 pin"], [
    ["Green LED (armed)", "D1 / GPIO5", "27"], ["Yellow LED (presence)", "D2 / GPIO4", "25"], ["Red LED (alarm)", "RX / GPIO3", "26"],
    ["On-board LED", "D4 / GPIO2 (active LOW)", "2"], ["Button ARM", "D7 / GPIO13", "32"], ["Alarm-off button", "FLASH (D3 / GPIO0)", "33 + BOOT"],
    ["HC-SR04 TRIG / ECHO", "D0 / GPIO16 · D6 / GPIO12", "18 · 19"], ["Buzzer", "D8 / GPIO15 + D5 / GPIO14 (push-pull)", "14 to GND"],
    ["Touch tamper", "–", "GPIO4 (touchRead)"],
]) + """
<h3>Networking</h3><ul>
<li><b>TLS mode</b> (normal router): broker = PC IP, port 8883, user <code>esp32</code>; BearSSL checks the CA; time from NTP (fallback: build time). The certificate holds the IP also as a DNS name (BearSSL only matches DNS names).</li>
<li><b>Public mode</b> (isolating hotspot): <code>broker.hivemq.com:1883</code>, root <code>solarsense-g5</code>, the PC runs <code>sim/wokwi_bridge.py</code>.</li>
<li>Serial on the ESP8266 is TX-only (RX = red LED); 115200 baud. D3/D4/D8 are boot pins: D8 must stay LOW at power-up (the buzzer path is fine).</li></ul>
<h3>HC-SR04 algorithm</h3><p>10 µs TRIG pulse → <code>pulseIn(ECHO, 25 ms)</code> → cm = µs × 0.0343 / 2. At boot: median of 7 readings = background; trip distance = min(80, background − 20); disabled if &lt; 10 cm.
5 close readings in a row → <code>intrusion</code> event (with <code>dist</code>) + local alarm if armed.</p>"""),
("mqtt", "3. MQTT – broker, users, topics", T(["Listener", "Use"], [
    ["1883", "inside Docker / PC services (passwords)"], ["8883", "TLS – the station"], ["9001", "WebSocket – dashboard (local)"], ["9443", "WebSocket + TLS – dashboard from a phone"],
]) + T(["User", "Rights (ACL)"], [
    ["esp32", "write status, event · read alert, cmd, vision"], ["nodered", "read/write everything"], ["vision", "write vision · read everything"], ["app", "read everything · write cmd"],
]) + T(["Topic (root <code>solarsense</code>)", "From → to", "Example payload"], [
    ["status (2/s)", "station → all", '<code>{"state":"watch","obj":false,"armed":true,"alarm":false,"light":64,"sound":41,"night":false,"src":"phone","dist":209,"near":false}</code>'],
    ["event", "station → all", '<code>{"type":"detect","label":"person","zone":"left","armed":true,"night":false}</code> · types: detect, clear, armed, disarmed, intrusion (+dist), tamper, alarm_off, online, ready'],
    ["vision (stream 5/s)", "PC → station", '<code>{"yolo":"person","conf":0.81,"dx":-0.22,"zone":"left","cam":"2","cam_name":"Entrée"}</code>'],
    ["vision (AI result)", "PC → Node-RED", '<code>{"yolo":"person","desc":"an unknown person","known":false,"stage":"light","latency_ms":180,"snapshot":"…jpg","detect_id":…}</code>'],
    ["vision (phone sensors)", "PC → station", '<code>{"phone":{"light_pct":64,"sound_db":41}}</code>'],
    ["alert", "Node-RED → all", '<code>{"level":"alarm","label":"intrusion","desc":"something 42 cm in front of the station","zone":"station"}</code>'],
    ["cmd", "dashboard → station", '<code>{"armed":false}</code> · <code>{"alarm":"off"}</code>'],
])),
("nodered", "4. Node-RED flow", T(["Node", "Role"], [
    ["mqtt in (all topics) → switch by topic", "dispatch status / event / vision / cmd / alert"],
    ["delay max 2/s → status → history", "status points for InfluxDB"],
    ["events (detect/clear/armed/intrusion)", "remembers armed + detection id; <b>rule 7</b>: intrusion/tamper while armed → alert"],
    ["RULE 5 – alarm decision", "watch-list regex on YOLO label + description, armed, not known, one alarm per detection → alert alarm / info"],
    ["commands, alerts → history", "log commands and alerts"], ["mqtt out (publish alert)", "to <code>solarsense/alert</code>"],
    ["→ InfluxDB line protocol → http request", "writes to InfluxDB v2 API (token from env)"],
])),
("influx", "5. InfluxDB", T(["Measurement", "Tags", "Fields"], [
    ["status", "state", "obj, label, zone, armed, alarm, light, sound, night, dist, near"],
    ["event", "type", "label, zone, armed, night, dist"], ["vision", "yolo", "conf, desc, stage, latency_ms, zone, known, snapshot"],
    ["alert", "level", "label, desc, zone, reason"], ["cmd", "–", "armed, alarm"],
]) + "<p>Org <code>solarsense</code>, bucket <code>detections</code>, URL <code>http://localhost:8086</code>.</p>"),
("vision", "6. Vision service", T(["Item", "Details"], [
    ["Cameras", "any number; one capture thread each (<code>Camera</code> class); YOLO round-robin; saved in <code>vision/cameras.json</code>; added from the dashboard by IP"],
    ["YOLO", "YOLOv8n, image size 416; targets person / cat / dog / cell phone; min confidence person 0.55, cat/dog 0.40, phone 0.45"],
    ["Stage 2", "<code>--stage2 light</code> (default, ≈ 0.2 s) · <code>llm</code> (Ollama moondream ≈ 30 s) · <code>none</code>"],
    ["Faces", "YuNet detection + SFace recognition, cosine threshold 0.363, photos in <code>vision/faces/&lt;Name&gt;/</code>"],
    ["Phone", "IP Webcam: <code>/video</code>, <code>/sensors.json</code> (light, sound), torch on at night"],
    ["Telegram", "AI snapshot for camera alarms; fresh frame of every live camera (album) for intrusion/tamper; 30 s cooldown (<code>TELEGRAM_COOLDOWN_S</code>)"],
    ["Main options", "<code>--source</code> (0, URL, sim, none) · <code>--stage2</code> · <code>--port 5000</code> · <code>--imgsz</code> · <code>--https</code> · <code>--phone</code>"],
]) + T(["Web route", "Use"], [
    ["/", "dashboard"], ["/api/config", "MQTT WebSocket settings for the page"], ["/api/cameras (GET, POST) · /api/cameras/&lt;id&gt; (DELETE)", "list / add / remove cameras"],
    ["/api/history", "history (InfluxDB or memory)"], ["/video · /video/&lt;id&gt;", "MJPEG stream with boxes"], ["/snapshot/&lt;name&gt;", "alarm photos"],
])),
("server", "7. Server, Docker and secrets", T(["Container", "Image", "Port"], [
    ["solarsense-mosquitto", "eclipse-mosquitto:2", "1883, 8883, 9001, 9443"], ["solarsense-nodered", "nodered/node-red:4.0", "1880"], ["solarsense-influxdb", "influxdb:2.7", "8086"],
]) + T(["server/.env key", "Use"], [
    ["MQTT_ESP32_PASS · MQTT_NODERED_PASS · MQTT_VISION_PASS · MQTT_APP_PASS", "broker passwords per user"],
    ["INFLUX_ADMIN_PASS · INFLUX_TOKEN", "database"], ["DASH_USER · DASH_PASS", "dashboard login"], ["NODERED_ADMIN_PASS", "Node-RED editor"],
    ["TELEGRAM_TOKEN · TELEGRAM_CHAT_IDS", "bot and the members' chats"], ["LAN_IP", "PC address at setup"],
])),
("sim", "8. Simulation", T(["Tool", "Use"], [
    ["./run_sim.sh", "everything offline: mini broker, Node-RED lite, Python twin of the station, simulated intruder every 20 s"],
    ["Wokwi + diagram.json", "ESP32 version in the browser, public broker, bridged to our server"],
    ["sim/node_sim.py", "Python twin of the station (<code>NODE=sim</code>)"], ["sim/wokwi_bridge.py", "copies public-broker ↔ local Mosquitto"],
])),
("cmds", "9. Commands cheat sheet", """<pre># connect the station to a Wi-Fi and flash SolarSense
firmware/esp_wifi.sh "WiFi name"            # --public for isolating hotspots
# start the server side (Docker + AI + dashboard on :5000)
BRIDGE=0 SOURCE=none ./run_wokwi.sh          # without BRIDGE=0 in public mode
# offline demo
./run_sim.sh
# flash a test program / read the board
arduino-cli compile --fqbn esp8266:esp8266:nodemcuv2 -u -p /dev/ttyUSB0 firmware/&lt;folder&gt;
arduino-cli monitor -p /dev/ttyUSB0 -c baudrate=115200
# Telegram
.venv/bin/python vision/telegram_setup.py &lt;TOKEN&gt;   # add members who pressed START
.venv/bin/python vision/telegram_setup.py --test
# enroll a member's face
.venv/bin/python vision/enroll_face.py Reda
# PC changed network (done by esp_wifi.sh)
server/make_certs.sh &amp;&amp; docker restart solarsense-mosquitto
# rebuild documents
python3 docs/rapport_src/build_rapport.py
python3 docs/presentation_prep/build_explainers.py</pre>"""),
("net", "10. Network notes", """<ul>
<li>The ESP8266 only sees <b>2.4 GHz</b> networks (iPhone hotspot: enable \"Maximise Compatibility\").</li>
<li>Some hotspots isolate clients (no traffic between devices) → public mode + bridge.</li>
<li>The broker certificate is issued for the PC's current IP; a new network = new certificate (automatic in <code>esp_wifi.sh</code>), the CA stays the same so the firmware's CA stays valid.</li>
<li>Networks configured so far: LB_ADSL_XARG, ADSL_inwi_2.4G_9B3F (TLS), S24 (public), iPhone hotspot (TLS).</li></ul>"""),
("docs", "11. Documents", T(["File", "Content"], [
    ["docs/PFM_IoT_Groupe5.pdf", "the report (compte rendu, French, 22 pages)"], ["docs/SolarSense_ESP8266_Wiring_Full.pdf", "wiring, board in the breadboard"],
    ["docs/SolarSense_ESP8266_Wiring_FemaleMale.pdf", "wiring with female–male wires"], ["docs/sensor_buzzer_test.html · buzzer_test.html · buzzer_loud_test.html", "test set-ups"],
    ["HOW_TO_RUN.txt", "how to run everything"], ["dist/SolarSense_Pitch_*.pptx", "5-minute pitch decks (FR/EN) – older, radar era"],
])),
("gloss", "12. Glossary", T(["Term", "Meaning"], [
    ["MQTT", "light publish/subscribe protocol: clients publish on topics, the broker forwards to subscribers"], ["Broker", "the MQTT server (Mosquitto)"],
    ["ACL", "access-control list: who may read/write which topic"], ["TLS", "encryption + server authentication (same as HTTPS)"],
    ["CA", "certificate authority: signs the broker certificate; its certificate is in the firmware"], ["YOLO", "\"You Only Look Once\": real-time object detector"],
    ["MJPEG", "video as a stream of JPEG images over HTTP"], ["Push-pull", "load between two opposite outputs: double voltage swing"],
    ["Tripwire", "invisible barrier: alarm when something crosses a distance"], ["Node-RED", "visual flow-based programming tool for IoT rules"],
    ["InfluxDB", "time-series database"], ["NodeMCU", "ESP8266 development board with USB"],
])),
]

(HERE / "SolarSense_1_Project_Explained.html").write_text(page("SolarSense – Project explained",
    "The whole project as a story: what it is, why, how it works, results, demo and questions. Prepared for the presentation.", P1), encoding="utf-8")
(HERE / "SolarSense_2_Technical_Reference.html").write_text(page("SolarSense – Technical reference",
    "Everything in the repository: files, firmware, pins, MQTT, rules, database, AI, server, commands.", P2), encoding="utf-8")
print("wrote", HERE / "SolarSense_1_Project_Explained.html")
print("wrote", HERE / "SolarSense_2_Technical_Reference.html")
