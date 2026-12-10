#!/usr/bin/env python3
"""SolarSense wiring guide – ESP8266 board OFF the breadboard, FEMALE–MALE wires only (no male–male needed).
Each board pin -> 1 female–male wire (female end on the board pin, male end in a breadboard hole).
HC-SR04 off the breadboard on 4 female–male wires. Parts: green D1, yellow D2, red D5, button D7,
passive buzzer D8, HC-SR04 TRIG D0 / ECHO D6 (1 kΩ in series) / VCC VIN / GND.

  python3 docs/wiring_src/build_wiring_fm.py
  google-chrome --headless --no-pdf-header-footer --print-to-pdf=docs/SolarSense_ESP8266_Wiring_FemaleMale.pdf \
      docs/wiring_src/wiring_fm.html
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = 16
NCOL = 63                    # full-size breadboard (830 holes): columns 1–63
BX, BY = 70, 80
COL0 = BX + 34
ROW = {r: BY + 62 + i * P for i, r in enumerate("abcde")}
ROW.update({r: BY + 62 + (7 + i) * P for i, r in enumerate("fghij")})
RAIL = {"top+": BY + 16, "top-": BY + 32, "bot+": ROW["j"] + 30, "bot-": ROW["j"] + 46}
BW = 34 + (NCOL - 1) * P + 40
BH = RAIL["bot-"] + 16 - BY
GAP = (ROW["e"] + ROW["f"]) / 2


def cx(c):
    return COL0 + (c - 1) * P


# board pins: column -> name (antenna end at column 15, USB at column 1)
BOTTOM = {15 - i: n for i, n in enumerate(["D0", "D1", "D2", "D3", "D4", "3V3", "G", "D5", "D6", "D7", "D8", "RX", "TX", "G", "3V3"])}
TOP = {15 - i: n for i, n in enumerate(["A0", "RSV", "RSV", "SD3", "SD2", "SD1", "CMD", "SD0", "CLK", "GND", "3V3", "EN", "RST", "GND", "VIN"])}

items = []
cur = [0]


def A(s):
    items.append((cur[0], s))


def rail_has_hole(c):
    return c % 6 != 0


# ------------------------------------------------------------------ breadboard
def breadboard():
    A(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="6" fill="#f2efe6" stroke="#d8d2c0"/>')
    A(f'<rect x="{BX}" y="{ROW["e"] + 8}" width="{BW}" height="{ROW["f"] - ROW["e"] - 16}" fill="#e6e1d3"/>')
    for key, color, off in (("top+", "#d63a2f", -9), ("top-", "#2f6fd6", 9), ("bot+", "#d63a2f", -9), ("bot-", "#2f6fd6", 9)):
        y = RAIL[key]
        tint = "#fbe3e0" if "+" in key else "#dfe9fb"
        A(f'<rect x="{BX + 20}" y="{y - 6}" width="{BW - 40}" height="12" rx="3" fill="{tint}"/>')
        A(f'<line x1="{BX + 12}" y1="{y + off}" x2="{BX + BW - 12}" y2="{y + off}" stroke="{color}" stroke-width="1.5"/>')
        sign = "+" if "+" in key else "−"
        A(f'<text x="{BX + 7}" y="{y + 4}" class="rl" fill="{color}">{sign}</text>')
        A(f'<text x="{BX + BW - 15}" y="{y + 4}" class="rl" fill="{color}">{sign}</text>')
        for c in range(1, NCOL + 2):
            if rail_has_hole(c):
                A(f'<rect x="{cx(c) - 2.6}" y="{y - 2.6}" width="5.2" height="5.2" rx="1" class="h"/>')
    for r, y in ROW.items():
        A(f'<text x="{COL0 - 20}" y="{y + 3.5}" class="lab">{r}</text>')
        A(f'<text x="{cx(NCOL) + 14}" y="{y + 3.5}" class="lab">{r}</text>')
        for c in range(1, NCOL + 1):
            A(f'<rect x="{cx(c) - 2.6}" y="{y - 2.6}" width="5.2" height="5.2" rx="1" class="h"/>')
    for c in (1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 63):
        A(f'<text x="{cx(c)}" y="{ROW["a"] - 9}" class="lab" text-anchor="middle">{c}</text>')
        A(f'<text x="{cx(c)}" y="{ROW["j"] + 14}" class="lab" text-anchor="middle">{c}</text>')



def wire(points, color, label=None, lx=0, ly=0, anchor="start"):
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    A(f'<path d="{d}" fill="none" stroke="#00000035" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" transform="translate(1,1.5)"/>')
    A(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round"/>')
    for x, y in (points[0], points[-1]):
        A(f'<circle cx="{x}" cy="{y}" r="3.4" fill="{color}" stroke="#fff" stroke-width="1"/>')
    if label:
        A(f'<text x="{lx}" y="{ly}" class="wl" fill="{color}" text-anchor="{anchor}">{label}</text>')


def resistor(c1, c2, row, bands):
    x1, x2, y = cx(c1), cx(c2), ROW[row]
    A(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#8d8d8d" stroke-width="2"/>')
    m = (x1 + x2) / 2
    A(f'<rect x="{m - 16}" y="{y - 5.5}" width="32" height="11" rx="5" fill="#d9c08c" stroke="#a98d55"/>')
    for i, bc in enumerate(bands):
        A(f'<rect x="{m - 11 + i * 5.6}" y="{y - 5.5}" width="2.8" height="11" fill="{bc}"/>')
    for x in (x1, x2):
        A(f'<circle cx="{x}" cy="{y}" r="2.4" fill="#777"/>')


def led(c, col, dark, label, sub):
    """Long leg (+) in j<c>; short leg (−) passes between the + holes into the − rail under column c+1."""
    xa, xc = cx(c), cx(c + 1)
    m = (xa + xc) / 2
    rim = ROW["i"] + 2
    A(f'<path d="M{xa} {ROW["j"]} L{xa} {rim}" stroke="#8d8d8d" stroke-width="2"/>')
    A(f'<path d="M{xc} {rim} L{xc} {ROW["j"] + 7} L{xc + P / 2} {ROW["j"] + 14} L{xc + P / 2} {RAIL["bot-"] - 7} L{xc} {RAIL["bot-"]}" fill="none" stroke="#8d8d8d" stroke-width="2"/>')
    A(f'<path d="M{m - 11} {rim} L{m - 11} {rim - 15} A11 11 0 0 1 {m + 11} {rim - 15} L{m + 11} {rim} Z" fill="{col}" stroke="{dark}" stroke-width="1.5"/>')
    A(f'<path d="M{m - 13} {rim} h26 v3.5 h-23 z" fill="{dark}"/>')
    A(f'<ellipse cx="{m - 4}" cy="{rim - 17}" rx="3" ry="5" fill="#ffffffaa"/>')
    for x, y in ((xa, ROW["j"]), (xc, RAIL["bot-"])):
        A(f'<circle cx="{x}" cy="{y}" r="2.4" fill="#777"/>')
    A(f'<text x="{xa - 4}" y="{ROW["j"] + 11}" class="leg" text-anchor="end">+</text>')
    A(f'<text x="{xc - 5}" y="{RAIL["bot-"] - 5}" class="leg" text-anchor="end">−</text>')
    A(f'<text x="{m - 14}" y="{ROW["a"] + 14}" class="cl" text-anchor="middle" fill="{dark}">{label}</text>')
    A(f'<text x="{m - 14}" y="{ROW["a"] + 27}" class="cl2" text-anchor="middle">{sub}</text>')



BANDS = {"100": ("#7a4a1e", "#111", "#7a4a1e", "#c9a227"),
         "1k": ("#7a4a1e", "#111", "#d02a1e", "#c9a227")}
WC = {"D0": "#13a3a3", "D1": "#2e9e4f", "D2": "#c99a00", "G": "#222", "D5": "#d63a2f", "D6": "#8a5cc7",
      "D7": "#2f6fd6", "D8": "#e8762b", "RX": "#d63a2f", "VIN": "#e0457b", "GND2": "#555", "ECHO": "#5b6bd6"}

# ---------------------------------------------------------------- board (off the breadboard, below it)
# USB to the RIGHT, module face up: the row of D pins faces the breadboard.
TOPPINS = ["D0", "D1", "D2", "D3", "D4", "3V3", "G", "D5", "D6", "D7", "D8", "RX", "TX", "G", "3V3"]
BOTPINS = ["A0", "RSV", "RSV", "SD3", "SD2", "SD1", "CMD", "SD0", "CLK", "GND", "3V3", "EN", "RST", "GND", "VIN"]
PC0 = 4                                  # board pin i sits under breadboard column PC0 + i (same 2.54 mm pitch)
YT = RAIL["bot-"] + 74                   # D-pin row
YB = YT + 9 * P                          # other pin row
USED_T = {"D0", "D1", "D2", "G", "D5", "D6", "D7", "D8", "RX"}
USED_B = {13: "GND", 14: "VIN"}


def px(i):
    return cx(PC0 + i)


def board():
    x0, x1 = px(0) - 18, px(14) + 18
    A(f'<rect x="{x1 - 6}" y="{(YT + YB) / 2 - 14}" width="50" height="28" rx="3" fill="#b9bec4" stroke="#7d848b"/>')
    A(f'<text x="{x1 + 50}" y="{(YT + YB) / 2 + 4}" class="lab">USB</text>')
    A(f'<rect x="{x0}" y="{YT - 14}" width="{x1 - x0}" height="{YB - YT + 28}" rx="7" fill="#1f2a36" stroke="#0e151d" stroke-width="2"/>')
    A(f'<rect x="{px(0.6)}" y="{YT + 18}" width="{px(6.2) - px(0.6)}" height="{YB - YT - 36}" rx="3" fill="#c7ccd1" stroke="#9aa1a8"/>')
    A(f'<text x="{(px(0.6) + px(6.2)) / 2}" y="{(YT + YB) / 2}" class="chip" text-anchor="middle">ESP8266MOD</text>')
    A(f'<text x="{(px(0.6) + px(6.2)) / 2}" y="{(YT + YB) / 2 + 13}" class="chip2" text-anchor="middle">module face up</text>')
    A(f'<text x="{px(10.3)}" y="{(YT + YB) / 2 - 2}" class="title-b" text-anchor="middle">ESP8266</text>')
    A(f'<text x="{px(10.3)}" y="{(YT + YB) / 2 + 11}" class="chip2" text-anchor="middle" fill="#c9d3dd">not in the breadboard</text>')
    A(f'<text x="{x0 + 6}" y="{YT + 30}" class="pin">antenna end</text>')
    for row, names, y, ly in (("T", TOPPINS, YT, YT + 17), ("B", BOTPINS, YB, YB - 11)):
        for i, n in enumerate(names):
            u = (row == "T" and n in USED_T and not (n == "G" and i == 13)) or (row == "B" and i in USED_B)
            x = px(i)
            A(f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" rx="1" fill="{"#ffd84a" if u else "#b89a3a"}" stroke="#6b5a1f"/>')
            A(f'<circle cx="{x}" cy="{y}" r="2.2" fill="#3a2f10"/>')
            A(f'<text x="{x}" y="{ly}" class="pin{" used" if u else ""}" text-anchor="middle">{n}</text>')


def fem(x, y, color):
    """female end of a female–male wire pushed onto a board/sensor pin"""
    A(f'<rect x="{x - 4.5}" y="{y - 4.5}" width="9" height="9" rx="1.5" fill="#111" stroke="{color}" stroke-width="1.6"/>')


breadboard()
cur[0] = 1
board()

TI = {n: i for i, n in enumerate(TOPPINS) if not (n == "G" and i == 13) and not (n == "3V3" and i == 14)}


def up_wire(step, pin, target_col, lane_no, end_y=None, color=None):
    """board D-row pin -> lane -> target column, male end in row j (or end_y)"""
    cur[0] = step
    x, col = px(TI[pin]), color or WC[pin]
    ly = RAIL["bot-"] + 16 + lane_no * 6
    end_y = end_y or ROW["j"]
    wire([(x, YT), (x, ly), (cx(target_col), ly), (cx(target_col), end_y)], col)
    fem(x, YT, col)


def chain(step, pin, X, lane_no, res, col, dark, label, sub):
    up_wire(step, pin, X, lane_no)
    resistor(X, X + 3, "g", BANDS[res])
    A(f'<text x="{cx(X + 1.5)}" y="{ROW["h"] + 4}" class="tiny" text-anchor="middle">{res.replace("k", " k")}Ω</text>')
    led(X + 3, col, dark, label, sub)


# lanes: leftmost pin = highest lane (no crossings)
LANE = {"D0": 8, "D1": 7, "D2": 6, "G": 5, "D5": 4, "D6": 3, "D7": 2, "D8": 1, "RX": 0}

up_wire(2, "G", 19, LANE["G"], RAIL["bot-"])                          # G -> − rail
chain(3, "D1", 7, LANE["D1"], "1k", "#5fd37a", "#1f7a3a", "GREEN", "D1 · armed")
chain(4, "D2", 13, LANE["D2"], "1k", "#ffd21f", "#b08a00", "YELLOW", "D2 · presence")
chain(5, "RX", 21, LANE["RX"], "1k", "#ff5a4a", "#a3231a", "RED", "RX · alarm")

# button across the gap (e37 e39 f37 f39): D7 -> j37 ; board GND (bottom row) -> a39
up_wire(6, "D7", 37, LANE["D7"])
gx = px(13)
gl = YB + 22
wire([(gx, YB), (gx, gl), (cx(47.5), gl), (cx(47.5), ROW["a"] - 12), (cx(39), ROW["a"] - 12), (cx(39), ROW["a"])], WC["GND2"])
fem(gx, YB, WC["GND2"])
b1, b2 = cx(37), cx(39)
A(f'<rect x="{b1 - 6}" y="{ROW["e"] - 5}" width="{b2 - b1 + 12}" height="{ROW["f"] - ROW["e"] + 10}" rx="3" fill="#2b2f33" stroke="#111"/>')
A(f'<circle cx="{(b1 + b2) / 2}" cy="{GAP}" r="9" fill="#555c63" stroke="#111" stroke-width="2"/>')
for x in (b1, b2):
    for y in (ROW["e"], ROW["f"]):
        A(f'<circle cx="{x}" cy="{y}" r="2.4" fill="#bbb"/>')
A(f'<text x="{cx(38)}" y="{ROW["b"] + 2}" class="cl" text-anchor="middle" fill="#1d4d9e">BUTTON</text>')
A(f'<text x="{cx(38)}" y="{ROW["b"] + 14}" class="cl2" text-anchor="middle">D7 · arm / alarm off</text>')

# buzzer: D8 -> j42, 100 Ω g42–g45, buzzer + j45, − into the rail under column 46
up_wire(7, "D8", 42, LANE["D8"])
resistor(42, 45, "g", BANDS["100"])
A(f'<text x="{cx(43.5)}" y="{ROW["h"] + 4}" class="tiny" text-anchor="middle">100 Ω</text>')
xa, xc = cx(45), cx(48)
m = (xa + xc) / 2
for x in (xa, xc):
    A(f'<path d="M{x} {ROW["j"]} L{x} {ROW["h"]}" stroke="#8d8d8d" stroke-width="2"/>')
    A(f'<circle cx="{x}" cy="{ROW["j"]}" r="2.4" fill="#777"/>')
A(f'<circle cx="{m}" cy="{ROW["h"] - 4}" r="20" fill="#1b1b1b" stroke="#000" stroke-width="1.5"/>')
A(f'<circle cx="{m}" cy="{ROW["h"] - 4}" r="4" fill="#555"/>')
up_wire(7, "D5", 48, LANE["D5"])
A(f'<text x="{m}" y="{ROW["a"] + 14}" class="cl" text-anchor="middle" fill="#a8521a">BUZZER</text>')
A(f'<text x="{m}" y="{ROW["a"] + 27}" class="cl2" text-anchor="middle">between D8 and D5</text>')

# ---- HC-SR04 off the breadboard, above it. Columns: VCC 1 (VIN j1), TRIG 3 (D0 j3), ECHO 27 (1 kΩ g27–g30, D6 j30), GND -> rail 31
cur[0] = 8
sx = cx(15)
top = BY - 120
A(f'<rect x="{sx - 50}" y="{top}" width="100" height="58" rx="3" fill="#1f5fa8" stroke="#123c6b" stroke-width="1.5"/>')
for dx in (-25, 25):
    A(f'<circle cx="{sx + dx}" cy="{top + 24}" r="18" fill="#c7ccd1" stroke="#7d848b" stroke-width="2"/>')
    A(f'<circle cx="{sx + dx}" cy="{top + 24}" r="12.5" fill="#3b3f44"/>')
    A(f'<circle cx="{sx + dx}" cy="{top + 24}" r="12.5" fill="url(#mesh)" opacity="0.6"/>')
A(f'<text x="{sx + 58}" y="{top + 20}" class="cl" fill="#123c6b">HC-SR04 – NOT in the breadboard</text>')
A(f'<text x="{sx + 58}" y="{top + 33}" class="cl2">female end of each wire on a sensor pin</text>')
PX = [sx - 27 + 18 * i for i in range(4)]
for x, n in zip(PX, ("VCC", "TRIG", "ECHO", "GND")):
    A(f'<text x="{x}" y="{top + 51}" class="spin" text-anchor="middle">{n}</text>')
    A(f'<rect x="{x - 1.5}" y="{top + 58}" width="3" height="6" fill="#c9a227"/>')
yp = top + 68
SC = {"VCC": WC["VIN"], "TRIG": WC["D0"], "ECHO": WC["ECHO"], "GND": WC["G"]}
wire([(PX[0], yp), (PX[0], BY - 26), (cx(1), BY - 26), (cx(1), ROW["f"])], SC["VCC"])
wire([(PX[1], yp), (PX[1], BY - 16), (cx(3), BY - 16), (cx(3), ROW["f"])], SC["TRIG"])
wire([(PX[3], yp), (PX[3], BY - 26), (cx(31), BY - 26), (cx(31), RAIL["bot-"])], SC["GND"])
wire([(PX[2], yp), (PX[2], BY - 16), (cx(27), BY - 16), (cx(27), ROW["f"])], SC["ECHO"])
for x, n in zip(PX, ("VCC", "TRIG", "ECHO", "GND")):
    fem(x, yp, SC[n])
for i, (t, c) in enumerate((("VCC → f1", SC["VCC"]), ("TRIG → f3", SC["TRIG"]), ("ECHO → f27", SC["ECHO"]), ("GND → − rail (31)", "#222"))):
    A(f'<text x="{sx + 58 + (i % 2) * 90}" y="{top + 47 + (i // 2) * 12}" class="wl" fill="{c}">{t}</text>')

cur[0] = 9   # board side of the sensor: VIN -> j1, D0 -> j3, D6 -> j30 through the 1 kΩ
vx = px(14)
vl = YB + 32
wire([(vx, YB), (vx, vl), (cx(-1.2), vl), (cx(-1.2), ROW["j"] + 8), (cx(1), ROW["j"] + 8), (cx(1), ROW["j"])], WC["VIN"])
fem(vx, YB, WC["VIN"])
up_wire(9, "D0", 3, LANE["D0"])
up_wire(9, "D6", 30, LANE["D6"])
resistor(27, 30, "g", BANDS["1k"])
A(f'<text x="{cx(28.5)}" y="{ROW["h"] + 4}" class="tiny" text-anchor="middle">1 kΩ</text>')
A(f'<text x="{cx(28.5)}" y="{ROW["a"] + 14}" class="cl" text-anchor="middle" fill="#5b6bd6">ECHO → D6</text>')
A(f'<text x="{cx(2)}" y="{ROW["a"] + 14}" class="cl" text-anchor="middle" fill="#13a3a3">5V · TRIG</text>')
cur[0] = 0

DEFS = ('<defs><pattern id="mesh" width="3" height="3" patternUnits="userSpaceOnUse">'
        '<circle cx="1.5" cy="1.5" r="0.7" fill="#9aa1a8"/></pattern></defs>')
VB = (BX - 40, BY - 128, cx(51.5) - (BX - 40), YB + 46 - (BY - 128))   # columns 51–63 stay empty: cropped


def svg(step):
    parts = []
    for s, el in items:
        if s > step and step != 99:
            continue
        if step != 99 and 1 < s < step:
            el = f'<g opacity="0.3">{el}</g>'
        parts.append(el)
    return f'<svg viewBox="{" ".join(map(str, VB))}" xmlns="http://www.w3.org/2000/svg">{DEFS}{"".join(parts)}</svg>'


LOGO = "../../dashboard/solarsense_shield_radar_logo.png"
FM = "female–male wire"
STEPS = [
    ("Board next to the breadboard", "the ESP8266 board", [
        "The board stays <b>out of the breadboard</b>, just below it, module (silver can) face up, "
        "<b>USB to the right</b> – so the row of pins <b>D0 … D8</b> faces the breadboard.",
        "Every wire in this guide is a <b>female–male</b> wire: the <b>female</b> end (socket) is pushed onto a board pin "
        "(or a sensor pin), the <b>male</b> end goes into a breadboard hole.",
        "Read the pin names printed on <b>your</b> board, next to each pin.",
    ], "No male–male wire is needed. You need <b>15 female–male wires</b> in total."),
    ("Ground", f"1 {FM}", [
        "Board pin <b>G</b> (in the D row, between 3V3 and D5) → the <b>blue − rail</b> at the bottom, column 19.",
    ], "Everything that needs ground (LEDs, buzzer, HC-SR04) goes into this blue rail. The red + rail stays empty."),
    ("Green LED · “ARMED” on D1", f"1 {FM} · 1 resistor · green LED", [
        "Board pin <b>D1</b> → hole <b>j7</b>.",
        "Resistor from <b>g7</b> to <b>g10</b>.",
        "Green LED: <b>long leg (+)</b> in <b>j10</b>, <b>short leg (−)</b> in the <b>blue − rail</b> under column 11.",
    ], "Any resistor from 100 Ω to 1 kΩ works for an LED; a bigger value only makes it dimmer."),
    ("Yellow LED · “PRESENCE” on D2", f"1 {FM} · 1 resistor · yellow LED", [
        "Board pin <b>D2</b> → hole <b>j13</b>.",
        "Resistor from <b>g13</b> to <b>g16</b>.",
        "Yellow LED: long leg (+) in <b>j16</b>, short leg (−) in the <b>blue − rail</b> under column 17.",
    ], "Lights while the camera sees someone or something is in front of the HC-SR04."),
    ("Red LED · “ALARM” on RX", f"1 {FM} · 1 resistor · red LED", [
        "Board pin <b>RX</b> → hole <b>j21</b>.",
        "Resistor from <b>g21</b> to <b>g24</b>.",
        "Red LED: long leg (+) in <b>j24</b>, short leg (−) in the <b>blue − rail</b> under column 25.",
    ], "Only this LED flashes during an alarm. RX works as an LED pin: the board only sends on the serial port."),
    ("Button on D7", f"2 {FM}s · push button", [
        "Button <b>across the middle gap</b>: legs in <b>e37, e39, f37, f39</b>.",
        "Board pin <b>D7</b> → hole <b>j37</b>.",
        "Board pin <b>GND</b> on the <b>other</b> row of pins (the one next to VIN … second from the USB end) → hole <b>a39</b>.",
    ], "Press = arm / disarm. Press during an alarm = alarm off."),
    ("Passive buzzer between D8 and D5", f"2 {FM}s · 100 Ω · buzzer", [
        "Board pin <b>D8</b> → hole <b>j42</b>; <b>100 Ω</b> resistor from <b>g42</b> to <b>g45</b>.",
        "Buzzer legs in <b>j45</b> and <b>j48</b> (either way round).",
        "Board pin <b>D5</b> → hole <b>j48</b>. Nothing to GND.",
    ], "D8 and D5 switch in opposite directions (“push-pull”): twice the swing of one pin against GND, much louder."),
    ("HC-SR04 sensor (off the breadboard)", f"4 {FM}s", [
        "Female ends on the 4 sensor pins – read the labels printed on the sensor.",
        "<b>VCC</b> → hole <b>f1</b> &nbsp;·&nbsp; <b>TRIG</b> → hole <b>f3</b>.",
        "<b>ECHO</b> → hole <b>f27</b> &nbsp;·&nbsp; <b>GND</b> → the <b>blue − rail</b> (column 31).",
    ], "Point the two “eyes” at the area to watch."),
    ("Board side of the sensor", f"3 {FM}s · 1 kΩ", [
        "Board pin <b>VIN</b> (corner pin at the USB end, far row) → hole <b>j1</b>: 5 V for the sensor.",
        "Board pin <b>D0</b> → hole <b>j3</b> (TRIG).",
        "<b>1 kΩ</b> resistor from <b>g27</b> to <b>g30</b>, then board pin <b>D6</b> → hole <b>j30</b>.",
    ], "The 1 kΩ protects D6 from the sensor's 5 V ECHO. Never connect ECHO to D6 without it. "
       "VIN gives 5 V only when the USB cable is plugged in."),
]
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
.canvas { background: #fbfbfb; background-image: radial-gradient(#d7dbe0 1px, transparent 1px);
          background-size: 14px 14px; border: 1px solid #dde1e6; border-radius: 6px; margin-top: 8px; }
.canvas svg { width: 100%; height: auto; display: block; }
.steps { display: grid; grid-template-columns: 1.5fr 1fr; gap: 16px; margin-top: 8px; }
.steps ol { margin: 0; padding-left: 20px; font-size: 12px; line-height: 1.45; }
.steps ol li { margin-bottom: 4px; }
.tip { background: #eef5ff; border-left: 4px solid #2f6fd6; padding: 8px 10px; font-size: 11px; line-height: 1.45; }
.warn { background: #fff1ef; border-left: 4px solid #d63a2f; padding: 8px 10px; font-size: 11px; margin-top: 10px; line-height: 1.45; }
.h { fill: #4b4b4b; }
.lab { font-size: 8.5px; fill: #8b8576; }
.rl { font-size: 12px; font-weight: bold; }
.pin { font-size: 6.6px; fill: #d5dde6; font-family: "DejaVu Sans Mono", monospace; }
.pin.used { fill: #ffe27a; font-weight: bold; }
.chip { font-size: 11px; font-weight: bold; fill: #39414a; }
.chip2 { font-size: 7.5px; fill: #4f5862; }
.title-b { font-size: 10px; fill: #fff; font-weight: bold; }
.wl, .cl, .cl2, .leg, .tiny, .railtag { paint-order: stroke; stroke: #f7f5ee; stroke-width: 3px; stroke-linejoin: round; }
.wl { font-size: 10px; font-weight: bold; }
.cl { font-size: 9.5px; font-weight: bold; }
.cl2 { font-size: 7.5px; fill: #5a6673; }
.leg { font-size: 9px; font-weight: bold; fill: #333; }
.tiny { font-size: 7.5px; fill: #6b6457; }
.railtag { font-size: 8.5px; font-weight: bold; }
h2 { font-size: 14px; margin: 10px 0 5px; }
table { border-collapse: collapse; width: 100%; font-size: 11px; }
td, th { border-bottom: 1px solid #e3e6ea; padding: 4px 7px; text-align: left; vertical-align: top; }
th { background: #1f2a36; color: #fff; font-weight: normal; }
.cols { display: grid; grid-template-columns: 1.1fr 1fr; gap: 18px; }
ul { margin: 4px 0; padding-left: 18px; font-size: 11.5px; line-height: 1.5; }
.foot { position: absolute; bottom: 0; right: 0; font-size: 9px; color: #8a949e; }
"""

