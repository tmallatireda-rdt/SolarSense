#!/usr/bin/env python3
"""Step-by-step wiring guide of the SolarSense station on an ESP8266 board (ESP8266MOD module),
for the parts the user really has:
  - FEMALE–FEMALE jumper wires (their ends cannot go into a breadboard hole: a component leg is
    pushed INTO the wire's socket instead),
  - 2 white LEDs + 1 yellow LED, resistors 100 Ω / 470 Ω / 1 kΩ (+ 1 blue), 1 push button.
Each part gets its own signal pin AND its own G pin (the board has 4 G pins), so no rail is used.
The breadboard only joins a resistor leg and an LED leg (same group of 5 holes).
(The older version with male wires and breadboard rails is build_wiring_steps_breadboard.py.)

  python3 docs/wiring_src/build_wiring_steps.py
  google-chrome --headless --no-pdf-header-footer --print-to-pdf=docs/SolarSense_ESP8266_Wiring_Steps.pdf \
      docs/wiring_src/wiring_steps.html
Pins = firmware/solarsense_node (ESP8266): D1 "armed", D2 "presence", D5 "alarm", D7 ARM button.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

LEFT = ["A0", "RSV", "RSV", "SD3", "SD2", "SD1", "CMD", "SD0", "CLK", "GND", "3V3", "EN", "RST", "GND", "VIN"]
RIGHT = ["D0", "D1", "D2", "D3", "D4", "3V3", "GND", "D5", "D6", "D7", "D8", "RX", "TX", "GND", "3V3"]
NX, NY, NW, NH = 70, 105, 190, 470
PIN0, PP = 150, 26
LPX, RPX = NX + 14, NX + NW - 14


def py(i):
    return PIN0 + i * PP


YC = [150, 270, 390, 510]    # chain row centres
SD0, SD1 = 440, 476          # D-wire socket (wire enters at SD0, leg enters at SD1)
SG0, SG1 = 752, 788          # G-wire socket (leg enters at SG0, wire leaves at SG1)
BBX0, BBX1 = 572, 690        # breadboard piece
HOLES = [590, 608, 626, 644, 662]

items = []                   # (step, svg)
cur = [0]


def A(s):
    items.append((cur[0], s))


def wire(points, color):
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    A(f'<path d="{d}" fill="none" stroke="#ffffff" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"/>')
    A(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')


def board_pin_end(x, y, color):
    A(f'<rect x="{x - 7}" y="{y - 7}" width="14" height="14" rx="2" fill="#111" stroke="{color}" stroke-width="2"/>')


def socket(x0, x1, y, color, text, open_left):
    """Black female housing; the open end (where the leg goes in) is marked with a light slot."""
    A(f'<rect x="{x0}" y="{y - 8}" width="{x1 - x0}" height="16" rx="2" fill="#16181b" stroke="{color}" stroke-width="2"/>')
    ox = x0 + 2 if open_left else x1 - 6
    A(f'<rect x="{ox}" y="{y - 3}" width="4" height="6" fill="#9aa3ad"/>')
    A(f'<text x="{(x0 + x1) / 2}" y="{y - 13}" class="sock" text-anchor="middle" fill="{color}">{text}</text>')


def resistor(x1, x2, y, bands, body="#d9c08c", edge="#a98d55"):
    A(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#8d8d8d" stroke-width="2.4"/>')
    m = (x1 + x2) / 2
    A(f'<rect x="{m - 22}" y="{y - 7}" width="44" height="14" rx="6" fill="{body}" stroke="{edge}"/>')
    for i, bc in enumerate(bands):
        A(f'<rect x="{m - 15 + i * 7.5}" y="{y - 7}" width="3.6" height="14" fill="{bc}"/>')


def breadboard_piece():
    A(f'<rect x="{BBX0}" y="112" width="{BBX1 - BBX0}" height="450" rx="6" fill="#f2efe6" stroke="#d8d2c0"/>')
    A(f'<text x="{(BBX0 + BBX1) / 2}" y="582" class="lab" text-anchor="middle">breadboard (any free spot)</text>')
    for yc in YC:
        for dy in (-36, -18, 18, 36):
            for x in HOLES:
                A(f'<rect x="{x - 3}" y="{yc + dy - 3}" width="6" height="6" rx="1" class="h"/>')


def five_holes(yc):
    A(f'<rect x="{HOLES[0] - 9}" y="{yc - 8}" width="{HOLES[-1] - HOLES[0] + 18}" height="16" rx="4" fill="#ffe9a8" stroke="#e0b100"/>')
    for x in HOLES:
        A(f'<rect x="{x - 3}" y="{yc - 3}" width="6" height="6" rx="1" class="h"/>')
    A(f'<text x="{(HOLES[0] + HOLES[-1]) / 2}" y="{yc + 31}" class="tiny" text-anchor="middle">one group of 5 = connected</text>')


def led(yc, col, dark, title, sub):
    """LED right of the breadboard: long leg (+) into the group of 5, short leg (−) into the G socket."""
    m = 724
    base = yc - 10
    A(f'<path d="M{m - 6} {base} L{m - 6} {yc} L{HOLES[-1]} {yc}" fill="none" stroke="#8d8d8d" stroke-width="2.4"/>')
    A(f'<path d="M{m + 6} {base} L{m + 6} {yc} L{SG0 + 4} {yc}" fill="none" stroke="#8d8d8d" stroke-width="2.4"/>')
    A(f'<path d="M{m - 13} {base} L{m - 13} {base - 18} A13 13 0 0 1 {m + 13} {base - 18} L{m + 13} {base} Z" fill="{col}" stroke="{dark}" stroke-width="1.6"/>')
    A(f'<path d="M{m - 16} {base} h32 v4 h-29 z" fill="{dark}"/>')
    A(f'<ellipse cx="{m - 5}" cy="{base - 20}" rx="3.5" ry="6" fill="#ffffffaa"/>')
    A(f'<circle cx="{HOLES[-1]}" cy="{yc}" r="3" fill="#777"/>')
    A(f'<text x="{m - 14}" y="{yc + 15}" class="leg" text-anchor="end">+ long</text>')
    A(f'<text x="{m + 9}" y="{yc + 15}" class="leg">− short</text>')
    A(f'<text x="{m}" y="{base - 42}" class="cl" text-anchor="middle" fill="{dark}">{title}</text>')
    A(f'<text x="{m}" y="{base - 30}" class="cl2" text-anchor="middle">{sub}</text>')


def nodemcu(used):
    A(f'<rect x="{NX}" y="{NY}" width="{NW}" height="{NH}" rx="8" fill="#1f2a36" stroke="#0e151d" stroke-width="2"/>')
    A(f'<rect x="{NX + 38}" y="{NY + 10}" width="{NW - 76}" height="168" rx="3" fill="#20262c"/>')
    A(f'<path d="M{NX + 48} {NY + 18} h{NW - 96} M{NX + 48} {NY + 18} v22 h14 v-14 h14 v14 h14 v-14 h14 v14 h14 v-14 h14 v14 h{NW - 96 - 84}" '
      f'fill="none" stroke="#c9a227" stroke-width="2.4"/>')
    A(f'<rect x="{NX + 46}" y="{NY + 56}" width="{NW - 92}" height="112" rx="3" fill="#c7ccd1" stroke="#9aa1a8"/>')
    A(f'<text x="{NX + NW / 2}" y="{NY + 106}" class="chip" text-anchor="middle">ESP8266MOD</text>')
    A(f'<text x="{NX + NW / 2}" y="{NY + 122}" class="chip2" text-anchor="middle">silver Wi-Fi module</text>')
    A(f'<rect x="{NX + 80}" y="{NY + 330}" width="30" height="30" rx="2" fill="#111"/>')
    A(f'<text x="{NX + 95}" y="{NY + 372}" class="pin" text-anchor="middle" fill="#9bb">CP2102</text>')
    for bx, lbl in ((NX + 48, "RST"), (NX + NW - 70, "FLASH")):
        A(f'<rect x="{bx}" y="{NY + 395}" width="22" height="22" rx="2" fill="#c7ccd1" stroke="#888"/>')
        A(f'<circle cx="{bx + 11}" cy="{NY + 406}" r="6" fill="#333"/>')
        A(f'<text x="{bx + 11}" y="{NY + 430}" class="pin" text-anchor="middle">{lbl}</text>')
    A(f'<rect x="{NX + NW / 2 - 22}" y="{NY + NH - 22}" width="44" height="30" rx="3" fill="#b9bec4" stroke="#7d848b"/>')
    A(f'<text x="{NX + NW / 2}" y="{NY + 300}" class="title-b" text-anchor="middle">ESP8266 board</text>')
    for side, px, anchor, dx, key in ((LEFT, LPX, "start", 10, "L"), (RIGHT, RPX, "end", -10, "R")):
        for i, name in enumerate(side):
            y = py(i)
            u = (key, i) in used
            A(f'<rect x="{px - 6}" y="{y - 6}" width="12" height="12" rx="1" fill="{"#ffd84a" if u else "#b89a3a"}" stroke="#6b5a1f"/>')
            A(f'<circle cx="{px}" cy="{y}" r="2.6" fill="#3a2f10"/>')
            A(f'<text x="{px + dx}" y="{y + 3.5}" class="pin{" used" if u else ""}" text-anchor="{anchor}">{name}</text>')


# ------------------------------------------------------------------ the drawing
C_D = {"D1": "#e8762b", "D2": "#c99a00", "D5": "#8a5cc7", "D7": "#2f6fd6"}
C_G = "#222"
BANDS = {"100": ("#7a4a1e", "#111", "#7a4a1e", "#c9a227"),      # brown black brown gold
         "470": ("#e3c400", "#7d3fb5", "#7a4a1e", "#c9a227"),   # yellow violet brown gold
         "1k": ("#7a4a1e", "#111", "#d02a1e", "#c9a227")}       # brown black red gold

nodemcu({("R", 1), ("R", 2), ("R", 6), ("R", 7), ("R", 9), ("R", 13), ("L", 9), ("L", 13)})
breadboard_piece()


def chain(step, yc, dpin, d_route, g_route, g_label, res, col, dark, title, sub):
    cur[0] = step
    wire(d_route, C_D[dpin])
    board_pin_end(*d_route[0], C_D[dpin])
    wire(g_route, C_G)
    board_pin_end(*g_route[0], C_G)
    socket(SD0, SD1, yc, C_D[dpin], f"{dpin} wire", open_left=False)
    socket(SG0, SG1, yc, C_G, f"{g_label} wire", open_left=True)
    five_holes(yc)
    resistor(SD1 - 4, HOLES[0], yc, BANDS[res])
    A(f'<circle cx="{HOLES[0]}" cy="{yc}" r="3" fill="#777"/>')
    A(f'<text x="{(SD1 + HOLES[0]) / 2}" y="{yc + 21}" class="tiny" text-anchor="middle">{res.replace("k", " k")} Ω</text>')
    led(yc, col, dark, title, sub)


# 1 white LED 1: D1 + G (right side, between 3V3 and D5)
chain(1, YC[0], "D1",
      [(RPX, py(1)), (330, py(1)), (330, YC[0]), (SD0, YC[0])],
      [(RPX, py(6)), (296, py(6)), (296, 76), (830, 76), (830, YC[0]), (SG1, YC[0])],
      "G", "100", "#f7f9fb", "#8b96a1", "WHITE 1", "D1 · armed")
# 2 yellow LED: D2 + G (right side, between TX and 3V3)
chain(2, YC[1], "D2",
      [(RPX, py(2)), (350, py(2)), (350, YC[1]), (SD0, YC[1])],
      [(RPX, py(13)), (280, py(13)), (280, 600), (846, 600), (846, YC[1]), (SG1, YC[1])],
      "G", "470", "#ffd21f", "#b08a00", "YELLOW", "D2 · presence")
# 3 white LED 2: D5 + GND (left side, between CLK and 3V3)
chain(3, YC[2], "D5",
      [(RPX, py(7)), (370, py(7)), (370, YC[2]), (SD0, YC[2])],
      [(LPX, py(9)), (52, py(9)), (52, 618), (862, 618), (862, YC[2]), (SG1, YC[2])],
      "GND", "1k", "#f7f9fb", "#8b96a1", "WHITE 2", "D5 · alarm")

# 4 button: D7 + GND (left side, between RST and VIN); legs straight into the sockets
cur[0] = 4
yc = YC[3]
wire([(RPX, py(9)), (360, py(9)), (360, yc), (SD0, yc)], C_D["D7"])
board_pin_end(RPX, py(9), C_D["D7"])
wire([(LPX, py(13)), (40, py(13)), (40, 634), (878, 634), (878, yc), (SG1, yc)], C_G)
board_pin_end(LPX, py(13), C_G)
socket(SD0, SD1, yc, C_D["D7"], "D7 wire", open_left=False)
socket(SG0, SG1, yc, C_G, "GND wire", open_left=True)
bx, by, bs = 600, yc - 20, 40
A(f'<rect x="{BBX0 - 2}" y="{yc - 48}" width="{BBX1 - BBX0 + 4}" height="96" fill="#fbfbfb"/>')   # button is off the breadboard
legs = {"tl": (bx, by), "tr": (bx + bs, by), "bl": (bx, by + bs), "br": (bx + bs, by + bs)}
A(f'<path d="M{bx} {by + 6} L{SD1 + 20} {yc - 14} L{SD1 + 20} {yc} L{SD1 - 4} {yc}" fill="none" stroke="#8d8d8d" stroke-width="2.4"/>')
A(f'<path d="M{bx + bs} {by + bs - 6} L{SG0 - 20} {yc + 14} L{SG0 - 20} {yc} L{SG0 + 4} {yc}" fill="none" stroke="#8d8d8d" stroke-width="2.4"/>')
for k, (ddx, ddy) in (("tr", (8, -8)), ("bl", (-8, 8))):
    x, y = legs[k]
    A(f'<line x1="{x}" y1="{y}" x2="{x + ddx}" y2="{y + ddy}" stroke="#bbb" stroke-width="2.4"/>')
A(f'<rect x="{bx}" y="{by}" width="{bs}" height="{bs}" rx="3" fill="#2b2f33" stroke="#111"/>')
A(f'<circle cx="{bx + bs / 2}" cy="{by + bs / 2}" r="11" fill="#555c63" stroke="#111" stroke-width="2"/>')
for k in ("tl", "br"):
    A(f'<circle cx="{legs[k][0]}" cy="{legs[k][1]}" r="4" fill="#ffd84a" stroke="#6b5a1f"/>')
A(f'<text x="{bx + bs / 2}" y="{by - 26}" class="cl" text-anchor="middle" fill="#1d4d9e">BUTTON</text>')
A(f'<text x="{bx + bs / 2}" y="{by - 14}" class="cl2" text-anchor="middle">D7 · arm / disarm</text>')
A(f'<text x="{bx + bs / 2}" y="{by + bs + 30}" class="tiny" text-anchor="middle">use 2 DIAGONAL legs (yellow dots)</text>')
cur[0] = 0


def svg(step):
    parts = []
    for s, el in items:
        if s > step and step != 99:
            continue
        if step != 99 and 0 < s < step:
            el = f'<g opacity="0.3">{el}</g>'
        parts.append(el)
    return f'<svg viewBox="26 62 880 588" xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>'


# ------------------------------------------------------------------ text
LOGO = "../../dashboard/solarsense_shield_radar_logo.png"
STEPS = [
    ("White LED 1 · “ARMED” on D1", "2 wires · 100 Ω resistor · white LED", [
        "Wire 1: socket on pin <b>D1</b> (right side, 2nd pin from the antenna end).",
        "Wire 2: socket on the <b>G</b> pin between <b>3V3</b> and <b>D5</b> (right side).",
        "Push one leg of the <b>100 Ω</b> resistor <b>into the free socket</b> of the D1 wire.",
        "Other resistor leg into a breadboard hole. White LED <b>long leg (+)</b> into another hole "
        "<b>of the same group of 5</b>.",
        "LED <b>short leg (−)</b> <b>into the free socket</b> of the G wire.",
    ], "A female socket only connects what is pushed <b>inside</b> it. Resting it on the breadboard connects nothing."),
    ("Yellow LED · “PRESENCE” on D2", "2 wires · 470 Ω resistor · yellow LED", [
        "Wire 1: socket on pin <b>D2</b> (right side, just under D1).",
        "Wire 2: socket on the <b>G</b> pin between <b>TX</b> and <b>3V3</b> (right side, 2nd pin from the USB end).",
        "<b>470 Ω</b> resistor: one leg into the D2 socket, the other leg into a new group of 5 holes.",
        "Yellow LED: long leg (+) in the same group of 5, short leg (−) into the G socket.",
    ], "Use a different group of 5 holes than white 1 – two LEDs must never share a group."),
    ("White LED 2 · “ALARM” on D5", "2 wires · 1 kΩ resistor · white LED", [
        "Wire 1: socket on pin <b>D5</b> (right side, just under the first G).",
        "Wire 2: socket on the <b>GND</b> pin between <b>CLK</b> and <b>3V3</b> (<b>left</b> side).",
        "<b>1 kΩ</b> resistor: one leg into the D5 socket, the other into a new group of 5 holes.",
        "White LED: long leg (+) in the same group, short leg (−) into the GND socket.",
    ], "With 1 kΩ a white LED is dim on 3.3 V. If the blue resistor is 470 Ω or less (check its bands), use it here instead."),
    ("Button on D7", "2 wires · push button", [
        "Wire 1: socket on pin <b>D7</b> (right side).",
        "Wire 2: socket on the <b>GND</b> pin between <b>RST</b> and <b>VIN</b> (<b>left</b> side, 2nd from the USB end).",
        "Push one button leg <b>into the D7 socket</b>.",
        "Push the <b>diagonally opposite</b> leg <b>into the GND socket</b>.",
        "The other two legs stay free. Pressing the button connects D7 to GND.",
    ], "Diagonal legs always work, whichever way the button is turned. The capacitor and the blue resistor are not needed in this layout."),
]

PARTS = [
    ("Jumper wires ×8", "female–female: a leg goes INTO the socket", "2 per part"),
    ("White LED ×2", "D1 “armed”, D5 “alarm”", "long leg = +"),
    ("Yellow LED ×1", "D2 “presence”", "long leg = +"),
    ("Resistors 100 Ω, 470 Ω, 1 kΩ", "one in front of each LED", "no direction"),
    ("Push button ×1", "D7: arm / disarm", "diagonal legs"),
    ("Blue resistor, capacitor", "not needed with this layout", "keep as spares"),
]
parts_rows = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in PARTS)

PINS = [
    ("White 1", "D1", "G – right side, between 3V3 and D5", "100 Ω"),
    ("Yellow", "D2", "G – right side, between TX and 3V3", "470 Ω"),
    ("White 2", "D5", "GND – left side, between CLK and 3V3", "1 kΩ"),
    ("Button", "D7", "GND – left side, between RST and VIN", "–"),
]
pin_rows = "".join(f"<tr><td><b>{a}</b></td><td><b>{b}</b></td><td>{c}</td><td>{d}</td></tr>" for a, b, c, d in PINS)

CSS = """
@page { size: A4 landscape; margin: 9mm 11mm; }
* { box-sizing: border-box; }
body { font-family: "DejaVu Sans", Arial, sans-serif; color: #1d2733; margin: 0; }
.page { height: 190mm; page-break-after: always; position: relative; overflow: hidden; }
.page:last-child { page-break-after: auto; }
header { display: flex; align-items: center; gap: 12px; border-bottom: 2px solid #1f2a36; padding-bottom: 6px; }
header img { height: 42px; }
header h1 { font-size: 19px; margin: 0; }
header p { margin: 2px 0 0; font-size: 11px; color: #5a6673; }
.num { display: inline-block; background: #1f2a36; color: #fff; border-radius: 50%; width: 30px; height: 30px;
       text-align: center; line-height: 30px; font-weight: bold; font-size: 16px; margin-right: 4px; }
.row { display: grid; grid-template-columns: 1fr 70mm; gap: 12px; margin-top: 8px; }
.canvas { background: #fbfbfb; background-image: radial-gradient(#d7dbe0 1px, transparent 1px);
          background-size: 14px 14px; border: 1px solid #dde1e6; border-radius: 6px; }
.canvas svg { width: 100%; height: auto; display: block; max-height: 165mm; }
.full .canvas svg { max-height: 112mm; }
.side h3 { font-size: 13px; margin: 4px 0 6px; color: #5a6673; font-weight: normal; }
.side ol { margin: 0; padding-left: 20px; font-size: 12px; line-height: 1.5; }
.side ol li { margin-bottom: 7px; }
.tip { background: #eef5ff; border-left: 4px solid #2f6fd6; padding: 8px 10px; font-size: 11px; margin-top: 10px; line-height: 1.45; }
.warn { background: #fff1ef; border-left: 4px solid #d63a2f; padding: 8px 10px; font-size: 11px; margin-top: 10px; line-height: 1.45; }
.h { fill: #4b4b4b; }
.lab { font-size: 10px; fill: #8b8576; }
.tiny { font-size: 8.5px; fill: #6b6457; }
.pin { font-size: 8.5px; fill: #d5dde6; font-family: "DejaVu Sans Mono", monospace; }
.pin.used { fill: #ffe27a; font-weight: bold; }
.chip { font-size: 12px; font-weight: bold; fill: #39414a; }
.chip2 { font-size: 8.5px; fill: #4f5862; }
.title-b { font-size: 12px; fill: #fff; font-weight: bold; }
.cl, .cl2, .leg, .sock, .tiny { paint-order: stroke; stroke: #fbfbfb; stroke-width: 3px; stroke-linejoin: round; }
.sock { font-size: 10px; font-weight: bold; }
.cl { font-size: 11px; font-weight: bold; }
.cl2 { font-size: 9px; fill: #5a6673; }
.leg { font-size: 8.5px; fill: #444; }
h2 { font-size: 14px; margin: 10px 0 5px; }
table { border-collapse: collapse; width: 100%; font-size: 11px; }
td, th { border-bottom: 1px solid #e3e6ea; padding: 4px 7px; text-align: left; vertical-align: top; }
th { background: #1f2a36; color: #fff; font-weight: normal; }
.cols { display: grid; grid-template-columns: 1.1fr 1fr; gap: 18px; }
ul { margin: 4px 0; padding-left: 18px; font-size: 11.5px; line-height: 1.5; }
.foot { position: absolute; bottom: 0; right: 0; font-size: 9px; color: #8a949e; }
"""

TOTAL = 2 + len(STEPS)


def foot(n):
    return f'<div class="foot">SolarSense · PFM IoT – Groupe 5 – FSSM Marrakech · page {n}/{TOTAL}</div>'


pages = [f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1>SolarSense – wiring the detection station, step by step</h1>
<p>ESP8266 board (ESP8266MOD module) · female–female jumper wires · 2 white + 1 yellow LED · 100 Ω / 470 Ω / 1 kΩ · 1 button</p></div></header>
<div class="cols">
<div>
<h2>Female–female wires: how they connect</h2>
<ul>
<li>Both ends of your wires are <b>black sockets</b>. One end slides onto a pin of the board.</li>
<li>The other end <b>cannot go into a breadboard hole</b>: if it just sits on the breadboard, <b>nothing is connected</b>.</li>
<li>Instead, push the <b>leg of the resistor, LED or button straight into the socket</b>, all the way in.</li>
<li>The breadboard is only used to join the resistor and the LED: both legs in the <b>same group of 5 holes</b>.</li>
<li>Each part has its own signal pin and <b>its own G pin</b> (the board has 4), so no + / − rail is used.</li>
</ul>
<h2>Your parts</h2>
<table><tr><th>Part</th><th>Job</th><th>Note</th></tr>{parts_rows}</table>
</div>
<div>
<h2>Which pins (8 wires)</h2>
<table><tr><th>Part</th><th>Signal</th><th>Ground pin</th><th>Resistor</th></tr>{pin_rows}</table>
<ul>
<li>Follow the <b>names printed next to the pins</b> (D1, G, GND …), not their position in the drawing.</li>
<li><b>Never use</b> D3, D4, D8 (they can stop the board from starting), RX/TX (USB), or SD/CMD/CLK/RSV/A0.</li>
<li>Free pins if you need to change: <b>D6</b> (LED or button), <b>D0</b> (LED only). The firmware must then be changed to match.</li>
<li>White LEDs need ~3 V of the 3.3 V: the smaller the resistor, the brighter. 100 Ω is the brightest you have.</li>
</ul>
<div class="warn"><b>Never</b> connect 3V3 or VIN to a D pin or straight to G/GND. Work with the USB unplugged.
If the board gets hot, unplug it at once: something is shorted.</div>
</div></div>{foot(1)}</div>"""]

for i, (title, uses, todo, tip) in enumerate(STEPS, start=1):
    lis = "".join(f"<li>{t}</li>" for t in todo)
    pages.append(f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1><span class="num">{i}</span> {title}</h1>
<p>Step {i} of {len(STEPS)} · you need: {uses}</p></div></header>
<div class="row"><div class="canvas">{svg(i)}</div>
<div class="side"><h3>Do this</h3><ol>{lis}</ol><div class="tip">{tip}</div></div></div>{foot(i + 1)}</div>""")

pages.append(f"""<div class="page full">
<header><img src="{LOGO}" alt=""><div><h1>Finished – check, power on, test</h1>
<p>8 wires · 3 resistors · 3 LEDs · 1 button – every part has its own signal pin and its own G pin</p></div></header>
<div class="canvas" style="margin-top:8px">{svg(99)}</div>
<div class="cols">
<div><h2>Before plugging the USB</h2><ul>
<li>Every leg that meets a wire is <b>inside</b> the wire's socket, pushed all the way.</li>
<li>Each resistor leg and its LED long leg share one group of 5 holes; each LED has its own group.</li>
<li>LED short legs go into G / GND sockets; nothing touches 3V3 or VIN.</li>
</ul></div>
<div><h2>What you should see</h2><ul>
<li><b>Start-up:</b> white 1 → yellow → white 2 flash once each (¼ s), then white 1 stays on (armed).</li>
<li><b>Button:</b> each press toggles <b>white 1</b>. The FLASH button on the board stops an alarm.</li>
<li><b>Yellow</b> blinks when the camera sees someone and stays on when the detection is confirmed.</li>
<li><b>Alarm:</b> white 2 blinks fast, white 1 and yellow blink in turn. An LED stays off? Turn it round.</li>
</ul></div></div>{foot(TOTAL)}</div>""")

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>SolarSense – ESP8266 wiring step by step</title>
<style>{CSS}</style></head><body>{"".join(pages)}</body></html>"""
(HERE / "wiring_steps.html").write_text(html, encoding="utf-8")
print("wrote", HERE / "wiring_steps.html")
