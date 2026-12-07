"""SVG helpers: Wokwi-style parts, Node-RED nodes, generic boxes/arrows."""
from __future__ import annotations

FONT = 'font-family="DejaVu Sans, Arial, sans-serif"'

# Real ESP32 DevKit-C pin order (top -> bottom)
LEFT = ["3V3", "EN", "VP", "VN", "34", "35", "32", "33", "25", "26", "27", "14", "12", "GND", "13", "D2", "D3", "CMD", "5V"]
RIGHT = ["GND", "23", "22", "TX", "RX", "21", "GND", "19", "18", "5", "17", "16", "4", "0", "2", "15", "D1", "D0", "CLK"]
PIN_DY = 17


def svg(w, h, body, extra=""):
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg" {FONT} {extra}>'
            '<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#37474f"/></marker>'
            '<pattern id="grid" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="0.9" fill="#d9dee3"/></pattern>'
            '</defs>' + body + '</svg>')


def canvas(w, h):
    return f'<rect x="0" y="0" width="{w}" height="{h}" fill="#fbfcfd"/><rect x="0" y="0" width="{w}" height="{h}" fill="url(#grid)"/>'


def t(x, y, s, size=10, anchor="start", color="#1b2b25", weight="normal", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{weight}" {extra}>{s}</text>'


# --------------------------------------------------------------------- ESP32
def esp32(x, y, used=(), onboard_led=False):
    """Draws a DevKit-C. Returns (svg, pins) where pins[name] = (x, y) of the left/right pin.
    Duplicate names (GND) are stored as GND, GND.2, GND.3 ..."""
    W, top = 128, 64
    H = top + PIN_DY * (len(LEFT) - 1) + 52
    s = [f'<rect x="{x}" y="{y}" width="{W}" height="{H}" rx="6" fill="#1e1f24" stroke="#000"/>',
         f'<rect x="{x+22}" y="{y+6}" width="{W-44}" height="44" rx="3" fill="#c9ccd1" stroke="#8d939b"/>',
         f'<rect x="{x+30}" y="{y+12}" width="{W-60}" height="30" rx="2" fill="#aeb3ba"/>',
         t(x + W / 2, y + 31, "ESP32-WROOM-32", 7.5, "middle", "#3a3f46", "bold"),
         t(x + W / 2, y + top + 8 * PIN_DY, "ESP32", 15, "middle", "#e8eaed", "bold"),
         t(x + W / 2, y + top + 8 * PIN_DY + 14, "DevKit-C", 9, "middle", "#aab2bd"),
         f'<rect x="{x+W/2-16}" y="{y+H-18}" width="32" height="16" rx="2" fill="#9aa3ad"/>',
         t(x + W / 2, y + H - 7, "USB", 7, "middle", "#1e1f24"),
         f'<rect x="{x+12}" y="{y+H-16}" width="12" height="9" rx="1.5" fill="#43474f"/>',
         f'<rect x="{x+W-24}" y="{y+H-16}" width="12" height="9" rx="1.5" fill="#43474f"/>']
    pins, seen = {}, {}
    for side, names in (("L", LEFT), ("R", RIGHT)):
        for i, n in enumerate(names):
            py = y + top + i * PIN_DY
            px = x + 8 if side == "L" else x + W - 8
            key = n
            if n in seen or (n in pins):
                seen[n] = seen.get(n, 1) + 1
                key = f"{n}.{seen[n]}"
            pins[key] = (x if side == "L" else x + W, py)
            hot = n in used or key in used
            s.append(f'<rect x="{px-4}" y="{py-4}" width="8" height="8" rx="1" fill="{"#f2c14e" if hot else "#b8a46a"}" stroke="#6b5b2e" stroke-width="0.6"/>')
            lx = px + 8 if side == "L" else px - 8
            s.append(t(lx, py + 3, n, 7.5, "start" if side == "L" else "end", "#ffffff" if hot else "#8e97a3",
                       "bold" if hot else "normal"))
    if onboard_led:
        lx, ly = x + W - 40, y + top + RIGHT.index("2") * PIN_DY
        s.append(f'<rect x="{lx-6}" y="{ly-3}" width="10" height="6" rx="1" fill="#4aa3ff" stroke="#0b5fb0"/>')
        s.append(t(lx - 9, ly + 3, "LED", 6.5, "end", "#7fc1ff"))
    return "".join(s), pins


def wire(points, color, width=2.6):
    d = "M" + " L".join(f"{px},{py}" for px, py in points)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'
            + "".join(f'<circle cx="{px}" cy="{py}" r="2.2" fill="{color}"/>' for px, py in (points[0], points[-1])))