CSS += """
.spin { font-size: 6.2px; fill: #fff; font-weight: bold; font-family: "DejaVu Sans Mono", monospace; }
.p1 h2 { margin: 6px 0 3px; font-size: 13px; }
.p1 .canvas svg { height: 96mm; width: auto; margin: 0 auto; }
.p1 td, .p1 th { padding: 2px 6px; font-size: 9.5px; }
.p1 .tip, .p1 .warn { padding: 5px 8px; font-size: 9.5px; margin-top: 6px; }
"""
CSS += """
.page .canvas svg { height: 118mm; width: auto; margin: 0 auto; }
.p1 .canvas svg { height: 98mm; }
"""

PARTS = [
    ("Female–male wires ×15", "11 from board pins, 4 from the HC-SR04", "female end on the pin"),
    ("Male–male wires", "none needed", ""),
    ("LEDs green, yellow, red", "D1 armed · D2 presence · RX alarm", "long leg = +"),
    ("Resistors ×5", "3 LEDs (100 Ω–1 kΩ), buzzer 100 Ω, ECHO 1 kΩ", "no direction"),
    ("Push button", "D7: arm / alarm off", "across the gap"),
    ("HC-SR04", "tripwire, off the breadboard", "needs VIN 5 V"),
    ("Passive buzzer", "between D8 and D5", "either way round"),
]
parts_rows = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in PARTS)
CONN = [("D0", "j3", "TRIG"), ("D1", "j7", "green"), ("D2", "j13", "yellow"), ("G", "− rail 19", "ground"),
        ("RX", "j21", "red"), ("D5", "j48", "buzzer leg 2"), ("D6", "j30", "ECHO via 1 kΩ"), ("D7", "j37", "button"), ("D8", "j42", "buzzer"),
        ("GND (far row)", "a39", "button"), ("VIN (far row)", "j1", "HC-SR04 5 V")]
