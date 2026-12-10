#!/usr/bin/env python3
"""Step-by-step wiring guide of the SolarSense station, with the ESP8266 board (ESP8266MOD module,
narrow NodeMCU-type, CP2102) PLUGGED INTO the breadboard and MALE–MALE jumper wires.

Board straddles the middle gap: its pins go in rows b and i, columns 1–15, USB to the left,
antenna to the right, D pins on the bottom side.  Free holes left: row a (top) and row j (bottom).
Bottom rails on the user's breadboard: + (red) next to row j, − (blue) outer row.

  python3 docs/wiring_src/build_wiring_steps.py
  google-chrome --headless --no-pdf-header-footer --print-to-pdf=docs/SolarSense_ESP8266_Wiring_Steps.pdf \
      docs/wiring_src/wiring_steps.html
Other versions: build_wiring_steps_female.py (female wires, board off the breadboard),
build_wiring_steps_breadboard.py (board off the breadboard, rails).
Pins = firmware/solarsense_node (ESP8266): D1 "armed", D2 "presence", D5 "alarm", D7 ARM button.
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
    A(f'<text x="{cx(NCOL) - 4}" y="{RAIL["bot-"] + 24}" class="railtag" fill="#2f6fd6" text-anchor="end">bottom − rail (blue line, outer row) = GND</text>')


USED = {("B", 14), ("B", 13), ("B", 8), ("B", 6), ("B", 9), ("T", 6)}


def board():
    x0, x1 = cx(1) - 11, cx(15) + 11
    y0, y1 = ROW["b"] - 9, ROW["i"] + 9
    A(f'<rect x="{x0 - 44}" y="{(y0 + y1) / 2 - 13}" width="50" height="26" rx="3" fill="#b9bec4" stroke="#7d848b"/>')   # USB
    A(f'<text x="{x0 - 46}" y="{(y0 + y1) / 2 + 26}" class="lab" text-anchor="start">USB</text>')
    A(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="6" fill="#1f2a36" stroke="#0e151d" stroke-width="2"/>')
    # module + antenna at the right end
    A(f'<rect x="{cx(8) - 4}" y="{ROW["c"] - 4}" width="{cx(13.4) - cx(8) + 8}" height="{ROW["h"] - ROW["c"] + 8}" rx="3" fill="#c7ccd1" stroke="#9aa1a8"/>')
    A(f'<text x="{(cx(8) + cx(13.4)) / 2}" y="{GAP - 2}" class="chip" text-anchor="middle">ESP8266MOD</text>')
    A(f'<text x="{(cx(8) + cx(13.4)) / 2}" y="{GAP + 11}" class="chip2" text-anchor="middle">module face up</text>')
    A(f'<path d="M{cx(14.1)} {ROW["c"]} v{ROW["h"] - ROW["c"]} M{cx(14.1)} {ROW["c"]} h8 v10 h-8 v10 h8 v10 h-8 v10 h8 v10 h-8 v10 h8 v10 h-8 v10 h8" fill="none" stroke="#c9a227" stroke-width="2.2"/>')
    A(f'<text x="{cx(15) + 1}" y="{GAP + 3}" class="pin" text-anchor="middle" transform="rotate(90 {cx(15) + 1} {GAP + 3})">antenna</text>')
    # CP2102 + buttons near the USB end
    A(f'<rect x="{cx(2.5)}" y="{GAP - 12}" width="22" height="22" rx="2" fill="#111"/>')
    A(f'<text x="{cx(2.5) + 11}" y="{GAP + 22}" class="pin" text-anchor="middle" fill="#9bb">CP2102</text>')
    for x, lbl, yy in ((cx(1.2), "RST", ROW["d"]), (cx(1.2), "FLASH", ROW["g"])):
        A(f'<rect x="{x - 8}" y="{yy - 8}" width="16" height="16" rx="2" fill="#c7ccd1" stroke="#888"/>')
        A(f'<circle cx="{x}" cy="{yy}" r="4" fill="#333"/>')
        A(f'<text x="{x + 12}" y="{yy + 3}" class="pin">{lbl}</text>')
    A(f'<text x="{cx(4.6)}" y="{GAP + 3}" class="title-b" text-anchor="middle">ESP8266</text>')
    for row, names, key, ly in (("b", TOP, "T", ROW["b"] + 13), ("i", BOTTOM, "B", ROW["i"] - 8)):
        for c, n in names.items():
            u = (key, c) in USED
            y = ROW[row]
            A(f'<rect x="{cx(c) - 5}" y="{y - 5}" width="10" height="10" rx="1" fill="{"#ffd84a" if u else "#b89a3a"}" stroke="#6b5a1f"/>')
            A(f'<circle cx="{cx(c)}" cy="{y}" r="2.2" fill="#3a2f10"/>')
            A(f'<text x="{cx(c)}" y="{ly}" class="pin{" used" if u else ""}" text-anchor="middle">{n}</text>')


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
         "470": ("#e3c400", "#7d3fb5", "#7a4a1e", "#c9a227"),
         "1k": ("#7a4a1e", "#111", "#d02a1e", "#c9a227")}
WC = {"D1": "#e8762b", "D2": "#c99a00", "D5": "#8a5cc7", "D7": "#2f6fd6", "G": "#222"}

breadboard()
cur[0] = 1
board()

cur[0] = 2   # ground link: G (j9) -> bottom − rail
wire([(cx(9), ROW["j"]), (cx(9), ROW["j"] + 7), (cx(9) + P / 2, ROW["j"] + 14), (cx(9) + P / 2, RAIL["bot-"] - 7), (cx(10), RAIL["bot-"])],
     WC["G"])


def chain(step, pin, pin_col, start, lane_dy, turn_x, res, col, dark, label, sub):
    cur[0] = step
    y_lane = GAP + lane_dy
    pts = [(cx(pin_col), ROW["j"]), (cx(pin_col), ROW["j"] + 8 + abs(lane_dy) / 2), (turn_x, ROW["j"] + 8 + abs(lane_dy) / 2),
           (turn_x, y_lane), (cx(start), y_lane), (cx(start), ROW["f"])]
    wire(pts, WC[pin])
    resistor(start, start + 3, "g", BANDS[res])
    A(f'<text x="{cx(start + 1.5)}" y="{ROW["h"] + 4}" class="tiny" text-anchor="middle">{res.replace("k", " k")}Ω</text>')
    led(start + 3, col, dark, label, sub)


chain(3, "D1", 14, 18, 6, cx(16.4), "100", "#f7f9fb", "#8b96a1", "WHITE 1", "D1 · armed")
chain(4, "D2", 13, 24, 0, cx(16.8), "470", "#ffd21f", "#b08a00", "YELLOW", "D2 · presence")
chain(5, "D5", 8, 30, -6, cx(17.2), "1k", "#f7f9fb", "#8b96a1", "WHITE 2", "D5 · alarm")

cur[0] = 6   # button across the gap at columns 37/39, D7 -> h37, GND (a6) -> a39
wire([(cx(6), ROW["j"]), (cx(6), ROW["j"] + 22), (cx(17.6), ROW["j"] + 22), (cx(17.6), GAP + 12), (cx(36), GAP + 12),
      (cx(36), ROW["h"]), (cx(37), ROW["h"])], WC["D7"])
wire([(cx(6), ROW["a"]), (cx(6), ROW["a"] - 22), (cx(39), ROW["a"] - 22), (cx(39), ROW["a"])], WC["G"])
b1, b2 = cx(37), cx(39)
A(f'<rect x="{b1 - 6}" y="{ROW["e"] - 5}" width="{b2 - b1 + 12}" height="{ROW["f"] - ROW["e"] + 10}" rx="3" fill="#2b2f33" stroke="#111"/>')
A(f'<circle cx="{(b1 + b2) / 2}" cy="{GAP}" r="9" fill="#555c63" stroke="#111" stroke-width="2"/>')
for x in (b1, b2):
    for y in (ROW["e"], ROW["f"]):
        A(f'<circle cx="{x}" cy="{y}" r="2.4" fill="#bbb"/>')
A(f'<text x="{cx(38)}" y="{ROW["b"] + 2}" class="cl" text-anchor="middle" fill="#1d4d9e">BUTTON</text>')
A(f'<text x="{cx(38)}" y="{ROW["b"] + 14}" class="cl2" text-anchor="middle">D7 · arm / disarm</text>')
cur[0] = 0


def svg(step):
    parts = []
    for s, el in items:
        if s > step and step != 99:
            continue
        if step != 99 and 1 < s < step:          # the board (step 1) always stays fully visible
            el = f'<g opacity="0.35">{el}</g>'
        parts.append(el)
    return f'<svg viewBox="{BX - 62} {BY - 34} {BW + 80} {BH + 70}" xmlns="http://www.w3.org/2000/svg">{"".join(parts)}</svg>'


# ------------------------------------------------------------------ text
LOGO = "../../dashboard/solarsense_shield_radar_logo.png"
STEPS = [
    ("Plug the board into the breadboard", "the ESP8266 board", [
        "USB cable <b>unplugged</b>. Module (silver can) <b>face up</b>.",
        "<b>USB to the left</b>, antenna to the right, so the pins printed <b>D0 … D8</b> are on the side <b>nearest you</b>.",
        "Put it at the left end of the breadboard, <b>across the middle gap</b>: one row of pins in row <b>b</b>, "
        "the other in row <b>i</b>, columns <b>1 to 15</b>.",
        "Press down evenly on both edges until the pins are fully in.",
        "Check: one free row of holes stays <b>above</b> (row a) and <b>below</b> (row j) the board.",
    ], "Each pin now owns its column: the free hole in row <b>j</b> under a pin is that pin. "
       "Example: hole <b>j14</b> = D1, <b>j9</b> = G. If the board covers every row (wider board), stop and tell us."),
    ("Ground link", "1 male–male wire", [
        "Wire from hole <b>j9</b> (under the pin <b>G</b>) to the <b>bottom − rail</b> – the <b>outer</b> row, next to the "
        "<b>blue</b> line – at column 10.",
        "The + rail (red, next to row j) stays <b>empty</b>.",
    ], "Every LED returns to this blue rail. Go by the colours printed on your breadboard, not by position."),
    ("White LED 1 · “ARMED” on D1", "1 wire · 100 Ω · white LED", [
        "Wire from <b>j14</b> (D1) to <b>f18</b>.",
        "<b>100 Ω</b> resistor (brown black brown) from <b>g18</b> to <b>g21</b>.",
        "White LED: <b>long leg (+)</b> in <b>j21</b>, <b>short leg (−)</b> into the <b>blue − rail</b> under column 22.",
    ], "The short leg crosses the red + rail without going into it – only the blue rail counts."),
    ("Yellow LED · “PRESENCE” on D2", "1 wire · 470 Ω · yellow LED", [
        "Wire from <b>j13</b> (D2) to <b>f24</b>.",
        "<b>470 Ω</b> resistor (yellow violet brown) from <b>g24</b> to <b>g27</b>.",
        "Yellow LED: long leg (+) in <b>j27</b>, short leg (−) into the <b>blue − rail</b> under column 28.",
    ], "Use a new, undamaged wire: a wire with bare copper at the tip may not make contact."),
    ("White LED 2 · “ALARM” on D5", "1 wire · 1 kΩ · white LED", [
        "Wire from <b>j8</b> (D5) to <b>f30</b>.",
        "<b>1 kΩ</b> resistor (brown black red) from <b>g30</b> to <b>g33</b>.",
        "White LED: long leg (+) in <b>j33</b>, short leg (−) into the <b>blue − rail</b> under column 34.",
    ], "With 1 kΩ this LED is dimmer than white 1 – that is normal on 3.3 V."),
    ("Button on D7", "2 wires · push button", [
        "Button <b>across the middle gap</b>: legs in <b>e37, e39, f37, f39</b>.",
        "Wire from <b>j6</b> (D7) to <b>h37</b>.",
        "Wire from <b>a6</b> (above the top-side pin <b>GND</b>) to <b>a39</b>.",
        "Pressing the button joins the <b>diagonal</b> legs f37 and e39: D7 to GND.",
    ], "a6 is above the GND pin of the other row of the board – check the label GND next to it. "
       "The capacitor and the blue resistor are not needed."),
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

PARTS = [
    ("ESP8266 board", "plugged into the breadboard, across the gap", "USB left, D pins near you"),
    ("Male–male wires ×6", "G link, D1, D2, D5, D7, button GND", "both ends go into holes"),
    ("White LED ×2", "D1 “armed”, D5 “alarm”", "long leg = +"),
    ("Yellow LED ×1", "D2 “presence”", "long leg = +"),
    ("Resistors 100 Ω, 470 Ω, 1 kΩ", "one in front of each LED", "no direction"),
    ("Push button ×1", "D7: arm / disarm", "across the gap"),
    ("Blue resistor, capacitor", "not needed", "spares"),
]
parts_rows = "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in PARTS)
HOLES = [("j14", "D1", "white 1 (wire to f18)"), ("j13", "D2", "yellow (wire to f24)"), ("j9", "G", "ground link to the − rail"),
         ("j8", "D5", "white 2 (wire to f30)"), ("j6", "D7", "button (wire to h37)"), ("a6", "GND (top side)", "button ground (wire to a39)")]
hole_rows = "".join(f"<tr><td><b>{a}</b></td><td><b>{b}</b></td><td>{c}</td></tr>" for a, b, c in HOLES)

TOTAL = 2 + len(STEPS)


def foot(n):
    return f'<div class="foot">SolarSense · PFM IoT – Groupe 5 – FSSM Marrakech · page {n}/{TOTAL}</div>'


pages = [f"""<div class="page">
<header><img src="{LOGO}" alt=""><div><h1>SolarSense – wiring the detection station, step by step</h1>
<p>ESP8266 board plugged into the breadboard · male–male wires · 2 white + 1 yellow LED · 100 Ω / 470 Ω / 1 kΩ · 1 button</p></div></header>
<div class="canvas">{svg(99)}</div>
<div class="cols">
<div><h2>Your parts</h2><table><tr><th>Part</th><th>Job</th><th>Note</th></tr>{parts_rows}</table></div>
<div><h2>The free holes you will use</h2><table><tr><th>Hole</th><th>Is pin</th><th>For</th></tr>{hole_rows}</table>
<div class="warn"><b>Never</b> put a wire from a 3V3 or VIN hole to G/GND or to the − rail. Work with the USB unplugged.
Never use D3, D4, D8 for an LED (the board then fails to start).</div></div>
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
<p>6 wires · 3 resistors · 3 LEDs · 1 button</p></div></header>
<div class="canvas">{svg(99)}</div>
<div class="cols">
<div><h2>Before plugging the USB</h2><ul>
<li>Each LED: long leg in row j next to its resistor's column, short leg in the <b>blue</b> rail.</li>
<li>The G link goes from j9 to the <b>blue</b> rail; nothing is in the red rail.</li>
<li>No wire starts from a 3V3 or VIN hole.</li>
</ul></div>
<div><h2>What you should see</h2><ul>
<li><b>Start-up:</b> white 1 → yellow → white 2 flash once each, then white 1 stays on (armed).</li>
<li><b>Button:</b> each press toggles white 1. The FLASH button on the board stops an alarm.</li>
<li><b>Yellow</b> lights when the camera sees someone; <b>alarm:</b> white 2 blinks fast.</li>
</ul></div></div>{foot(TOTAL)}</div>""")

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>SolarSense – ESP8266 wiring step by step</title>
<style>{CSS}</style></head><body>{"".join(pages)}</body></html>"""
(HERE / "wiring_steps.html").write_text(html, encoding="utf-8")
print("wrote", HERE / "wiring_steps.html")
