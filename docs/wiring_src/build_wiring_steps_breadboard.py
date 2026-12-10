#!/usr/bin/env python3
"""Step-by-step wiring guide of the SolarSense station on an ESP8266 NodeMCU, for the parts
the user has: 2 white LEDs + 1 yellow LED, 3 beige + 1 blue resistor, 1 push button,
1 electrolytic capacitor 4.7 uF 50 V.  Writes docs/wiring_src/wiring_steps.html, then:
  google-chrome --headless --no-pdf-header-footer --print-to-pdf=docs/SolarSense_ESP8266_Wiring_Steps.pdf \
      docs/wiring_src/wiring_steps.html
Pins = firmware/solarsense_node (ESP8266): D1 "armed", D2 "presence", D5 "alarm", D7 ARM button.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = 18                                   # breadboard hole pitch (px)
BX, BY = 380, 100                        # breadboard top-left
COL0 = BX + 40
ROW = {r: BY + 70 + i * P for i, r in enumerate("abcde")}
ROW.update({r: BY + 70 + (7 + i) * P for i, r in enumerate("fghij")})
RAIL = {"top+": BY + 18, "top-": BY + 36, "bot+": ROW["j"] + 34, "bot-": ROW["j"] + 52}
BW, BH = 600, RAIL["bot-"] + 18 - BY


def cx(c):
    return COL0 + (c - 1) * P


LEFT = ["A0", "RSV", "RSV", "SD3", "SD2", "SD1", "CMD", "SD0", "CLK", "GND", "3V3", "EN", "RST", "GND", "VIN"]
RIGHT = ["D0", "D1", "D2", "D3", "D4", "3V3", "GND", "D5", "D6", "D7", "D8", "RX", "TX", "GND", "3V3"]
NX, NY, NW, NH = 70, 105, 190, 470
PIN0, PP = 150, 26
LPX, RPX = NX + 14, NX + NW - 14
WC = {"D1": "#e8762b", "D2": "#e0b100", "D5": "#8a5cc7", "D7": "#2f6fd6", "GND": "#222"}


def pin_y(name, nth=0):
    return PIN0 + [i for i, n in enumerate(RIGHT) if n == name][nth] * PP


# Each drawn element belongs to a step (0 = board + breadboard).
items = []          # (step, svg)
cur = [0]


def A(s):
    items.append((cur[0], s))


# ------------------------------------------------------------------ breadboard (step 0)
def breadboard():
    A(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="6" fill="#f2efe6" stroke="#d8d2c0"/>')
    A(f'<rect x="{BX}" y="{ROW["e"] + 9}" width="{BW}" height="{ROW["f"] - ROW["e"] - 18}" fill="#e6e1d3"/>')
    for key, color, off in (("top+", "#d63a2f", -10), ("top-", "#2f6fd6", 10), ("bot+", "#d63a2f", -10), ("bot-", "#2f6fd6", 10)):
        y = RAIL[key]
        tint = "#fbe3e0" if "+" in key else "#dfe9fb"
        A(f'<rect x="{BX + 22}" y="{y - 7}" width="{BW - 44}" height="14" rx="3" fill="{tint}"/>')
        A(f'<line x1="{BX + 12}" y1="{y + off}" x2="{BX + BW - 12}" y2="{y + off}" stroke="{color}" stroke-width="1.6"/>')
        sign = "+" if "+" in key else "−"
        A(f'<text x="{BX + 8}" y="{y + 4}" class="rl" fill="{color}">{sign}</text>')
        A(f'<text x="{BX + BW - 16}" y="{y + 4}" class="rl" fill="{color}">{sign}</text>')
        for c in range(1, 32):
            if c % 6:
                A(f'<rect x="{cx(c) - 3}" y="{y - 3}" width="6" height="6" rx="1" class="h"/>')
    A(f'<text x="{cx(25)}" y="{RAIL["bot-"] + 24}" class="railtag" fill="#2f6fd6" text-anchor="middle">− rail (blue line, outer row) = GND</text>')
    for r, y in ROW.items():
        A(f'<text x="{COL0 - 22}" y="{y + 4}" class="lab">{r}</text>')
        A(f'<text x="{cx(30) + 16}" y="{y + 4}" class="lab">{r}</text>')
        for c in range(1, 31):
            A(f'<rect x="{cx(c) - 3}" y="{y - 3}" width="6" height="6" rx="1" class="h"/>')
    for c in (1, 4, 7, 10, 13, 16, 19, 22, 24, 29):
        A(f'<text x="{cx(c)}" y="{ROW["a"] - 12}" class="lab" text-anchor="middle">{c}</text>')
        A(f'<text x="{cx(c)}" y="{ROW["j"] + 18}" class="lab" text-anchor="middle">{c}</text>')


def nodemcu(used):
    A(f'<rect x="{NX}" y="{NY}" width="{NW}" height="{NH}" rx="8" fill="#1f2a36" stroke="#0e151d" stroke-width="2"/>')
    A(f'<rect x="{NX + 38}" y="{NY + 10}" width="{NW - 76}" height="168" rx="3" fill="#20262c"/>')
    A(f'<path d="M{NX + 48} {NY + 18} h{NW - 96} M{NX + 48} {NY + 18} v22 h14 v-14 h14 v14 h14 v-14 h14 v14 h14 v-14 h14 v14 h{NW - 96 - 84}" '
      f'fill="none" stroke="#c9a227" stroke-width="2.4"/>')
    A(f'<rect x="{NX + 46}" y="{NY + 56}" width="{NW - 92}" height="112" rx="3" fill="#c7ccd1" stroke="#9aa1a8"/>')
    A(f'<text x="{NX + NW / 2}" y="{NY + 104}" class="chip" style="font-size:12px" text-anchor="middle">ESP8266MOD</text>')
    A(f'<text x="{NX + NW / 2}" y="{NY + 122}" class="chip2" style="font-size:8.5px" text-anchor="middle">silver Wi-Fi module</text>')
    A(f'<rect x="{NX + 80}" y="{NY + 330}" width="30" height="30" rx="2" fill="#111"/>')
    A(f'<text x="{NX + 95}" y="{NY + 372}" class="pin" text-anchor="middle" fill="#9bb">CP2102</text>')
    for bx, lbl in ((NX + 48, "RST"), (NX + NW - 70, "FLASH")):
        A(f'<rect x="{bx}" y="{NY + 395}" width="22" height="22" rx="2" fill="#c7ccd1" stroke="#888"/>')
        A(f'<circle cx="{bx + 11}" cy="{NY + 406}" r="6" fill="#333"/>')
        A(f'<text x="{bx + 11}" y="{NY + 430}" class="pin" text-anchor="middle">{lbl}</text>')
    A(f'<rect x="{NX + NW / 2 - 22}" y="{NY + NH - 22}" width="44" height="30" rx="3" fill="#b9bec4" stroke="#7d848b"/>')
    A(f'<text x="{NX + NW / 2}" y="{NY + NH + 26}" class="lab" text-anchor="middle">micro-USB → PC (plug in LAST)</text>')
    A(f'<text x="{NX + NW / 2}" y="{NY + 300}" class="title-b" text-anchor="middle">ESP8266 board</text>')
    for side, px, anchor, dx in ((LEFT, LPX, "start", 10), (RIGHT, RPX, "end", -10)):
        for i, name in enumerate(side):
            y = PIN0 + i * PP
            u = side is RIGHT and name in used and (name != "GND" or i == 6)
            A(f'<rect x="{px - 6}" y="{y - 6}" width="12" height="12" rx="1" fill="{"#e8c04a" if u else "#b89a3a"}" stroke="#6b5a1f"/>')
            A(f'<circle cx="{px}" cy="{y}" r="2.6" fill="#3a2f10"/>')
            A(f'<text x="{px + dx}" y="{y + 3.5}" class="pin{" used" if u else ""}" text-anchor="{anchor}">{name}</text>')


def wire(points, color, label=None, lx=None, ly=None):
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    A(f'<path d="{d}" fill="none" stroke="#00000040" stroke-width="5.5" stroke-linejoin="round" stroke-linecap="round" transform="translate(1,1.5)"/>')
    A(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
    for x, y in (points[0], points[-1]):
        A(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{color}" stroke="#fff" stroke-width="1"/>')
    if label:
        A(f'<text x="{lx}" y="{ly}" class="wl" fill="{color}">{label}</text>')


def resistor(c1, c2, row, body, edge, bands):
    x1, x2, y = cx(c1), cx(c2), ROW[row]
    A(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#9a9a9a" stroke-width="2.2"/>')
    m = (x1 + x2) / 2
    A(f'<rect x="{m - 18}" y="{y - 6}" width="36" height="12" rx="5" fill="{body}" stroke="{edge}"/>')
    for i, bc in enumerate(bands):
        A(f'<rect x="{m - 12 + i * 6}" y="{y - 6}" width="3.2" height="12" fill="{bc}"/>')
    for x in (x1, x2):
        A(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#777"/>')


def led(c, col, dark, label, sub):
    """Long leg (+) in j<c>, short leg (−) straight into the bottom − rail under column c+1."""
    xa, xc = cx(c), cx(c + 1)
    m = (xa + xc) / 2
    rim = ROW["i"] + 4
    A(f'<path d="M{xa} {ROW["j"]} L{xa} {rim}" stroke="#9a9a9a" stroke-width="2.2"/>')
    A(f'<path d="M{xc} {rim} L{xc} {ROW["j"] + 8} L{xc + P / 2} {ROW["j"] + 16} L{xc + P / 2} {RAIL["bot-"] - 8} L{xc} {RAIL["bot-"]}" fill="none" stroke="#9a9a9a" stroke-width="2.2"/>')
    A(f'<path d="M{m - 13} {rim} L{m - 13} {rim - 18} A13 13 0 0 1 {m + 13} {rim - 18} L{m + 13} {rim} Z" fill="{col}" stroke="{dark}" stroke-width="1.6"/>')
    A(f'<path d="M{m - 16} {rim} h32 v4 h-29 z" fill="{dark}"/>')          # rim, flat on the − side
    A(f'<ellipse cx="{m - 5}" cy="{rim - 19}" rx="3.5" ry="6" fill="#ffffffaa"/>')
    for x, y in ((xa, ROW["j"]), (xc, RAIL["bot-"])):
        A(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#777"/>')
    A(f'<text x="{xa - 5}" y="{ROW["j"] + 13}" class="leg" text-anchor="end">+</text>')
    A(f'<text x="{xc - 6}" y="{RAIL["bot-"] - 6}" class="leg" text-anchor="end">−</text>')
    A(f'<text x="{m - 9}" y="{ROW["a"] + 18}" class="cl" text-anchor="middle" fill="{dark}">{label}</text>')
    A(f'<text x="{m - 9}" y="{ROW["a"] + 32}" class="cl2" text-anchor="middle">{sub}</text>')


# ------------------------------------------------------------------ drawing, step by step
breadboard()
nodemcu({"D1", "D2", "D5", "D7", "GND"})

gap = (ROW["e"] + ROW["f"]) / 2
BEIGE = ("#d9c08c", "#a98d55", ("#555", "#555", "#555", "#c9a227"))
BLUE = ("#7fa8dc", "#4a74a8", ("#444", "#444", "#444", "#444", "#8a5a2b"))
low1, low2 = BY + BH + 16, BY + BH + 32

cur[0] = 1   # ground
gy = pin_y("GND")
wire([(RPX, gy), (348, gy), (348, RAIL["bot-"]), (cx(1), RAIL["bot-"])], WC["GND"], "G (GND)", 270, gy - 7)

cur[0] = 2   # white LED 1 on D1
y = pin_y("D1")
wire([(RPX, y), (356, y), (356, gap + 6), (cx(1), gap + 6), (cx(1), ROW["f"])], WC["D1"], "D1", 262, y - 7)
resistor(1, 4, "g", *BEIGE)
led(4, "#f7f9fb", "#8b96a1", "WHITE 1", "D1 · armed")

cur[0] = 3   # yellow LED on D2
y = pin_y("D2")
wire([(RPX, y), (366, y), (366, gap - 6), (cx(7), gap - 6), (cx(7), ROW["f"])], WC["D2"], "D2", 262, y - 7)
resistor(7, 10, "g", *BEIGE)
led(10, "#ffd21f", "#b08a00", "YELLOW", "D2 · presence")

cur[0] = 4   # white LED 2 on D5
y = pin_y("D5")
wire([(RPX, y), (326, y), (326, low1), (cx(12), low1), (cx(12), ROW["j"] + 9), (cx(13), ROW["j"] + 9), (cx(13), ROW["j"])], WC["D5"], "D5", 262, y - 7)
resistor(13, 16, "g", *BEIGE)
led(16, "#f7f9fb", "#8b96a1", "WHITE 2", "D5 · alarm")

cur[0] = 5   # button + blue resistor on D7
y = pin_y("D7")
wire([(RPX, y), (306, y), (306, low2), (cx(18), low2), (cx(18), ROW["j"] + 9), (cx(19), ROW["j"] + 9), (cx(19), ROW["j"])], WC["D7"], "D7", 262, y - 7)
resistor(19, 22, "g", *BLUE)
bx1, bx2 = cx(22), cx(24)
A(f'<rect x="{bx1 - 7}" y="{ROW["e"] - 5}" width="{bx2 - bx1 + 14}" height="{ROW["f"] - ROW["e"] + 10}" rx="3" fill="#2b2f33" stroke="#111"/>')
A(f'<circle cx="{(bx1 + bx2) / 2}" cy="{gap}" r="11" fill="#555c63" stroke="#111" stroke-width="2"/>')
for x in (bx1, bx2):
    for yy in (ROW["e"], ROW["f"]):
        A(f'<circle cx="{x}" cy="{yy}" r="2.6" fill="#bbb"/>')
A(f'<text x="{cx(23)}" y="{ROW["a"] + 18}" class="cl" text-anchor="middle" fill="#1d4d9e">BUTTON</text>')
A(f'<text x="{cx(23)}" y="{ROW["a"] + 32}" class="cl2" text-anchor="middle">D7 · arm / disarm</text>')
wire([(cx(24), ROW["a"]), (cx(24), ROW["a"] - 8), (cx(25.5), ROW["a"] - 8), (cx(25.5), BY - 12), (BX + BW + 18, BY - 12), (BX + BW + 18, RAIL["bot-"]), (cx(29), RAIL["bot-"])], "#222")

cur[0] = 6   # capacitor
xc1, xc2 = cx(22), cx(23)
m = (xc1 + xc2) / 2
top, bot = ROW["h"] - 2, ROW["i"] + 8
A(f'<path d="M{xc1} {ROW["j"]} L{xc1} {bot}" stroke="#9a9a9a" stroke-width="2.2"/>')
A(f'<path d="M{xc2} {bot} L{xc2} {ROW["j"] + 8} L{xc2 + P / 2} {ROW["j"] + 16} L{xc2 + P / 2} {RAIL["bot-"] - 8} L{xc2} {RAIL["bot-"]}" fill="none" stroke="#9a9a9a" stroke-width="2.2"/>')
A(f'<rect x="{m - 13}" y="{top}" width="26" height="{bot - top}" rx="5" fill="#1f3e78" stroke="#0f2246"/>')
A(f'<rect x="{m + 3}" y="{top}" width="8" height="{bot - top}" fill="#b9c3d6"/>')            # stripe = − side
A(f'<text x="{m + 7}" y="{top + 13}" class="stripe" text-anchor="middle">−</text>')
for x, yy in ((xc1, ROW["j"]), (xc2, RAIL["bot-"])):
    A(f'<circle cx="{x}" cy="{yy}" r="2.6" fill="#777"/>')
A(f'<text x="{xc1 - 5}" y="{ROW["j"] + 13}" class="leg" text-anchor="end">+</text>')

cur[0] = 0


def svg(step):
    """step = the step being shown; later steps hidden, earlier steps faded; 99 = everything."""
    parts = []
    for s, el in items:
        if s > step and step != 99:
            continue
        if step != 99 and 0 < s < step:
            el = f'<g opacity="0.38">{el}</g>'
        parts.append(el)
    return f'<svg viewBox="52 76 966 538" xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>'


# ------------------------------------------------------------------ text
LOGO = "../../dashboard/solarsense_shield_radar_logo.png"
STEPS = [
    ("Ground wire (black)", "1 wire", [
        "Unplug the USB cable. Never wire while the board is powered.",
        "Put the ESP8266 board next to the breadboard, USB at the bottom.",
        "Wire from the board pin <b>G</b> (right side, between <b>3V3</b> and <b>D5</b>; printed “G” on most boards) to the "
        "<b>bottom − rail</b> (the <b>outer</b> row, next to the <b>blue</b> line) at column <b>1</b>.",
        "Every part returns to this rail: it is the common ground (GND).",
    ], "Every hole of the − rail is connected along the whole board, so the left end and the right end are the same wire."),
    ("White LED 1 · “ARMED” on D1", "1 wire · 1 beige resistor · 1 white LED", [
        "Wire from <b>D1</b> to hole <b>f1</b>.",
        "Beige resistor from <b>g1</b> to <b>g4</b> (it has no direction).",
        "White LED: <b>long leg (+)</b> in <b>j4</b>, <b>short leg (−)</b> straight into the "
        "<b>bottom − rail</b> under column 5.",
        "Path: D1 → column 1 → resistor → column 4 → LED → GND.",
    ], "The short leg is also on the flat side of the LED rim. An LED that is in backwards just stays off – it is not damaged."),
    ("Yellow LED · “PRESENCE” on D2", "1 wire · 1 beige resistor · yellow LED", [
        "Wire from <b>D2</b> to hole <b>f7</b>.",
        "Beige resistor from <b>g7</b> to <b>g10</b>.",
        "Yellow LED: long leg (+) in <b>j10</b>, short leg (−) into the <b>− rail</b> under column 11.",
    ], "Same pattern as step 2, moved 6 columns to the right."),
    ("White LED 2 · “ALARM” on D5", "1 wire · 1 beige resistor · 1 white LED", [
        "Wire from <b>D5</b> to hole <b>j13</b> (it runs under the breadboard and only <i>passes over</i> the rails – it is not plugged into them).",
        "Beige resistor from <b>g13</b> to <b>g16</b>.",
        "White LED: long leg (+) in <b>j16</b>, short leg (−) into the <b>− rail</b> under column 17.",
    ], "j13 and g13 are in the same column of 5 holes (f–j), so the wire reaches the resistor."),
    ("Button on D7 + blue resistor", "2 wires · blue resistor · button", [
        "Push the button <b>across the middle gap</b>: legs in <b>e22, e24, f22, f24</b>. Press it in firmly.",
        "Blue resistor from <b>g19</b> to <b>g22</b>.",
        "Wire from <b>D7</b> to hole <b>j19</b> (under the breadboard).",
        "Wire from hole <b>a24</b> to the <b>bottom − rail</b> (column 29) – around the right side of the board.",
        "The button joins the two <b>diagonal</b> legs f22 and e24: pressing it connects D7 to GND.",
    ], "The blue resistor protects D7 if it is ever set as an output. Any value up to 10 kΩ works. If yours is bigger "
       "(see the colour table on page 1), put a short wire from g19 to g22 instead."),
    ("Capacitor 4.7 µF · anti-bounce (optional)", "capacitor", [
        "This capacitor <b>has a direction</b>: the <b>long leg is +</b>, the side with the <b>light stripe (−)</b> is −.",
        "<b>+ (long leg)</b> in <b>j22</b> – the button column.",
        "<b>− (stripe side)</b> into the <b>bottom − rail</b> under column 23.",
        "It smooths the electrical “bounce” of the button so one press = one toggle.",
    ], "Never put it in reversed. The firmware already filters the bounce, so you can leave this part out. If the button "
       "acts strangely, take the capacitor out first. Press about once a second: the capacitor needs a moment to recharge."),
]

PARTS = [
    ("White LED ×2", "D1 “armed” and D5 “alarm”", "long leg = +"),
    ("Yellow LED ×1", "D2 “presence”", "long leg = +"),
    ("Beige resistor ×3", "one in front of each LED (limits the current)", "no direction"),
    ("Blue resistor ×1", "protects pin D7 of the button", "no direction · ≤ 10 kΩ"),
    ("Push button ×1", "D7: arm / disarm the station", "use diagonal legs"),
    ("Capacitor 4.7 µF 50 V ×1", "button anti-bounce (optional)", "<b>has a direction</b>: long leg = +"),
    ("Jumper wires ×6", "G, D1, D2, D5, D7 and the button's GND", ""),
]
parts_rows = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in PARTS)

CODES = [("100 Ω", "brown black brown", "brown black black black"),
         ("220 Ω", "red red brown", "red red black black"),
         ("330 Ω", "orange orange brown", "orange orange black black"),
         ("470 Ω", "yellow violet brown", "yellow violet black black"),
         ("1 kΩ", "brown black red", "brown black black brown"),
         ("10 kΩ", "brown black orange", "brown black black red")]
code_rows = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in CODES)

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
.row { display: grid; grid-template-columns: 1fr 64mm; gap: 12px; margin-top: 8px; }
.canvas { background: #fbfbfb; background-image: radial-gradient(#d7dbe0 1px, transparent 1px);
          background-size: 14px 14px; border: 1px solid #dde1e6; border-radius: 6px; }
.canvas svg { width: 100%; height: auto; display: block; }
.full .canvas svg { height: 108mm; }
.side h3 { font-size: 13px; margin: 4px 0 6px; color: #5a6673; font-weight: normal; }
.side ol { margin: 0; padding-left: 20px; font-size: 12px; line-height: 1.5; }
.side ol li { margin-bottom: 7px; }
.tip { background: #eef5ff; border-left: 4px solid #2f6fd6; padding: 8px 10px; font-size: 11px; margin-top: 10px; line-height: 1.45; }
.warn { background: #fff1ef; border-left: 4px solid #d63a2f; padding: 8px 10px; font-size: 11px; margin-top: 10px; line-height: 1.45; }
.h { fill: #4b4b4b; }
.lab { font-size: 9px; fill: #8b8576; }
.raillab { font-size: 8.5px; fill: #2f6fd6; }
.rl { font-size: 13px; font-weight: bold; }
.pin { font-size: 8.5px; fill: #d5dde6; font-family: "DejaVu Sans Mono", monospace; }
.pin.used { fill: #ffe27a; font-weight: bold; }
.chip { font-size: 15px; font-weight: bold; fill: #39414a; }
.chip2 { font-size: 10px; fill: #4f5862; }
.title-b { font-size: 12px; fill: #fff; font-weight: bold; }
.wl, .cl, .cl2, .leg, .raillab { paint-order: stroke; stroke: #f7f5ee; stroke-width: 3px; stroke-linejoin: round; }
.wl { font-size: 11px; font-weight: bold; }
.cl { font-size: 10.5px; font-weight: bold; }
.cl2 { font-size: 8.5px; fill: #5a6673; }
.leg { font-size: 11px; font-weight: bold; fill: #333; }
.railtag { font-size: 9px; font-weight: bold; paint-order: stroke; stroke: #f7f5ee; stroke-width: 3px; }
.stripe { font-size: 10px; font-weight: bold; fill: #0f2246; }
h2 { font-size: 14px; margin: 10px 0 5px; }
table { border-collapse: collapse; width: 100%; font-size: 11px; }
td, th { border-bottom: 1px solid #e3e6ea; padding: 4px 7px; text-align: left; vertical-align: top; }
th { background: #1f2a36; color: #fff; font-weight: normal; }
.cols { display: grid; grid-template-columns: 1.15fr 1fr; gap: 18px; }
ul { margin: 4px 0; padding-left: 18px; font-size: 11.5px; line-height: 1.5; }
.foot { position: absolute; bottom: 0; right: 0; font-size: 9px; color: #8a949e; }
"""

