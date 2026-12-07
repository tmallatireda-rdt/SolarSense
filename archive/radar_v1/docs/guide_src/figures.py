"""All figures of the architecture guide (returns SVG strings)."""
from draw import *  # noqa: F401,F403


# ===================================================================== 4 layers
def fig_layers():
    W, H = 780, 420
    b = [canvas(W, H)]
    rows = [("1  PERCEPTION", "#e3f2fd", "#1f6fb2", 18), ("2  NETWORK / GATEWAY", "#e8f5e9", "#2e7d32", 118),
            ("3  PROCESSING", "#fff3e0", "#ef6c00", 218), ("4  APPLICATION", "#f3e5f5", "#7b1fa2", 318)]
    for name, fill, stroke, y in rows:
        b.append(f'<rect x="8" y="{y}" width="{W-16}" height="88" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
        b.append(t(18, y + 16, name, 10, "start", stroke, "bold"))
    # layer 1
    b.append(box(24, 40, 220, 58, "Turret (real / Wokwi)", ["HC-SR04P distance · LDR light", "servo · buzzer · red/green LED"], "#1f6fb2"))
    b.append(box(262, 40, 170, 58, "Camera", ["ESP32-CAM, phone (IP Webcam)", "or laptop webcam"], "#1f6fb2"))
    b.append(box(450, 40, 316, 58, "Phone mode (no ultrasonic)", ["phone: camera + light + sound", "ESP32 node: LEDs · 2 buttons · touch wire"], "#1f6fb2"))
    # layer 2
    b.append(box(24, 140, 220, 58, "ESP32 (Wi-Fi)", ["JSON over MQTT · PubSubClient", "TLS 8883 + user/password"], "#2e7d32"))
    b.append(box(262, 140, 250, 58, "Mosquitto broker (Docker)", ["1883 local · 8883 TLS · 9001 WebSocket", "passwords + per-topic ACL"], "#2e7d32"))
    b.append(box(530, 140, 236, 58, "Video: HTTP MJPEG", ["camera → PC (not MQTT)", "Wokwi: public broker + bridge"], "#2e7d32"))
    # layer 3
    b.append(box(24, 240, 220, 58, "Node-RED :1880", ["routes topics · RULE 5 (alarm)", "writes the history"], "#ef6c00"))
    b.append(box(262, 240, 170, 58, "InfluxDB :8086", ["bucket radar · 5 measurements", "time-stamped history"], "#ef6c00"))
    b.append(box(450, 240, 316, 58, "Vision service (Python)", ["YOLOv8n (every frame) + faces / EfficientNet", "on lock: identification ≈ 0.2 s"], "#ef6c00"))
    # layer 4
    b.append(box(24, 340, 340, 58, "Web dashboard :5000 (PC + phone)", ["radar · live video · AI result · history", "buttons: arm / disarm / alarm off / recalibrate"], "#7b1fa2"))
    b.append(box(382, 340, 186, 58, "Telegram bot", ["photo + identification", "group members only"], "#7b1fa2"))
    b.append(box(586, 340, 180, 58, "LEDs + buzzer", ["the alarm on the device", "(output of rule 5)"], "#7b1fa2"))
    # arrows
    for x in (134, 347):
        b.append(arrow(x, 99, x, 138))
    b.append(arrow(244, 169, 260, 169))
    b.append(arrow(387, 199, 387, 238, "MQTT", lx=410, ly=222))
    b.append(arrow(300, 199, 160, 238, "", ))
    b.append(arrow(347, 299, 347, 238 + 60 + 1, ""))
    b.append(arrow(600, 99, 640, 138))
    b.append(arrow(640, 199, 640, 238))
    b.append(arrow(134, 299, 134, 338))
    b.append(arrow(560, 299, 475, 338))
    b.append(arrow(512, 199, 540, 238, ""))
    b.append(arrow(244, 269, 260, 269, ""))
    b.append(arrow(700, 299, 700, 338, ""))
    return svg(W, H, "".join(b))


# ===================================================================== wiring
def fig_turret_wiring():
    W, H = 800, 520
    used = {"3V3", "34", "25", "26", "27", "13", "5V", "GND", "18", "5"}
    b = [canvas(W, H)]
    esp, P = esp32(330, 30, used)
    # rails + GND bus
    b.append(rail(30, 740, 482, "#d62828", "5V"))
    b.append(rail(30, 740, 500, "#222", "GND"))
    b.append(f'<line x1="290" y1="70" x2="290" y2="500" stroke="#222" stroke-width="3" opacity="0.8"/>')
    b.append(t(286, 66, "GND bus", 7.5, "end", "#222", "bold"))
    # LDR
    s, L = ldr_module(40, 50); b.append(s)
    b.append(wire([L["VCC"], (318, L["VCC"][1]), (318, P["3V3"][1]), P["3V3"]], "#d62828"))
    b.append(wire([L["GND"], (290, L["GND"][1])], "#222"))
    b.append(wire([L["AO"], (310, L["AO"][1]), (310, P["34"][1]), P["34"]], "#2f6fd6"))
    # buzzer
    s, Bz = buzzer(80, 200); b.append(s)
    b.append(wire([Bz["+"], (302, Bz["+"][1]), (302, P["25"][1]), P["25"]], "#8b3fd1"))
    b.append(wire([Bz["-"], (290, Bz["-"][1])], "#222"))
    # red LED + resistor
    s, R = led(60, 262, "red", "ALARM"); b.append(s)
    s, r1 = resistor(110, 302); b.append(s)
    b.append(wire([R["A"], (56, 302), r1["1"]], "#d62828"))
    b.append(wire([r1["2"], (302, 302), (302, P["26"][1]), P["26"]], "#d62828"))
    b.append(wire([R["C"], (64, 284), (290, 284)], "#222"))
    # green LED + resistor
    s, G = led(60, 335, "limegreen", "ARMED"); b.append(s)
    s, r2 = resistor(110, 375); b.append(s)
    b.append(wire([G["A"], (56, 375), r2["1"]], "#2e9e4f"))
    b.append(wire([r2["2"], (310, 375), (310, P["27"][1]), P["27"]], "#2e9e4f"))
    b.append(wire([G["C"], (64, 357), (290, 357)], "#222"))
    # servo
    s, S = servo(200, 415); b.append(s)
    b.append(wire([S["PWM"], (150, S["PWM"][1]), (150, 405), (318, 405), (318, P["13"][1]), P["13"]], "#f08c00"))
    b.append(wire([S["V+"], (140, S["V+"][1]), (140, 482)], "#d62828"))
    b.append(wire([S["GND"], (160, S["GND"][1]), (160, 470), (290, 470)], "#6d4c2f"))
    # ESP power
    b.append(wire([P["5V"], (326, P["5V"][1]), (326, 482)], "#d62828"))
    b.append(wire([P["GND"], (290, P["GND"][1])], "#222"))
    # HC-SR04 on the right
    s, U = hcsr04(590, 150); b.append(s)
    b.append(wire([U["TRIG"], (520, U["TRIG"][1]), (520, P["5"][1]), P["5"]], "#f08c00"))
    b.append(wire([U["ECHO"], (500, U["ECHO"][1]), (500, P["18"][1]), P["18"]], "#e0b800"))
    b.append(wire([U["VCC"], (560, U["VCC"][1]), (560, 120), (760, 120), (760, 482), (740, 482)], "#d62828"))
    b.append(wire([U["GND"], (570, U["GND"][1]), (570, 500)], "#222"))
    b.append(esp)
    b.append(t(600, 262, "HC-SR04P = 3.3 V version on the real board", 7.5, "start", "#4b5a54"))
    b.append(t(600, 274, "(the 5 V HC-SR04 ECHO would need a divider)", 7.5, "start", "#4b5a54"))
    b.append(t(560, 380, "Real board: 5 V rail = separate 5 V 2 A supply,", 8, "start", "#4b5a54"))
    b.append(t(560, 392, "grounds connected together (common GND).", 8, "start", "#4b5a54"))
    return svg(W, H, "".join(b))


def fig_node_wiring():
    W, H = 800, 470
    used = {"32", "33", "25", "26", "27", "GND", "4", "2"}
    b = [canvas(W, H)]
    esp, P = esp32(330, 20, used, onboard_led=True)
    b.append(f'<line x1="290" y1="40" x2="290" y2="440" stroke="#222" stroke-width="3" opacity="0.8"/>')
    b.append(t(286, 36, "GND bus", 7.5, "end", "#222", "bold"))
    b.append(wire([P["GND"], (290, P["GND"][1])], "#222"))
    # buttons (above their pins)
    s, Ba = button(80, 70, "green", "ARM / DISARM"); b.append(s)
    b.append(wire([Ba["1"], (318, Ba["1"][1]), (318, P["32"][1]), P["32"]], "#2f6fd6"))
    b.append(wire([Ba["2"], (290, Ba["2"][1])], "#222"))
    s, Bo = button(80, 140, "red", "ALARM OFF"); b.append(s)
    b.append(wire([Bo["1"], (310, Bo["1"][1]), (310, P["33"][1]), P["33"]], "#8b3fd1"))
    b.append(wire([Bo["2"], (290, Bo["2"][1])], "#222"))
    # LEDs (below their pins)
    rows = [("yellow", "TARGET", "25", 250, 302, "#e0b800"), ("red", "ALARM", "26", 318, 310, "#d62828"),
            ("limegreen", "ARMED", "27", 386, 318, "#2e9e4f")]
    for col, lab, pin, y, vx, wc in rows:
        s, Lp = led(60, y, col, lab); b.append(s)
        s, rr = resistor(110, y + 40); b.append(s)
        b.append(wire([Lp["A"], (56, y + 40), rr["1"]], wc))
        b.append(wire([rr["2"], (vx, y + 40), (vx, P[pin][1]), P[pin]], wc))
        b.append(wire([Lp["C"], (64, y + 22), (290, y + 22)], "#222"))
    # touch wire on GPIO 4 (right side)
    s, Tp = touch_pad(560, P["4"][1]); b.append(s)
    b.append(wire([P["4"], Tp["P"]], "#9aa3ad"))
    b.append(t(600, P["4"][1] - 18, "GPIO 4 = touch sensor T0", 7.5, "start", "#4b5a54"))
    b.append(esp)
    # phone + PC
    b.append(f'<rect x="610" y="40" width="62" height="118" rx="10" fill="#222" stroke="#000"/>'
             f'<rect x="616" y="52" width="50" height="92" rx="3" fill="#cfe8ff"/>'
             f'<circle cx="641" cy="66" r="7" fill="#333"/>')
    b.append(t(641, 105, "IP", 9, "middle", "#1b2b25", "bold") + t(641, 117, "Webcam", 8, "middle", "#1b2b25"))
    b.append(t(641, 172, "Redmi = camera +", 7.5, "middle", "#4b5a54") + t(641, 183, "light + sound", 7.5, "middle", "#4b5a54"))
    b.append(t(560, 420, "USB = power only (5 V from the PC or a charger).", 8, "start", "#4b5a54"))
    b.append(t(560, 432, "Buttons use the ESP32 internal pull-up:", 8, "start", "#4b5a54"))
    b.append(t(560, 444, "released = HIGH, pressed = LOW.", 8, "start", "#4b5a54"))
    return svg(W, H, "".join(b))


# ===================================================================== MQTT map
def fig_mqtt_map():
    W, H = 800, 380
    b = [canvas(W, H)]
    b.append(f'<rect x="330" y="40" width="140" height="300" rx="10" fill="#e8f5e9" stroke="#2e7d32" stroke-width="2"/>')
    b.append(t(400, 64, "Mosquitto", 13, "middle", "#1b5e20", "bold"))
    b.append(t(400, 80, "broker", 9, "middle", "#2e7d32"))
    topics = [("radar", 115), ("event", 150), ("vision", 185), ("alert", 220), ("cmd", 255)]
    for name, y in topics:
        b.append(f'<rect x="345" y="{y-13}" width="110" height="22" rx="4" fill="#fff" stroke="#81c784"/>')
        b.append(t(400, y + 2, f"solarsense/{name}", 8.5, "middle", "#1b2b25", "bold"))
    b.append(t(400, 300, "# wildcard = all topics", 8, "middle", "#2e7d32"))
    b.append(t(400, 314, "solarsense/# ", 8, "middle", "#2e7d32"))
    # clients
    b.append(box(20, 70, 190, 70, "ESP32 (user esp32)", ["publishes radar, event", "subscribes cmd, alert, vision"], "#1f6fb2"))
    b.append(box(20, 200, 190, 70, "Vision service (vision)", ["publishes vision", "subscribes solarsense/#"], "#c2364a"))
    b.append(box(590, 70, 190, 70, "Node-RED (nodered)", ["subscribes solarsense/#", "publishes alert"], "#ef6c00"))
    b.append(box(590, 200, 190, 70, "Dashboard (app)", ["WebSocket :9001", "subscribes #, publishes cmd"], "#7b1fa2"))
    # arrows ESP
    b.append(arrow(210, 100, 343, 115, "radar 5×/s", size=7.5))
    b.append(arrow(210, 112, 343, 150, "event", lx=262, ly=140, size=7.5))
    b.append(arrow(343, 255, 210, 128, "cmd", lx=250, ly=170, color="#7b1fa2", size=7.5))
    b.append(arrow(343, 222, 210, 134, "", color="#ef6c00", dash=True))
    # vision
    b.append(arrow(210, 225, 343, 185, "vision (dx 5×/s + result)", lx=262, ly=196, size=7.5))
    b.append(arrow(343, 150, 210, 214, "lock → identify", lx=255, ly=232, size=7.5, color="#1f6fb2"))
    # node-red
    b.append(arrow(457, 115, 588, 95, "all topics", size=7.5))
    b.append(arrow(588, 120, 457, 220, "alert", lx=530, ly=170, size=7.5, color="#ef6c00"))
    # dashboard
    b.append(arrow(457, 190, 588, 230, "all topics", lx=520, ly=200, size=7.5))
    b.append(arrow(588, 255, 457, 255, "cmd", size=7.5, color="#7b1fa2"))
    b.append(t(400, 360, "Every arrow = one MQTT PUBLISH. Nobody talks to anybody directly: the broker copies each message", 8.5, "middle", "#4b5a54"))
    b.append(t(400, 372, "to every client whose subscription matches the topic (publish / subscribe = decoupling).", 8.5, "middle", "#4b5a54"))
    return svg(W, H, "".join(b))


# ===================================================================== sequence
def fig_sequence():
    cols = [("ESP32", 60, "#1f6fb2"), ("Mosquitto", 190, "#2e7d32"), ("Node-RED", 320, "#ef6c00"),
            ("Vision (PC)", 450, "#c2364a"), ("InfluxDB", 575, "#7b1fa2"), ("Dashboard", 700, "#7b1fa2")]
    W, H = 780, 520
    b = [canvas(W, H)]
    X = {}
    for name, x, c in cols:
        X[name] = x
        b.append(f'<rect x="{x-52}" y="10" width="104" height="26" rx="5" fill="#fff" stroke="{c}" stroke-width="1.6"/>')
        b.append(t(x, 27, name, 9.5, "middle", "#10251d", "bold"))
        b.append(f'<line x1="{x}" y1="36" x2="{x}" y2="{H-10}" stroke="#b0bec5" stroke-dasharray="4 4"/>')

    y = [52]

    def msg(a, c, text, color="#37474f", dash=False, step=None):
        yy = y[0]
        b.append(arrow(X[a] + (4 if X[c] > X[a] else -4), yy, X[c] - (4 if X[c] > X[a] else -4), yy, "", color, dash))
        lx = (X[a] + X[c]) / 2
        b.append(t(lx, yy - 4, text, 7.6, "middle", color))
        if step:
            b.append(f'<circle cx="14" cy="{yy}" r="8" fill="{color}"/>' + t(14, yy + 3, step, 7.5, "middle", "#fff", "bold"))
        y[0] += 26

    def note(x, text, w=150):
        yy = y[0] - 8
        b.append(f'<rect x="{x-w/2}" y="{yy-10}" width="{w}" height="16" rx="3" fill="#fffde7" stroke="#e0c050"/>')
        b.append(t(x, yy + 2, text, 7.5, "middle", "#5d4c00"))
        y[0] += 18

    note(60, "|d − ref| > 20 cm, twice", 150)
    msg("ESP32", "Mosquitto", "event {type:detect}", "#1f6fb2", step="1")
    msg("ESP32", "Mosquitto", "event {type:lock, angle:72, dist:148}", "#1f6fb2", step="2")
    msg("Mosquitto", "Node-RED", "event → events() → lockId", "#2e7d32")
    msg("Mosquitto", "Vision (PC)", "event lock → identify() thread", "#2e7d32", step="3")
    msg("Node-RED", "InfluxDB", "event,type=lock angle=72,dist=148", "#ef6c00")
    note(450, "snapshot + YOLO + faces/EfficientNet ≈ 0.2 s", 230)
    msg("Vision (PC)", "Mosquitto", "vision {yolo:person, desc:'an unknown person'}", "#c2364a", step="4")
    msg("Mosquitto", "Node-RED", "vision → RULE 5", "#2e7d32")
    msg("Mosquitto", "Dashboard", "vision → 'Identification IA' panel", "#2e7d32")
    note(320, "watch list ✓  armed ✓  not known ✓", 200)
    msg("Node-RED", "Mosquitto", "alert {level:alarm, label:person} (QoS 1)", "#ef6c00", step="5")
    msg("Node-RED", "InfluxDB", "vision … + alert,level=alarm …", "#ef6c00")
    msg("Mosquitto", "ESP32", "alert → buzzer + red LED blink", "#2e7d32", step="6")
    msg("Mosquitto", "Vision (PC)", "alert → Telegram photo", "#2e7d32")
    msg("Mosquitto", "Dashboard", "alert → red ALARME banner", "#2e7d32")
    msg("Dashboard", "Mosquitto", "cmd {alarm:'off'} (button)", "#7b1fa2", step="7")
    msg("Mosquitto", "ESP32", "cmd → buzzer off", "#2e7d32")
    note(60, "nothing for 1.5 s", 120)
    msg("ESP32", "Mosquitto", "event {type:lost} → back to patrol", "#1f6fb2", step="8")
    b.append(t(W / 2, y[0] + 6, "Measured: lock → alarm on the device ≈ 0.3 s (cahier: < 2 s).", 8.5, "middle", "#1b2b25", "bold"))
    return svg(W, y[0] + 16, "".join(b))


# ===================================================================== Node-RED
def fig_nodered():
    W, H = 800, 380
    b = [canvas(W, H)]
    nodes = {}

    def N(key, x, y, kind, label, **kw):
        s, p = nr_node(x, y, kind, label, **kw)
        nodes[key] = p
        b.append(s)

    N("in", 14, 160, "mqtt in", "all SolarSense topics", w=140, inputs=0, status=("green", "connected"))
    N("sw", 190, 140, "switch", "by topic", w=100, outputs=5)
    N("dl", 330, 40, "delay", "max 5/s", w=90)
    N("rad", 450, 40, "function", "radar → history", w=140)
    N("ev", 450, 95, "function", "events (lock/lost/armed)", w=170, status=("grey", "lock @ 72°"))
    N("r5", 450, 150, "function", "RULE 5 – alarm decision", w=170, outputs=2, status=("red", "ALARM person"))
    N("cmd", 450, 215, "function", "commands (arm/disarm/off)", w=170)
    N("al", 450, 268, "function", "alerts → history", w=140)
    N("pub", 660, 112, "mqtt out", "publish alert", w=120)
    N("dbg", 660, 160, "debug", "alerts", w=120)
    N("lp", 620, 236, "function", "→ InfluxDB line protocol", w=160)
    N("http", 470, 330, "http request", "InfluxDB write", w=120)
    N("err", 620, 330, "switch", "error?", w=70)
    N("dbe", 720, 330, "debug", "errors", w=70)
    W_ = [("in", 0, "sw"), ("sw", 0, "dl"), ("dl", 0, "rad"), ("sw", 1, "ev"), ("sw", 2, "r5"), ("sw", 3, "cmd"),
          ("sw", 4, "al"), ("r5", 0, "pub"), ("r5", 0, "dbg"), ("r5", 1, "lp"), ("rad", 0, "lp"), ("ev", 0, "lp"),
          ("cmd", 0, "lp"), ("al", 0, "lp"), ("http", 0, "err"), ("err", 0, "dbe")]
    for a, o, c in W_:
        b.insert(1, nr_wire(nodes[a]["out"][o], nodes[c]["in"]))
    # lp -> http (goes down-left): draw as curve
    (x1, y1), (x2, y2) = nodes["lp"]["out"][0], nodes["http"]["in"]
    b.insert(1, f'<path d="M{x1},{y1} L{x1+10},{y1} Q{x1+15},{y1} {x1+15},{y1+8} L{x1+15},{y1+34} Q{x1+15},{y1+42} {x1+5},{y1+42} L{x2-25},{y1+42} Q{x2-35},{y1+42} {x2-35},{y1+52} L{x2-35},{y2-8} Q{x2-35},{y2} {x2-25},{y2} L{x2},{y2}" stroke="#999" stroke-width="2.2" fill="none"/>')
    labels = ["/radar$", "/event$", "/vision$", "/cmd$", "/alert$"]
    for i, l in enumerate(labels):
        ox, oy = nodes["sw"]["out"][i]
        b.append(t(ox + 16, oy - 2, l, 6.8, "start", "#8a7a10"))
    b.append(t(560, 375, "The alert published by RULE 5 comes back through “all SolarSense topics” → /alert$ → history.", 7.5, "middle", "#555"))
    return svg(W, H, "".join(b))


# ===================================================================== state machines
def fig_turret_states():
    W, H = 780, 250
    b = [canvas(W, H)]

    def st(x, y, name, sub, c):
        b.append(f'<rect x="{x}" y="{y}" width="150" height="56" rx="28" fill="#fff" stroke="{c}" stroke-width="2"/>')
        b.append(t(x + 75, y + 24, name, 11, "middle", "#10251d", "bold") + t(x + 75, y + 40, sub, 8, "middle", "#4b5a54"))

    st(20, 90, "CALIBRATE", "2 sweeps → ref[angle]", "#607d8b")
    st(250, 90, "PATROL", "sweep 15°→165°, 3° steps", "#2e7d32")
    st(540, 90, "TRACK", "scan ±10° around target", "#c62828")
    b.append(arrow(170, 118, 248, 118, "map ready", size=8))
    b.append(f'<path d="M400,105 C460,60 480,60 538,105" stroke="#37474f" stroke-width="1.6" fill="none" marker-end="url(#ar)"/>')
    b.append(t(470, 58, "deviation confirmed twice AND armed", 8, "middle", "#37474f"))
    b.append(t(470, 70, "→ events detect + lock", 8, "middle", "#1f6fb2"))
    b.append(f'<path d="M540,135 C480,185 460,185 400,135" stroke="#37474f" stroke-width="1.6" fill="none" marker-end="url(#ar)"/>')
    b.append(t(470, 196, "nothing in ±25° for 1.5 s, or d > 250 cm, or disarmed", 8, "middle", "#37474f"))
    b.append(t(470, 208, "→ event lost", 8, "middle", "#1f6fb2"))
    b.append(f'<path d="M690,100 C740,60 740,170 690,135" stroke="#37474f" stroke-width="1.4" fill="none" marker-end="url(#ar)"/>')
    b.append(t(745, 80, "re-centre on closest", 7.5, "end", "#37474f"))
    b.append(t(745, 180, "+ camera dx correction", 7.5, "end", "#37474f"))
    b.append(f'<path d="M290,145 C250,220 120,220 95,148" stroke="#37474f" stroke-width="1.4" fill="none" marker-end="url(#ar)" stroke-dasharray="4 3"/>')
    b.append(t(150, 225, "cmd {recalibrate:true}", 8, "middle", "#7b1fa2"))
    b.append(t(390, 240, "Independent of the state: alert{alarm} → alarmOn (buzzer + blink) until cmd{alarm:off}, disarm or 30 s timeout.", 8, "middle", "#4b5a54"))
    return svg(W, H, "".join(b))


def fig_node_states():
    W, H = 780, 200
    b = [canvas(W, H)]
    for x, n, s, c in ((80, "WATCH", "radar mode 'patrol'", "#2e7d32"), (500, "TRACK", "radar mode 'track'", "#c62828")):
        b.append(f'<rect x="{x}" y="70" width="170" height="56" rx="28" fill="#fff" stroke="{c}" stroke-width="2"/>')
        b.append(t(x + 85, y := 94, n, 11, "middle", "#10251d", "bold") + t(x + 85, 110, s, 8, "middle", "#4b5a54"))
    b.append(f'<path d="M250,85 C330,40 420,40 500,85" stroke="#37474f" stroke-width="1.6" fill="none" marker-end="url(#ar)"/>')
    b.append(t(375, 36, "≥ 3 camera detections < 0.6 s apart AND armed", 8, "middle", "#37474f"))
    b.append(t(375, 48, "→ events detect + lock (angle = 90° − dx·60°)", 8, "middle", "#1f6fb2"))
    b.append(f'<path d="M500,115 C420,165 330,165 250,115" stroke="#37474f" stroke-width="1.6" fill="none" marker-end="url(#ar)"/>')
    b.append(t(375, 172, "no detection for 1.5 s, or disarmed → event lost", 8, "middle", "#37474f"))
    b.append(t(390, 194, "Buttons: GPIO 32 arm/disarm, GPIO 33 / BOOT alarm off · touch GPIO 4 → event tamper (+ alarm if armed)", 8, "middle", "#4b5a54"))
    return svg(W, H, "".join(b))


# ===================================================================== vision threads
def fig_vision():
    W, H = 780, 300
    b = [canvas(W, H)]
    b.append(box(14, 20, 150, 52, "capture_loop", ["reads the camera", "→ ST.frame (newest)"], "#c2364a"))
    b.append(box(14, 100, 150, 52, "phone_sensors_loop", ["/sensors.json 1×/s", "→ vision {phone:{…}}"], "#c2364a"))
    b.append(box(214, 20, 170, 52, "detect_loop", ["YOLOv8n 10×/s (3×/s busy)", "→ ST.best, boxes, dx"], "#c2364a"))
    b.append(box(434, 20, 160, 52, "render_jpeg", ["frame + boxes + crosshair", "→ /video MJPEG ~12 fps"], "#7b1fa2"))
    b.append(box(214, 120, 170, 66, "MQTT thread (paho)", ["on_message: radar → ST.mode", "event lock → identify()", "alert alarm → Telegram"], "#2e7d32"))
    b.append(box(434, 120, 160, 66, "identify() per lock", ["snapshot → stage 2 light", "faces / EfficientNet", "→ vision {desc, known}"], "#ef6c00"))
    b.append(box(624, 120, 140, 66, "send_telegram()", ["sendPhoto + caption", "to TELEGRAM_CHAT_IDS"], "#7b1fa2"))
    b.append(box(214, 220, 380, 56, "Flask web server :5000 (login DASH_USER / DASH_PASS)",
                 ["/  dashboard files · /api/config (broker WS + app password) · /api/history (InfluxDB)",
                  "/video (MJPEG) · /snapshot/<name>"], "#7b1fa2"))
    b.append(arrow(164, 46, 212, 46))
    b.append(arrow(384, 46, 432, 46))
    b.append(arrow(299, 72, 299, 118, "dx stream", lx=330, ly=100, size=7.5))
    b.append(arrow(384, 153, 432, 153))
    b.append(arrow(594, 153, 622, 153))
    b.append(arrow(514, 72, 514, 118, "", dash=True))
    b.append(t(600, 100, "ST = shared State object", 8, "middle", "#4b5a54"))
    b.append(t(600, 111, "protected by ST.lock", 8, "middle", "#4b5a54"))
    return svg(W, H, "".join(b))


def fig_dashboard():
    W, H = 780, 210
    b = [canvas(W, H)]
    b.append(box(20, 60, 170, 70, "Browser (PC / phone)", ["index.html + app.js", "mqtt.min.js (MQTT in JS)"], "#7b1fa2"))
    b.append(box(300, 20, 190, 60, "Flask :5000", ["page, /api/config", "/api/history, /video"], "#c2364a"))
    b.append(box(300, 120, 190, 60, "Mosquitto :9001", ["MQTT over WebSocket", "user app (ACL: cmd only)"], "#2e7d32"))
    b.append(box(590, 20, 170, 60, "InfluxDB :8086", ["Flux query, last 24 h"], "#ef6c00"))
    b.append(box(590, 120, 170, 60, "ESP32 / Node-RED", ["get the cmd messages"], "#1f6fb2"))
    b.append(arrow(190, 80, 298, 50, "HTTP (login)", size=7.5))
    b.append(arrow(190, 112, 298, 145, "", ))
    b.append(arrow(298, 160, 190, 124, "", ))
    b.append(t(200, 170, "WebSocket: SUBSCRIBE solarsense/#,", 7.5, "start", "#37474f"))
    b.append(t(200, 181, "PUBLISH cmd · messages pushed back", 7.5, "start", "#37474f"))
    b.append(arrow(490, 50, 588, 50, "/api/history", size=7.5))
    b.append(arrow(490, 150, 588, 150, "cmd", size=7.5))
    return svg(W, H, "".join(b))


def fig_tls():
    W, H = 780, 150
    b = [canvas(W, H)]
    b.append(box(20, 40, 170, 70, "ESP32", ["has ca.crt (in secrets.h)", "MQTT_USE_TLS 1"], "#1f6fb2"))
    b.append(box(590, 40, 170, 70, "Mosquitto :8883", ["server.crt (CN/SAN = PC IP)", "server.key (secret)"], "#2e7d32"))
    b.append(arrow(190, 55, 588, 55, "1. ClientHello", size=7.5))
    b.append(arrow(588, 72, 190, 72, "2. server.crt (signed by our CA)", size=7.5))
    b.append(t(390, 98, "3. ESP32 checks the signature with ca.crt + that the IP matches → encrypted channel", 7.8, "middle", "#1b2b25"))
    b.append(arrow(190, 112, 588, 112, "4. MQTT CONNECT user=esp32 password=…  (inside the encryption)", size=7.5))
    b.append(t(390, 140, "make_certs.sh: our own CA (kept) signs a server certificate for the current PC IP (re-issued when the IP changes).", 7.8, "middle", "#4b5a54"))
    return svg(W, H, "".join(b))