def pin_dot(x, y, label=None, side="r"):
    s = f'<circle cx="{x}" cy="{y}" r="2.6" fill="#c9a227" stroke="#6b5b2e" stroke-width="0.6"/>'
    if label:
        s += t(x + (5 if side == "r" else -5), y - 4, label, 7, "start" if side == "r" else "end", "#4b5a54")
    return s


# --------------------------------------------------------------------- parts
def hcsr04(x, y):
    """Blue board, pins on its LEFT edge (VCC, TRIG, ECHO, GND). Returns svg, pins."""
    s = [f'<rect x="{x}" y="{y}" width="150" height="86" rx="4" fill="#1f6fb2" stroke="#0e3f66"/>']
    for cx in (x + 48, x + 112):
        s.append(f'<circle cx="{cx}" cy="{y+43}" r="26" fill="#cfd5db" stroke="#7d868f" stroke-width="2"/>')
        s.append(f'<circle cx="{cx}" cy="{y+43}" r="18" fill="#3c4148"/>')
        s.append(f'<circle cx="{cx}" cy="{y+43}" r="12" fill="#5d636b" stroke="#2d3137" stroke-dasharray="2 2"/>')
    s.append(t(x + 80, y + 11, "HC-SR04", 8, "middle", "#e3f0fb", "bold"))
    pins = {}
    for i, n in enumerate(["VCC", "TRIG", "ECHO", "GND"]):
        py = y + 16 + i * 18
        pins[n] = (x - 10, py)
        s.append(f'<line x1="{x-10}" y1="{py}" x2="{x}" y2="{py}" stroke="#c9a227" stroke-width="2"/>')
        s.append(t(x + 4, py + 3, n, 6.5, "start", "#e3f0fb"))
    return "".join(s), pins


def servo(x, y):
    """Blue SG90/MG90S, cable going LEFT to 3 pins (GND, V+, PWM)."""
    s = [f'<rect x="{x}" y="{y}" width="92" height="44" rx="4" fill="#2f6db5" stroke="#16365c"/>',
         f'<rect x="{x-10}" y="{y+16}" width="112" height="10" rx="2" fill="#2f6db5" stroke="#16365c"/>',
         f'<circle cx="{x+66}" cy="{y+22}" r="13" fill="#e8ecef" stroke="#9aa3ad"/>',
         f'<rect x="{x+40}" y="{y+18}" width="52" height="8" rx="4" fill="#f5f7f8" stroke="#9aa3ad"/>',
         t(x + 24, y + 40, "MG90S", 8, "middle", "#e3f0fb", "bold")]
    pins = {}
    for i, (n, c) in enumerate((("PWM", "#f08c00"), ("V+", "#d62828"), ("GND", "#6d4c2f"))):
        py = y + 8 + i * 13
        s.append(f'<path d="M{x},{py+6} C{x-14},{py+6} {x-14},{py} {x-28},{py}" stroke="{c}" stroke-width="3" fill="none"/>')
        pins[n] = (x - 28, py)
        s.append(t(x - 31, py + 3, n, 6.5, "end", "#4b5a54"))
    return "".join(s), pins


def led(x, y, color, label):
    """LED pointing up; legs down. pins A (long leg, left) / C (right)."""
    glow = {"red": "#ff4d4d", "limegreen": "#3ddc5a", "yellow": "#ffd43b", "blue": "#4aa3ff"}[color]
    s = [f'<line x1="{x-4}" y1="{y+10}" x2="{x-4}" y2="{y+30}" stroke="#9aa3ad" stroke-width="2"/>',
         f'<line x1="{x+4}" y1="{y+10}" x2="{x+4}" y2="{y+26}" stroke="#9aa3ad" stroke-width="2"/>',
         f'<path d="M{x-9},{y+10} L{x-9},{y-4} A9,9 0 0 1 {x+9},{y-4} L{x+9},{y+10} Z" fill="{glow}" opacity="0.9" stroke="#555"/>',
         f'<rect x="{x-11}" y="{y+8}" width="22" height="4" rx="1" fill="{glow}" stroke="#555"/>',
         t(x, y - 18, label, 7.5, "middle", "#1b2b25", "bold"),
         t(x - 6, y + 40, "A", 6.5, "end", "#4b5a54"), t(x + 6, y + 36, "C", 6.5, "start", "#4b5a54")]
    return "".join(s), {"A": (x - 4, y + 30), "C": (x + 4, y + 26)}


