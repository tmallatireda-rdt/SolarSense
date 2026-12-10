#!/usr/bin/env python3
"""HTML page: wire ONLY the HC-SR04 + passive buzzer, ESP8266 plugged INTO the breadboard (drawing code from build_wiring_full.py), and run
firmware/sensor_buzzer_test.   python3 docs/wiring_src/build_sensor_buzzer.py  -> docs/sensor_buzzer_test.html"""
import html as H
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "build_wiring_full.py").read_text(encoding="utf-8").split("\nbreadboard()\n")[0]
src = src.replace('USED = {("B", 15), ("B", 14), ("B", 13), ("B", 9), ("B", 8), ("B", 7), ("B", 6), ("B", 5), ("T", 6), ("T", 1)}',
                  'USED = {("B", 15), ("B", 9), ("B", 7), ("B", 5), ("T", 1)}')
g = {"__file__": str(HERE / "build_wiring_full.py")}
src = "\n".join(l for l in src.splitlines() if "bottom − rail (blue line" not in l)
exec(src, g)
A, cx, ROW, RAIL, P, wire, resistor, items = g["A"], g["cx"], g["ROW"], g["RAIL"], g["P"], g["wire"], g["resistor"], g["items"]
BX, BY, BANDS = g["BX"], g["BY"], g["BANDS"]
g["breadboard"]()
g["board"]()
C = {"G": "#222", "GND": "#222", "VCC": "#e0457b", "TRIG": "#13a3a3", "ECHO": "#5b6bd6", "D8": "#e8762b", "R": "#8a5cc7"}

# 1. ground link j9 -> bottom − rail (male–male)
wire([(cx(9), ROW["j"]), (cx(9), ROW["j"] + 7), (cx(9) + P / 2, ROW["j"] + 14), (cx(9) + P / 2, RAIL["bot-"] - 7), (cx(10), RAIL["bot-"])], C["G"])

# 2. ECHO protection: 1 kΩ from j7 (D6) into the bottom RED + rail (col. 8) – that rail is only a joining strip here
x1, y1, x2, y2 = cx(7), ROW["j"], cx(8), RAIL["bot+"]
A(f'<path d="M{x1} {y1} L{x1} {y1 + 6} L{x2} {y2 - 6} L{x2} {y2}" fill="none" stroke="#8d8d8d" stroke-width="2"/>')
mx, my = (x1 + x2) / 2, (y1 + y2) / 2
A(f'<rect x="{mx - 5}" y="{my - 11}" width="10" height="22" rx="4.5" fill="#d9c08c" stroke="#a98d55" transform="rotate(-28 {mx} {my})"/>')
for i, bc in enumerate(BANDS["1k"]):
    A(f'<rect x="{mx - 5}" y="{my - 8 + i * 4.4}" width="10" height="2.2" fill="{bc}" transform="rotate(-28 {mx} {my})"/>')
for x, y in ((x1, y1), (x2, y2)):
    A(f'<circle cx="{x}" cy="{y}" r="2.4" fill="#777"/>')
A(f'<text x="{cx(6.4)}" y="{RAIL["bot+"] - 9}" class="tiny" text-anchor="end">1 kΩ</text>')

# 3. buzzer: D8 (j5) -> f42 (male–male), 100 Ω g42–g45, buzzer + j45, − into the blue rail under column 46
LD8 = RAIL["bot-"] + 22
wire([(cx(5), ROW["j"]), (cx(5), LD8), (cx(41.5), LD8), (cx(41.5), ROW["f"] - 8), (cx(42), ROW["f"] - 8), (cx(42), ROW["f"])], C["D8"])
resistor(42, 45, "g", BANDS["100"])
A(f'<text x="{cx(43.5)}" y="{ROW["h"] + 4}" class="tiny" text-anchor="middle">100 Ω</text>')
xa, xc = cx(45), cx(46)
m = (xa + xc) / 2
A(f'<path d="M{xa} {ROW["j"]} L{xa} {ROW["i"]}" stroke="#8d8d8d" stroke-width="2"/>')
A(f'<path d="M{xc} {ROW["i"]} L{xc} {ROW["j"] + 7} L{xc + P / 2} {ROW["j"] + 14} L{xc + P / 2} {RAIL["bot-"] - 7} L{xc} {RAIL["bot-"]}" fill="none" stroke="#8d8d8d" stroke-width="2"/>')
A(f'<circle cx="{m}" cy="{ROW["h"] - 2}" r="15" fill="#1b1b1b" stroke="#000" stroke-width="1.5"/>')
A(f'<circle cx="{m}" cy="{ROW["h"] - 2}" r="3" fill="#555"/>')
A(f'<text x="{m - 9}" y="{ROW["h"] - 8}" class="pin" fill="#fff">+</text>')
for x, y in ((xa, ROW["j"]), (xc, RAIL["bot-"])):
    A(f'<circle cx="{x}" cy="{y}" r="2.4" fill="#777"/>')