conn_rows = "".join(f"<tr><td><b>{a}</b></td><td><b>{b}</b></td><td>{c}</td></tr>" for a, b, c in CONN)
TOTAL = 2 + len(STEPS)


def foot(n):
    return f'<div class="foot">SolarSense · PFM IoT – Groupe 5 – FSSM Marrakech · page {n}/{TOTAL}</div>'


pages = [f"""<div class="page p1">
<header><img src="{LOGO}" alt=""><div><h1>SolarSense – wiring with female–male wires (board off the breadboard)</h1>
<p>ESP8266 next to the breadboard · 15 female–male wires · green / yellow / red LED · button · HC-SR04 · passive buzzer</p></div></header>
<div class="canvas">{svg(99)}</div>
<div class="cols">
<div><h2>Your parts</h2><table><tr><th>Part</th><th>Job</th><th>Note</th></tr>{parts_rows}</table></div>
<div><h2>Board pin → breadboard hole</h2><table><tr><th>Board pin</th><th>Hole</th><th>For</th></tr>{conn_rows}</table>
<div class="warn"><b>Never</b> join VIN or 3V3 to G/GND. Wire with the USB unplugged. Keep D3 and D4 free.</div></div>
</div>{foot(1)}</div>"""]
for i, (title, uses, todo, tip) in enumerate(STEPS, start=1):
    lis = "".join(f"<li>{t}</li>" for t in todo)
    pages.append(f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1><span class="num">{i}</span> {title}</h1>
<p>Step {i} of {len(STEPS)} · you need: {uses}</p></div></header>
<div class="canvas">{svg(i)}</div>
<div class="steps"><ol>{lis}</ol><div class="tip">{tip}</div></div>{foot(i + 1)}</div>""")
pages.append(f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1>Finished – check, power on, test</h1>
<p>15 female–male wires · 5 resistors · 3 LEDs · button · HC-SR04 · buzzer</p></div></header>
<div class="canvas">{svg(99)}</div>
<div class="cols">
<div><h2>Before plugging the USB</h2><ul>
<li>Every LED / buzzer: + leg in row j, other leg in the <b>blue</b> rail. Nothing in the red rail.</li>
<li>ECHO reaches D6 <b>only through the 1 kΩ</b> (g27–g30).</li>
<li>Female ends pushed fully onto the pins – a loose socket = no contact.</li>
</ul></div>
<div><h2>What you should see</h2><ul>
<li><b>Start-up:</b> green → yellow → red flash once, short beep. Keep the space in front of the HC-SR04 empty for 2 s.</li>
<li><b>Hand 20 cm in front of the sensor for ½ s:</b> yellow on; armed → red flashes + siren.</li>
<li><b>Button</b> during the alarm stops it; otherwise it arms / disarms (green).</li>
</ul></div></div>{foot(TOTAL)}</div>""")
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>SolarSense – female–male wiring</title>
<style>{CSS}</style></head><body>{"".join(pages)}</body></html>"""
(HERE / "wiring_fm.html").write_text(html, encoding="utf-8")
print("wrote", HERE / "wiring_fm.html")