def resistor(x, y, vertical=False, label="220 Ω"):
    """Horizontal by default: pins 1 (left) / 2 (right)."""
    if vertical:
        s = (f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+40}" stroke="#9aa3ad" stroke-width="2"/>'
             f'<rect x="{x-5}" y="{y+8}" width="10" height="24" rx="3" fill="#e6c88f" stroke="#9c7a3c"/>'
             + "".join(f'<rect x="{x-5}" y="{y+11+i*5}" width="10" height="2.5" fill="{c}"/>'
                       for i, c in enumerate(("#d62828", "#d62828", "#6d4c2f")))
             + t(x + 8, y + 23, label, 6.5, "start", "#4b5a54"))
        return s, {"1": (x, y), "2": (x, y + 40)}
    s = (f'<line x1="{x}" y1="{y}" x2="{x+40}" y2="{y}" stroke="#9aa3ad" stroke-width="2"/>'
         f'<rect x="{x+8}" y="{y-5}" width="24" height="10" rx="3" fill="#e6c88f" stroke="#9c7a3c"/>'
         + "".join(f'<rect x="{x+11+i*5}" y="{y-5}" width="2.5" height="10" fill="{c}"/>'
                   for i, c in enumerate(("#d62828", "#d62828", "#6d4c2f")))
         + t(x + 20, y - 8, label, 6.5, "middle", "#4b5a54"))
    return s, {"1": (x, y), "2": (x + 40, y)}


def buzzer(x, y):
    s = (f'<circle cx="{x}" cy="{y}" r="17" fill="#222" stroke="#000"/>'
         f'<circle cx="{x}" cy="{y}" r="4" fill="#555"/>'
         + t(x, y - 22, "Buzzer", 7.5, "middle", "#1b2b25", "bold")
         + f'<line x1="{x+17}" y1="{y-5}" x2="{x+30}" y2="{y-5}" stroke="#9aa3ad" stroke-width="2"/>'
         f'<line x1="{x+17}" y1="{y+5}" x2="{x+30}" y2="{y+5}" stroke="#9aa3ad" stroke-width="2"/>'
         + t(x + 22, y - 8, "+", 8, "middle", "#c62828", "bold") + t(x + 22, y + 15, "−", 8, "middle", "#333", "bold"))
    return s, {"+": (x + 30, y - 5), "-": (x + 30, y + 5)}


def ldr_module(x, y):
    s = [f'<rect x="{x}" y="{y}" width="96" height="56" rx="3" fill="#1f6fb2" stroke="#0e3f66"/>',
         f'<circle cx="{x+20}" cy="{y+28}" r="11" fill="#f1e3c6" stroke="#9c7a3c"/>',
         f'<path d="M{x+13},{y+24} q3,-6 6,0 t6,0 t6,0" stroke="#c0392b" fill="none" stroke-width="1.3"/>',
         t(x + 54, y + 12, "LDR module", 7, "middle", "#e3f0fb", "bold")]
    pins = {}
    for i, n in enumerate(["VCC", "GND", "DO", "AO"]):
        py = y + 14 + i * 12
        pins[n] = (x + 106, py)
        s.append(f'<line x1="{x+96}" y1="{py}" x2="{x+106}" y2="{py}" stroke="#c9a227" stroke-width="2"/>')
        s.append(t(x + 92, py + 3, n, 6.5, "end", "#e3f0fb"))
    return "".join(s), pins


def button(x, y, color, label):
    """Tactile push button seen from above; pins 1 (left-bottom) / 2 (right-bottom)."""
    cap = {"green": "#2e9e4f", "red": "#d62828", "blue": "#2f6db5"}[color]
    s = (f'<rect x="{x-14}" y="{y-14}" width="28" height="28" rx="3" fill="#dfe3e6" stroke="#7d868f"/>'
         f'<circle cx="{x}" cy="{y}" r="9" fill="{cap}" stroke="#333"/>'
         + t(x, y - 19, label, 7.5, "middle", "#1b2b25", "bold")
         + f'<line x1="{x+14}" y1="{y-8}" x2="{x+26}" y2="{y-8}" stroke="#9aa3ad" stroke-width="2"/>'
         f'<line x1="{x+14}" y1="{y+8}" x2="{x+26}" y2="{y+8}" stroke="#9aa3ad" stroke-width="2"/>')
    return s, {"1": (x + 26, y - 8), "2": (x + 26, y + 8)}