TOTAL = 2 + len(STEPS)


def foot(n):
    return f'<div class="foot">SolarSense · PFM IoT – Groupe 5 – FSSM Marrakech · page {n}/{TOTAL}</div>'


pages = [f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1>SolarSense – wiring the detection station, step by step</h1>
<p>ESP8266 board (ESP8266MOD module, CP2102 USB chip) · 2 white LEDs + 1 yellow LED · 3 beige + 1 blue resistor · 1 button · 1 capacitor 4.7 µF</p></div></header>
<div class="cols">
<div>
<h2>Your parts and what each one does</h2>
<table><tr><th>Part</th><th>Job in SolarSense</th><th>Direction</th></tr>{parts_rows}</table>
<h2>How the breadboard connects</h2>
<ul>
<li>Each <b>column of 5 holes</b> is one connection: a–e together, f–j together. The middle gap separates them.</li>
<li>The long <b>+ / − rails</b> at the top and bottom run along the whole board. We only use the <b>bottom − rail</b> (GND).</li>
<li><b>Go by the colours printed on your breadboard</b>, not by position: − is the row next to the <b>blue</b> line, + the row next to the <b>red</b> line. On this board the bottom <b>− rail is the outer row</b>; the + rail (next to row j) stays empty.</li>
<li>Two legs in the same column of 5 = connected. Never put two different pins in the same column.</li>
<li>The silver can marked <b>ESP8266MOD</b> is the Wi-Fi chip. The board around it adds the USB plug and the pins printed <b>D0…D8, G, 3V</b>: always follow those printed names, not the position in the drawing.</li>
<li>In the drawings, each step shows the new parts in full colour and the earlier steps faded.</li>
</ul>
</div>
<div>
<h2>Check the resistor values first</h2>
<p style="font-size:11px;margin:2px 0 6px">Read the colour bands from the end that has <b>no gap</b> (the gold/brown tolerance band is last).
Beige = usually 4 bands, blue = usually 5 bands.</p>
<table><tr><th>Value</th><th>4 bands (beige)</th><th>5 bands (blue)</th></tr>{code_rows}</table>
<ul>
<li>For the LEDs: <b>100 – 470 Ω</b> is ideal. White LEDs need about 3 V and the pins give 3.3 V, so they glow
dimmer than the yellow one. Put the <b>smallest</b> beige resistors on the white LEDs.</li>
<li>For the button: the blue one is fine up to <b>10 kΩ</b>.</li>
</ul>
<div class="warn"><b>Never</b> connect 3V, VIN or 5 V to a D pin or straight to G. Work with the USB unplugged.
If the board gets hot, unplug it immediately: something is shorted.</div>
</div></div>{foot(1)}</div>"""]

for i, (title, uses, todo, tip) in enumerate(STEPS, start=1):
    lis = "".join(f"<li>{t}</li>" for t in todo)
    box = "warn" if i == 6 else "tip"
    pages.append(f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1><span class="num">{i}</span> {title}</h1>
<p>Step {i} of {len(STEPS)} · you need: {uses}</p></div></header>
<div class="row"><div class="canvas">{svg(i)}</div>
<div class="side"><h3>Do this</h3><ol>{lis}</ol><div class="{box}">{tip}</div></div></div>{foot(i + 1)}</div>""")