A(f'<text x="{xa - 4}" y="{ROW["j"] + 11}" class="leg" text-anchor="end">+</text>')
A(f'<text x="{xc - 5}" y="{RAIL["bot-"] - 5}" class="leg" text-anchor="end">−</text>')
A(f'<text x="{m}" y="{ROW["a"] + 14}" class="cl" text-anchor="middle" fill="#a8521a">BUZZER</text>')
A(f'<text x="{m}" y="{ROW["a"] + 27}" class="cl2" text-anchor="middle">D8 · passive</text>')

# 4. HC-SR04 off the breadboard, 4 female–male wires: VCC a1 (VIN) · TRIG j15 (D0) · ECHO red + rail (col. 20) · GND blue − rail (col. 23)
sx = cx(19)
top = BY - 118
A(f'<rect x="{sx - 50}" y="{top}" width="100" height="58" rx="3" fill="#1f5fa8" stroke="#123c6b" stroke-width="1.5"/>')
for dx in (-25, 25):
    A(f'<circle cx="{sx + dx}" cy="{top + 24}" r="18" fill="#c7ccd1" stroke="#7d848b" stroke-width="2"/>')
    A(f'<circle cx="{sx + dx}" cy="{top + 24}" r="12.5" fill="#3b3f44"/>')
A(f'<text x="{sx + 58}" y="{top + 18}" class="cl" fill="#123c6b">HC-SR04 – NOT in the breadboard</text>')
A(f'<text x="{sx + 58}" y="{top + 30}" class="cl2">female end of each wire on a sensor pin</text>')
PX = [sx - 27 + 18 * i for i in range(4)]
for i, (t, c) in enumerate((("VCC → a1 (VIN)", C["VCC"]), ("TRIG → j15 (D0)", C["TRIG"]), ("ECHO → red + rail", C["ECHO"]), ("GND → blue − rail", C["G"]))):
    A(f'<text x="{sx + 58 + (i % 2) * 105}" y="{top + 45 + (i // 2) * 12}" class="wl" fill="{c}">{t}</text>')
for x, n in zip(PX, ("VCC", "TRIG", "ECHO", "GND")):
    A(f'<text x="{x}" y="{top + 51}" class="spin" text-anchor="middle">{n}</text>')
    A(f'<rect x="{x - 1.5}" y="{top + 58}" width="3" height="6" fill="#c9a227"/>')
yp = top + 68
wire([(PX[0], yp), (PX[0], BY - 30), (cx(1), BY - 30), (cx(1), ROW["a"])], C["VCC"])
wire([(PX[1], yp), (PX[1], BY - 20), (cx(16.5), BY - 20), (cx(16.5), ROW["j"] + 10), (cx(15), ROW["j"] + 10), (cx(15), ROW["j"])], C["TRIG"])
wire([(PX[2], yp), (PX[2], BY - 30), (cx(20), BY - 30), (cx(20), RAIL["bot+"])], C["ECHO"])
wire([(PX[3], yp), (PX[3], BY - 20), (cx(23), BY - 20), (cx(23), RAIL["bot-"])], C["G"])
for x, n in zip(PX, ("VCC", "TRIG", "ECHO", "GND")):
    A(f'<rect x="{x - 4.5}" y="{yp - 4.5}" width="9" height="9" rx="1.5" fill="#111" stroke="{C[n]}" stroke-width="1.6"/>')