def touch_pad(x, y):
    s = (f'<rect x="{x}" y="{y-12}" width="34" height="24" rx="4" fill="#d7dbe0" stroke="#7d868f" stroke-dasharray="3 2"/>'
         + t(x + 17, y + 3, "touch", 7, "middle", "#4b5a54") + t(x + 17, y + 24, "bare wire end", 6.5, "middle", "#6b7a74"))
    return s, {"P": (x, y)}


def rail(x1, x2, y, color, label):
    return (f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="4" stroke-linecap="round" opacity="0.85"/>'
            + t(x2 + 6, y + 3, label, 8, "start", color, "bold"))


# ----------------------------------------------------------------- generic
def box(x, y, w, h, title, lines=(), stroke="#0f7a55", fill="#fff", tsize=11):
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>',
         t(x + w / 2, y + 17, title, tsize, "middle", "#10251d", "bold")]
    for i, ln in enumerate(lines):
        s.append(t(x + w / 2, y + 31 + i * 12, ln, 8.6, "middle", "#4b5a54"))
    return "".join(s)


def arrow(x1, y1, x2, y2, label="", color="#37474f", dash=False, lx=None, ly=None, size=8):
    d = ' stroke-dasharray="5 4"' if dash else ""
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6" marker-end="url(#ar)"{d}/>'
    if label:
        s += t(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 4, label, size, "middle", color)
    return s


# ---------------------------------------------------------------- Node-RED
NR = {"mqtt in": "#d8bfd8", "mqtt out": "#d8bfd8", "switch": "#e2d96e", "function": "#fdd0a2",
      "delay": "#e6e0f8", "http request": "#e7e7ae", "debug": "#87a980"}
NR_ICON = {"mqtt in": "⇢", "mqtt out": "⇠", "switch": "⑂", "function": "ƒ", "delay": "◷", "http request": "⇄", "debug": "☰"}


def nr_node(x, y, kind, label, w=150, outputs=1, inputs=1, status=None):
    """Node-RED style node. Returns svg, dict(in=(x,y), out=[(x,y)...])."""
    h = max(28, 12 + outputs * 13)
    c = NR[kind]
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{c}" stroke="#999"/>',
         f'<rect x="{x if kind != "debug" and kind != "mqtt out" else x+w-24}" y="{y}" width="24" height="{h}" rx="5" fill="rgba(0,0,0,0.07)"/>',
         t(x + (12 if kind not in ("debug", "mqtt out") else w - 12), y + h / 2 + 4, NR_ICON[kind], 11, "middle", "#333"),
         t(x + (30 if kind not in ("debug", "mqtt out") else 8), y + h / 2 + 3.5, label, 8.4, "start", "#222")]
    ports = {"in": (x, y + h / 2), "out": []}
    if inputs:
        s.append(f'<rect x="{x-5}" y="{y+h/2-5}" width="10" height="10" rx="2" fill="#d9d9d9" stroke="#999"/>')
    for i in range(outputs):
        oy = y + (h / 2 if outputs == 1 else 8 + i * 13 + 2)
        s.append(f'<rect x="{x+w-5}" y="{oy-5}" width="10" height="10" rx="2" fill="#d9d9d9" stroke="#999"/>')
        if outputs > 1:
            s.append(t(x + w + 8, oy + 3, str(i + 1), 6.5, "start", "#888"))
        ports["out"].append((x + w, oy))
    if status:
        col, txt = status
        s.append(f'<rect x="{x+4}" y="{y+h+5}" width="7" height="7" rx="{3.5 if col != "grey" else 1}" fill="{ {"red": "#e53935", "green": "#43a047", "grey": "#9e9e9e"}[col] }"/>')
        s.append(t(x + 15, y + h + 12, txt, 7.2, "start", "#555"))
    return "".join(s), ports


def nr_wire(p1, p2):
    (x1, y1), (x2, y2) = p1, p2
    dx = max(30, abs(x2 - x1) / 2)
    return f'<path d="M{x1},{y1} C{x1+dx},{y1} {x2-dx},{y2} {x2},{y2}" stroke="#999" stroke-width="2.2" fill="none"/>'