pages.append(f"""<div class="page full">
<header><img src="{LOGO}" alt=""><div><h1>Finished – check, power on, test</h1>
<p>The complete circuit: 6 wires, 4 resistors, 3 LEDs, 1 button, 1 capacitor</p></div></header>
<div class="canvas" style="margin-top:8px">{svg(99)}</div>
<div class="cols">
<div><h2>Before plugging the USB</h2><ul>
<li>Each LED: long leg on the resistor side (j4, j10, j16), short leg in the − rail.</li>
<li>Capacitor: long leg in j22, stripe side in the − rail.</li>
<li>G goes to the − rail; nothing goes to 3V or VIN.</li>
</ul></div>
<div><h2>What you should see</h2><ul>
<li><b>Start-up:</b> white 1 → yellow → white 2 flash once each, then the board connects to the Wi-Fi.</li>
<li><b>Button:</b> each press toggles <b>white 1</b> (on = armed). The FLASH button on the board stops an alarm.</li>
<li><b>Yellow</b> blinks when the camera sees someone and stays on when the detection is confirmed.</li>
<li><b>Alarm:</b> white 2 blinks fast, white 1 and yellow blink in turn. An LED stays off? Turn it round.</li>
</ul></div></div>{foot(TOTAL)}</div>""")

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>SolarSense – ESP8266 wiring step by step</title>
<style>{CSS}</style></head><body>{"".join(pages)}</body></html>"""
(HERE / "wiring_steps.html").write_text(html, encoding="utf-8")
print("wrote", HERE / "wiring_steps.html")