DEFS = ""
VB = (BX - 40, BY - 126, cx(50.5) - (BX - 40), RAIL["bot-"] + 40 - (BY - 126))
x, y, w, h = VB
svg = (f'<svg viewBox="{x} {y} {w} {h}" xmlns="http://www.w3.org/2000/svg">' + "".join(el for s, el in items) + "</svg>")
code = (HERE.parent.parent / "firmware/sensor_buzzer_test/sensor_buzzer_test.ino").read_text(encoding="utf-8")

ROWS = [
    ("ESP8266", "in the breadboard", "rows b + i, columns 1–15, USB left, D pins near you", "#1f2a36"),
    ("Male–male wire", "j9 → blue − rail (col. 10)", "G = ground link", "#222"),
    ("1 kΩ resistor", "j7 (D6) → red + rail (col. 8)", "protects D6 from 5 V", "#a98d55"),
    ("HC-SR04 VCC", "a1", "pin VIN = 5 V", "#e0457b"),
    ("HC-SR04 TRIG", "j15", "pin D0", "#13a3a3"),
    ("HC-SR04 ECHO", "red + rail (col. 20)", "meets the 1 kΩ there", "#5b6bd6"),
    ("HC-SR04 GND", "blue − rail (col. 23)", "", "#222"),
    ("Male–male wire", "j5 (D8) → f42", "", "#e8762b"),
    ("100 Ω resistor", "g42 → g45", "1 kΩ also works, quieter", "#a98d55"),
    ("Buzzer + leg", "j45", "", "#e8762b"),
    ("Buzzer other leg", "blue − rail (col. 46)", "", "#222"),
]
rows = "".join(f'<tr><td><span class="dot" style="background:{c}"></span><b>{a}</b></td><td><b>{b}</b></td><td>{n}</td></tr>'
               for a, b, n, c in ROWS)

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SolarSense – HC-SR04 + buzzer test</title>
<style>
:root {{ --ink:#1d2733; --mut:#5a6673; --line:#e3e6ea; --acc:#2f6fd6; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font:15px/1.5 "DejaVu Sans",system-ui,sans-serif; color:var(--ink); background:#f6f7f9; }}
main {{ max-width:1100px; margin:0 auto; padding:24px 20px 60px; }}
header {{ display:flex; gap:14px; align-items:center; border-bottom:2px solid #1f2a36; padding-bottom:10px; }}
header img {{ height:48px; }}
h1 {{ font-size:24px; margin:0; }} h2 {{ font-size:18px; margin:28px 0 8px; }}
header p {{ margin:2px 0 0; color:var(--mut); }}
.card {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; margin-top:14px; }}
.draw svg {{ width:100%; height:auto; display:block; }}
.draw {{ background:#fbfbfb radial-gradient(#d7dbe0 1px,transparent 1px) 0 0/14px 14px; }}
.grid {{ display:grid; grid-template-columns:1.2fr 1fr; gap:18px; }}
@media (max-width:800px) {{ .grid {{ grid-template-columns:1fr; }} }}
table {{ border-collapse:collapse; width:100%; font-size:14px; }}
td,th {{ padding:6px 8px; border-bottom:1px solid var(--line); text-align:left; }}
th {{ background:#1f2a36; color:#fff; font-weight:normal; }}
.dot {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:7px; vertical-align:middle; }}
ol li, ul li {{ margin-bottom:6px; }}
.tip {{ background:#eef5ff; border-left:4px solid var(--acc); padding:10px 12px; border-radius:4px; }}
.warn {{ background:#fff1ef; border-left:4px solid #d63a2f; padding:10px 12px; border-radius:4px; margin-top:10px; }}
pre {{ background:#1f2a36; color:#e6edf3; padding:14px; border-radius:8px; overflow:auto; font-size:12.5px; line-height:1.45; }}
code {{ background:#eef1f4; padding:1px 5px; border-radius:4px; }}
.h {{ fill:#4b4b4b; }} .lab {{ font-size:8.5px; fill:#8b8576; }} .rl {{ font-size:12px; font-weight:bold; }}
.pin {{ font-size:6.6px; fill:#d5dde6; font-family:"DejaVu Sans Mono",monospace; }} .pin.used {{ fill:#ffe27a; font-weight:bold; }}
.chip {{ font-size:11px; font-weight:bold; fill:#39414a; }} .chip2 {{ font-size:7.5px; fill:#4f5862; }}
.title-b {{ font-size:10px; fill:#fff; font-weight:bold; }}
.wl,.cl,.cl2,.leg,.tiny {{ paint-order:stroke; stroke:#f7f5ee; stroke-width:3px; stroke-linejoin:round; }}
.wl {{ font-size:10px; font-weight:bold; }} .cl {{ font-size:9.5px; font-weight:bold; }} .cl2 {{ font-size:7.5px; fill:#5a6673; }}
.leg {{ font-size:9px; font-weight:bold; fill:#333; }} .tiny {{ font-size:7.5px; fill:#6b6457; }}
.spin {{ font-size:6.2px; fill:#fff; font-weight:bold; font-family:"DejaVu Sans Mono",monospace; }}
</style></head><body><main>
<header><img src="../dashboard/solarsense_shield_radar_logo.png" alt=""><div>
<h1>HC-SR04 + buzzer test</h1>
<p>Only the ultrasonic sensor and the passive buzzer · ESP8266 plugged into the breadboard · 4 female–male wires (sensor) · 2 male–male wires · 2 resistors</p></div></header>

<div class="card draw">{svg}</div>

<div class="grid">
<div><h2>Wiring (USB unplugged)</h2>
<table><tr><th>From</th><th>To hole</th><th>Note</th></tr>{rows}</table>
<div class="warn"><b>VCC goes to VIN</b> (a1, 5 V), not 3V3: on 3.3 V the HC-SR04 stays silent. Never put ECHO in j7 directly – always through the 1 kΩ. The <b>red + rail</b> is used only to join ECHO and the 1 kΩ: put nothing else in it.</div>
</div>
<div><h2>What should happen</h2>
<ol>
<li><b>Plug in the USB.</b> The buzzer plays <b>two tones</b> (low, high). No sound → the buzzer wiring is wrong (see below).</li>
<li><b>Move your hand toward the sensor's “eyes”.</b> Closer than <b>40 cm</b>: beep… beep… getting <b>faster</b> as you come closer.</li>
<li>Closer than <b>8 cm</b>: one <b>continuous</b> tone. The small blue LED on the board lights while something is near.</li>
<li>Take your hand away: silence.</li>
</ol>
<div class="tip">Board pins: the free hole in row <b>j</b> under a pin is that pin (j15 = D0, j9 = G, j7 = D6, j5 = D8); on top, <b>a1</b> = VIN.</div>
<h2>Nothing happens?</h2>
<ul>
<li><b>No start-up tones:</b> buzzer + leg in <b>j45</b>, other leg in the <b>blue</b> rail, D8 wire from <b>j5</b> to <b>f42</b>, ground link j9 → blue rail. A buzzer with <b>3 pins</b>: S → j45, − → blue rail, middle → a 3V3 pin.</li>
<li><b>Tones OK but no beeping near the sensor:</b> check VCC ↔ VIN, GND in the blue rail, the G wire, and that TRIG/ECHO are not swapped (read the sensor's labels).</li>
<li>Serial Monitor at <code>115200</code> shows the distance 5×/s, or <code>no echo</code>.</li>
</ul></div>
</div>

<h2>The test program</h2>
<p><code>firmware/sensor_buzzer_test/sensor_buzzer_test.ino</code> – board “NodeMCU 1.0 (ESP-12E Module)”.</p>
<pre>{H.escape(code)}</pre>
</main></body></html>"""
(HERE.parent / "sensor_buzzer_test.html").write_text(page, encoding="utf-8")
print("wrote", HERE.parent / "sensor_buzzer_test.html")
