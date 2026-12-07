#!/usr/bin/env python3
"""Builds docs/wiring_src/wiring.html: Wokwi-style wiring of the SolarSense station on an
ESP8266 NodeMCU (3 LEDs + 220 ohm resistors + ARM button + optional buzzer).
Then:  google-chrome --headless --print-to-pdf=... wiring.html
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = 18                      # breadboard hole pitch (px)
BX, BY = 380, 100           # breadboard top-left
COL0 = BX + 40              # x of column 1
ROW = {r: BY + 70 + i * P for i, r in enumerate("abcde")}
ROW.update({r: BY + 70 + (5 + 2 + i) * P - 0 for i, r in enumerate("fghij")})
RAIL = {"top+": BY + 18, "top-": BY + 36, "bot-": ROW["j"] + 34, "bot+": ROW["j"] + 52}
BW, BH = 600, RAIL["bot+"] + 18 - BY


def cx(c):  # x of breadboard column c (1..30)
    return COL0 + (c - 1) * P


# NodeMCU v1.0 pinout, top (antenna) to bottom (USB)
LEFT = ["A0", "RSV", "RSV", "SD3", "SD2", "SD1", "CMD", "SD0", "CLK", "GND", "3V3", "EN", "RST", "GND", "VIN"]
RIGHT = ["D0", "D1", "D2", "D3", "D4", "3V3", "GND", "D5", "D6", "D7", "D8", "RX", "TX", "GND", "3V3"]
NX, NY, NW, NH = 70, 105, 190, 470
PIN0, PP = 150, 26
LPX, RPX = NX + 14, NX + NW - 14
USED = {"D1": "#2e9e44", "D2": "#e0b100", "D5": "#d63a2f", "D7": "#2f6fd6", "D6": "#8a5cc7", "GND": "#222"}


def pin_y(name, side=RIGHT, nth=0):
    idx = [i for i, n in enumerate(side) if n == name][nth]
    return PIN0 + idx * PP


out = []
A = out.append

# ---------------------------------------------------------------- breadboard
A(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="6" fill="#f2efe6" stroke="#d8d2c0"/>')
A(f'<rect x="{BX}" y="{ROW["e"] + 9}" width="{BW}" height="{ROW["f"] - ROW["e"] - 18}" fill="#e6e1d3"/>')
for key, color in (("top+", "#d63a2f"), ("top-", "#2f6fd6"), ("bot-", "#2f6fd6"), ("bot+", "#d63a2f")):
    y = RAIL[key]
    off = -10 if key in ("top+", "bot-") else 10
    if key == "top+":
        off = -10
    elif key == "top-":
        off = 10
    elif key == "bot-":
        off = -10
    else:
        off = 10
    A(f'<line x1="{BX + 12}" y1="{y + off}" x2="{BX + BW - 12}" y2="{y + off}" stroke="{color}" stroke-width="1.6"/>')
    A(f'<text x="{BX + 8}" y="{y + 4}" class="rl" fill="{color}">{"+" if "+" in key else "−"}</text>')
    A(f'<text x="{BX + BW - 16}" y="{y + 4}" class="rl" fill="{color}">{"+" if "+" in key else "−"}</text>')
    for c in range(1, 32):
        if c % 6 == 0:
            continue
        A(f'<rect x="{cx(c) - 3}" y="{y - 3}" width="6" height="6" rx="1" class="h"/>')
for r, y in ROW.items():
    A(f'<text x="{COL0 - 22}" y="{y + 4}" class="lab">{r}</text>')
    A(f'<text x="{cx(30) + 16}" y="{y + 4}" class="lab">{r}</text>')
    for c in range(1, 31):
        A(f'<rect x="{cx(c) - 3}" y="{y - 3}" width="6" height="6" rx="1" class="h"/>')
for c in (1, 5, 10, 15, 20, 25, 30):
    A(f'<text x="{cx(c)}" y="{ROW["a"] - 12}" class="lab" text-anchor="middle">{c}</text>')
    A(f'<text x="{cx(c)}" y="{ROW["j"] + 18}" class="lab" text-anchor="middle">{c}</text>')

# ---------------------------------------------------------------- NodeMCU
A(f'<rect x="{NX}" y="{NY}" width="{NW}" height="{NH}" rx="8" fill="#1f2a36" stroke="#0e151d" stroke-width="2"/>')
# ESP-12 module with shield and antenna
A(f'<rect x="{NX + 38}" y="{NY + 10}" width="{NW - 76}" height="168" rx="3" fill="#20262c"/>')
A(f'<path d="M{NX + 48} {NY + 18} h{NW - 96} M{NX + 48} {NY + 18} v22 h14 v-14 h14 v14 h14 v-14 h14 v14 h14 v-14 h14 v14 h{NW - 96 - 84}" '
  f'fill="none" stroke="#c9a227" stroke-width="2.4"/>')
A(f'<rect x="{NX + 46}" y="{NY + 56}" width="{NW - 92}" height="112" rx="3" fill="#c7ccd1" stroke="#9aa1a8"/>')
A(f'<text x="{NX + NW / 2}" y="{NY + 104}" class="chip" text-anchor="middle">ESP8266</text>')
A(f'<text x="{NX + NW / 2}" y="{NY + 122}" class="chip2" text-anchor="middle">ESP-12E</text>')
A(f'<text x="{NX + NW / 2}" y="{NY + 140}" class="chip2" text-anchor="middle">Wi-Fi 2.4 GHz</text>')
# CP2102, buttons, USB
A(f'<rect x="{NX + 80}" y="{NY + 330}" width="30" height="30" rx="2" fill="#111"/>')
A(f'<text x="{NX + 95}" y="{NY + 372}" class="pin" text-anchor="middle" fill="#9bb">CP2102</text>')
for bx, lbl in ((NX + 48, "RST"), (NX + NW - 70, "FLASH")):
    A(f'<rect x="{bx}" y="{NY + 395}" width="22" height="22" rx="2" fill="#c7ccd1" stroke="#888"/>')
    A(f'<circle cx="{bx + 11}" cy="{NY + 406}" r="6" fill="#333"/>')
    A(f'<text x="{bx + 11}" y="{NY + 430}" class="pin" text-anchor="middle">{lbl}</text>')
A(f'<rect x="{NX + NW / 2 - 22}" y="{NY + NH - 22}" width="44" height="30" rx="3" fill="#b9bec4" stroke="#7d848b"/>')
A(f'<text x="{NX + NW / 2}" y="{NY + NH + 26}" class="lab" text-anchor="middle">micro-USB → PC</text>')
A(f'<circle cx="{NX + NW / 2 + 40}" cy="{NY + 30}" r="4" fill="#3c7bd6"/>')
A(f'<text x="{NX + NW / 2 + 40}" y="{NY + 48}" class="pin" text-anchor="middle" fill="#9bb">LED D4</text>')
A(f'<text x="{NX + NW / 2}" y="{NY + 300}" class="title-b" text-anchor="middle">NodeMCU v1.0</text>')
for side, px, anchor, dx in ((LEFT, LPX, "start", 10), (RIGHT, RPX, "end", -10)):
    for i, name in enumerate(side):
        y = PIN0 + i * PP
        used = side is RIGHT and name in USED and (name != "GND" or i == 6)
        A(f'<rect x="{px - 6}" y="{y - 6}" width="12" height="12" rx="1" fill="{"#e8c04a" if used else "#b89a3a"}" stroke="#6b5a1f"/>')
        A(f'<circle cx="{px}" cy="{y}" r="2.6" fill="#3a2f10"/>')
        A(f'<text x="{px + dx}" y="{y + 3.5}" class="pin{" used" if used else ""}" text-anchor="{anchor}">{name}</text>')


# ---------------------------------------------------------------- wires
def wire(points, color, label=None, lx=None, ly=None):
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    A(f'<path d="{d}" fill="none" stroke="#00000040" stroke-width="5.5" stroke-linejoin="round" stroke-linecap="round" transform="translate(1,1.5)"/>')
    A(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
    for x, y in (points[0], points[-1]):
        A(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{color}" stroke="#fff" stroke-width="1"/>')
    if label:
        A(f'<text x="{lx}" y="{ly}" class="wl" fill="{color}">{label}</text>')


gap = [(ROW["e"] + ROW["f"]) / 2 - 8, (ROW["e"] + ROW["f"]) / 2, (ROW["e"] + ROW["f"]) / 2 + 8]
LEDS = [("D1", 2, "#2fbf4f", "#178a31", "GREEN", "armed", 330),
        ("D2", 8, "#ffd21f", "#c29a00", "YELLOW", "presence", 315),
        ("D5", 14, "#ff4436", "#b5231a", "RED", "alarm", 345)]
lane_y = {"D1": gap[0], "D2": gap[1], "D5": gap[2]}

# GND: NodeMCU GND -> bottom − rail, and top − rail <-> bottom − rail jumper
gy = pin_y("GND")
wire([(RPX, gy), (372, gy), (372, RAIL["bot-"]), (cx(1), RAIL["bot-"])], USED["GND"], "GND", 300, gy - 7)
wire([(cx(31), RAIL["top-"]), (cx(31) + 22, RAIL["top-"]), (cx(31) + 22, RAIL["bot-"]), (cx(31), RAIL["bot-"])], "#222")

for pin, c, col, dark, name, role, lane_x in LEDS:
    y = pin_y(pin)
    wire([(RPX, y), (lane_x, y), (lane_x, lane_y[pin]), (cx(c), lane_y[pin]), (cx(c), ROW["f"])], USED[pin])

# D7 -> button (bottom half, column 22), route below the breadboard
d7 = pin_y("D7")
low = BY + BH + 26
wire([(RPX, d7), (358, d7), (358, low), (cx(22), low), (cx(22), ROW["j"])], USED["D7"], "D7", 298, d7 - 7)
# button diagonal leg (e24) -> top − rail
wire([(cx(24), ROW["a"]), (cx(24), RAIL["top-"])], "#222")
# optional buzzer on D6 (dashed)
d6 = pin_y("D6")
A(f'<path d="M{RPX} {d6} L 300 {d6}" stroke="{USED["D6"]}" stroke-width="3" stroke-dasharray="5 4" fill="none"/>')
A(f'<text x="306" y="{d6 + 4}" class="wl" fill="{USED["D6"]}">buzzer + (optional)</text>')

for pin, c, col, dark, name, role, lane_x in LEDS:
    y = pin_y(pin)
    A(f'<text x="{RPX + 12}" y="{y - 6}" class="wl" fill="{USED[pin]}">{pin}</text>')

# ---------------------------------------------------------------- resistors, LEDs
def resistor(c1, c2, row):
    x1, x2, y = cx(c1), cx(c2), ROW[row]
    A(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#9a9a9a" stroke-width="2.2"/>')
    m = (x1 + x2) / 2
    A(f'<rect x="{m - 17}" y="{y - 6}" width="34" height="12" rx="5" fill="#d9c08c" stroke="#a98d55"/>')
    for i, bc in enumerate(("#d02a1e", "#d02a1e", "#7a4a1e", "#c9a227")):
        A(f'<rect x="{m - 11 + i * 6 + (3 if i == 3 else 0)}" y="{y - 6}" width="3.2" height="12" fill="{bc}"/>')
    for x in (x1, x2):
        A(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#777"/>')


def led(ca, cc, row, col, dark):
    xa, xc, y = cx(ca), cx(cc), ROW[row]
    m = (xa + xc) / 2
    top = ROW["f"] - 8
    A(f'<path d="M{xa} {y} L{xa} {top + 30}" stroke="#9a9a9a" stroke-width="2.2"/>')
    A(f'<path d="M{xc} {y} L{xc} {top + 30}" stroke="#9a9a9a" stroke-width="2.2"/>')
    A(f'<path d="M{m - 15} {top + 32} L{m - 15} {top + 12} A15 15 0 0 1 {m + 15} {top + 12} L{m + 15} {top + 32} Z" fill="{col}" stroke="{dark}" stroke-width="1.5"/>')
    A(f'<rect x="{m - 18}" y="{top + 30}" width="36" height="5" rx="1.5" fill="{dark}"/>')
    A(f'<ellipse cx="{m - 6}" cy="{top + 12}" rx="4" ry="7" fill="#ffffff80"/>')
    for x in (xa, xc):
        A(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#777"/>')
    A(f'<text x="{xa}" y="{y + 15}" class="leg" text-anchor="middle">A+</text>')
    A(f'<text x="{xc}" y="{y + 15}" class="leg" text-anchor="middle">C−</text>')


for pin, c, col, dark, name, role, lane_x in LEDS:
    resistor(c, c + 3, "j")
    led(c + 3, c + 4, "i", col, dark)
    wire([(cx(c + 4), ROW["j"]), (cx(c + 4), RAIL["bot-"])], "#222")
    A(f'<text x="{cx(c + 2)}" y="{ROW["a"] + 20}" class="cl" text-anchor="middle" fill="{dark}">{name}</text>')
    A(f'<text x="{cx(c + 2)}" y="{ROW["a"] + 36}" class="cl2" text-anchor="middle">{pin} · {role}</text>')
    A(f'<text x="{cx(c + 1.5)}" y="{ROW["j"] - 10}" class="leg" text-anchor="middle">220 Ω</text>')

# button across the gap, legs e22 e24 f22 f24
bx1, bx2 = cx(22), cx(24)
A(f'<rect x="{bx1 - 6}" y="{ROW["e"] - 4}" width="{bx2 - bx1 + 12}" height="{ROW["f"] - ROW["e"] + 8}" rx="3" fill="#2b2f33" stroke="#111"/>')
A(f'<circle cx="{(bx1 + bx2) / 2}" cy="{(ROW["e"] + ROW["f"]) / 2}" r="11" fill="#2f6fd6" stroke="#1d4d9e" stroke-width="2"/>')
for x in (bx1, bx2):
    for y in (ROW["e"], ROW["f"]):
        A(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#999"/>')
A(f'<text x="{cx(25) + 8}" y="{(ROW["e"] + ROW["f"]) / 2 - 2}" class="cl" fill="#1d4d9e">ARM button</text>')
A(f'<text x="{cx(25) + 8}" y="{(ROW["e"] + ROW["f"]) / 2 + 11}" class="cl2">D7 → j22 · a24 → − rail</text>')

svg = (f'<svg viewBox="40 60 1000 600" xmlns="http://www.w3.org/2000/svg">' + "".join(out) + "</svg>")

ROWS = [
    ("#2e9e44", "Green LED “ARMED”", "D1 (GPIO5)", "D1 → f2 · resistor j2–j5 · LED A+ i5, C− i6 · j6 → − rail"),
    ("#e0b100", "Yellow LED “PRESENCE”", "D2 (GPIO4)", "D2 → f8 · resistor j8–j11 · LED A+ i11, C− i12 · j12 → − rail"),
    ("#d63a2f", "Red LED “ALARM”", "D5 (GPIO14)", "D5 → f14 · resistor j14–j17 · LED A+ i17, C− i18 · j18 → − rail"),
    ("#2f6fd6", "ARM button", "D7 (GPIO13)", "button across the gap (e22 e24 f22 f24) · D7 → j22 · a24 → top − rail"),
    ("#222", "GND", "G", "G → bottom − rail · jumper top − rail ↔ bottom − rail"),
    ("#8a5cc7", "Buzzer (optional)", "D6 (GPIO12)", "buzzer + → D6, buzzer − → − rail"),
    ("#777", "ALARM OFF", "FLASH button", "already on the board – nothing to wire"),
]
table = "".join(
    f'<tr><td><span class="sw" style="background:{c}"></span>{a}</td><td><b>{b}</b></td><td>{d}</td></tr>'
    for c, a, b, d in ROWS)

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>SolarSense – ESP8266 wiring</title>
<style>
@page {{ size: A4 landscape; margin: 10mm 12mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "DejaVu Sans", Arial, sans-serif; color: #1d2733; margin: 0; }}
.page {{ height: 188mm; page-break-after: always; position: relative; }}
.page:last-child {{ page-break-after: auto; }}
header {{ display: flex; align-items: center; gap: 12px; border-bottom: 2px solid #1f2a36; padding-bottom: 6px; }}
header img {{ height: 44px; }}
header h1 {{ font-size: 20px; margin: 0; }}
header p {{ margin: 2px 0 0; font-size: 11px; color: #5a6673; }}
.canvas {{ margin-top: 8px; background: #fbfbfb; background-image: radial-gradient(#d7dbe0 1px, transparent 1px);
          background-size: 14px 14px; border: 1px solid #dde1e6; border-radius: 6px; }}
.canvas svg {{ width: 100%; height: 160mm; display: block; }}
.h {{ fill: #4b4b4b; }}
.lab {{ font-size: 9px; fill: #8b8576; }}
.rl {{ font-size: 13px; font-weight: bold; }}
.pin {{ font-size: 8.5px; fill: #d5dde6; font-family: "DejaVu Sans Mono", monospace; }}
.pin.used {{ fill: #ffe27a; font-weight: bold; }}
.chip {{ font-size: 15px; font-weight: bold; fill: #39414a; }}
.chip2 {{ font-size: 10px; fill: #4f5862; }}
.title-b {{ font-size: 12px; fill: #fff; font-weight: bold; }}
.wl, .cl, .cl2, .leg {{ paint-order: stroke; stroke: #f7f5ee; stroke-width: 3px; stroke-linejoin: round; }}
.wl {{ font-size: 11px; font-weight: bold; }}
.cl {{ font-size: 11px; font-weight: bold; }}
.cl2 {{ font-size: 9px; fill: #5a6673; }}
.leg {{ font-size: 7.5px; fill: #555; }}
h2 {{ font-size: 15px; margin: 12px 0 6px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 11.5px; }}
td, th {{ border-bottom: 1px solid #e3e6ea; padding: 6px 8px; text-align: left; vertical-align: top; }}
th {{ background: #1f2a36; color: #fff; font-weight: normal; }}
.sw {{ display: inline-block; width: 12px; height: 12px; border-radius: 2px; margin-right: 7px; vertical-align: -1px; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
ul {{ margin: 4px 0; padding-left: 18px; font-size: 11.5px; line-height: 1.55; }}
.warn {{ background: #fff1ef; border-left: 4px solid #d63a2f; padding: 8px 12px; font-size: 11.5px; margin-top: 10px; }}
.foot {{ position: absolute; bottom: 0; right: 0; font-size: 9px; color: #8a949e; }}
</style></head><body>
<div class="page">
  <header><img src="../../dashboard/solarsense_shield_radar_logo.png" alt="">
    <div><h1>SolarSense – wiring of the detection station (ESP8266 NodeMCU)</h1>
    <p>3 LEDs with 220 Ω resistors · ARM button · optional buzzer · everything returns to the − rail (GND)</p></div></header>
  <div class="canvas">{svg}</div>
  <div class="foot">PFM IoT – Groupe 5 – FSSM Marrakech · page 1/2</div>
</div>
<div class="page">
  <header><img src="../../dashboard/solarsense_shield_radar_logo.png" alt="">
    <div><h1>Connections, step by step</h1>
    <p>Breadboard: each column of 5 holes (a–e, f–j) is one connection; the long rails + / − run along the whole board.</p></div></header>
  <h2>Connection table</h2>
  <table><tr><th>Part</th><th>NodeMCU pin</th><th>Breadboard holes (as in the drawing)</th></tr>{table}</table>
  <div class="cols">
    <div><h2>Order of work (USB unplugged)</h2><ul>
      <li>Ground first: G → − rail, then the jumper between the two − rails.</li>
      <li>Each LED: pin wire → resistor → LED long leg (A+); short leg (C−, flat side) → − rail.</li>
      <li>Button across the middle gap; use two <b>diagonal</b> legs (D7 side and GND side).</li>
      <li>Check the list on the right, then plug in USB.</li>
      <li>At start-up: green → yellow → red flash once, then green stays on (armed).</li>
    </ul></div>
    <div><h2>Before plugging in USB</h2><ul>
      <li>Every LED has its 220 Ω resistor (never pin → LED → GND directly).</li>
      <li>Long leg on the resistor side, short leg on the − rail side.</li>
      <li>No two different pins in the same column of 5 holes.</li>
      <li>An LED stays off? It is reversed – turn it round, it is not damaged.</li>
    </ul>
    <div class="warn"><b>Never</b> connect VIN, 5 V or 3V3 to a GPIO pin or to GND. Pins take 3.3 V maximum.
      If the board gets hot: unplug USB at once – something is shorted.</div></div>
  </div>
  <div class="foot">PFM IoT – Groupe 5 – FSSM Marrakech · page 2/2</div>
</div>
</body></html>"""
(HERE / "wiring.html").write_text(html, encoding="utf-8")
print("wrote", HERE / "wiring.html")
