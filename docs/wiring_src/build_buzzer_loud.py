#!/usr/bin/env python3
"""HTML page: LOUDER buzzer wiring – buzzer between D8 and D5 (push-pull), for firmware/buzzer_loud_test.
   python3 docs/wiring_src/build_buzzer_loud.py  -> docs/buzzer_loud_test.html"""
import html as H
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "build_wiring_full.py").read_text(encoding="utf-8").split("\nbreadboard()\n")[0]
src = src.replace('USED = {("B", 15), ("B", 14), ("B", 13), ("B", 9), ("B", 8), ("B", 7), ("B", 6), ("B", 5), ("T", 6), ("T", 1)}',
                  'USED = {("B", 8), ("B", 5)}')
src = "\n".join(l for l in src.splitlines() if "bottom − rail (blue line" not in l)
g = {"__file__": str(HERE / "build_wiring_full.py")}
exec(src, g)
A, cx, ROW, RAIL, P, wire, items, BX, BY = g["A"], g["cx"], g["ROW"], g["RAIL"], g["P"], g["wire"], g["items"], g["BX"], g["BY"]
g["breadboard"]()
g["board"]()

# buzzer below the breadboard on 2 female–male wires: leg + -> j5 (D8), other leg -> j9 (G)
bx, by = cx(7), RAIL["bot-"] + 92
A(f'<circle cx="{bx}" cy="{by}" r="24" fill="#1b1b1b" stroke="#000" stroke-width="2"/>')
A(f'<circle cx="{bx}" cy="{by}" r="5" fill="#555"/>')

A(f'<text x="{bx + 34}" y="{by + 4}" class="cl" fill="#a8521a">BUZZER (not in the breadboard)</text>')
A(f'<text x="{bx + 34}" y="{by + 17}" class="cl2">a female end pushed onto each leg</text>')
legs = [(bx - 8, "#e8762b", 5, "leg 1 → j5 (D8)"), (bx + 8, "#8a5cc7", 8, "leg 2 → j8 (D5)")]
for i, (lx, col, c, txt) in enumerate(legs):
    A(f'<rect x="{lx - 1}" y="{by - 46}" width="2" height="22" fill="#9a9a9a"/>')
    A(f'<rect x="{lx - 4.5}" y="{by - 56}" width="9" height="12" rx="1.5" fill="#111" stroke="{col}" stroke-width="1.6"/>')
    ly = by - 70 + i * 8
    wire([(lx, by - 56), (lx, ly), (cx(c), ly), (cx(c), ROW["j"])], col)
A(f'<text x="{cx(10.5)}" y="{RAIL["bot-"] + 30}" class="wl" fill="#e8762b">leg 1 → j5 (D8)</text>')
A(f'<text x="{cx(10.5)}" y="{RAIL["bot-"] + 43}" class="wl" fill="#8a5cc7">leg 2 → j8 (D5)</text>')
A(f'<text x="{cx(10.5)}" y="{RAIL["bot-"] + 56}" class="cl2">nothing to G</text>')
x, y = BX - 40, BY - 12
w, h = cx(30) - x, by + 34 - y
svg = f'<svg viewBox="{x} {y} {w} {h}" xmlns="http://www.w3.org/2000/svg">' + "".join(el for s, el in items) + "</svg>"
code = (HERE.parent.parent / "firmware/buzzer_loud_test/buzzer_loud_test.ino").read_text(encoding="utf-8")

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SolarSense – louder buzzer test</title>
<style>
* {{ box-sizing:border-box; }}
body {{ margin:0; font:15px/1.55 "DejaVu Sans",system-ui,sans-serif; color:#1d2733; background:#f6f7f9; }}
main {{ max-width:1000px; margin:0 auto; padding:24px 20px 60px; }}
header {{ display:flex; gap:14px; align-items:center; border-bottom:2px solid #1f2a36; padding-bottom:10px; }}
header img {{ height:48px; }} h1 {{ font-size:24px; margin:0; }} header p {{ margin:2px 0 0; color:#5a6673; }}
h2 {{ font-size:18px; margin:26px 0 8px; }}
.card {{ background:#fbfbfb radial-gradient(#d7dbe0 1px,transparent 1px) 0 0/14px 14px; border:1px solid #e3e6ea; border-radius:8px; padding:12px; margin-top:14px; }}
.card svg {{ width:100%; height:auto; display:block; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:22px; }}
@media (max-width:800px) {{ .grid {{ grid-template-columns:1fr; }} }}
ol li, ul li {{ margin-bottom:7px; }}
.tip {{ background:#eef5ff; border-left:4px solid #2f6fd6; padding:10px 12px; border-radius:4px; }}
.warn {{ background:#fff1ef; border-left:4px solid #d63a2f; padding:10px 12px; border-radius:4px; margin-top:10px; }}
table {{ border-collapse:collapse; width:100%; font-size:14px; }} td,th {{ padding:6px 8px; border-bottom:1px solid #e3e6ea; text-align:left; }}
th {{ background:#1f2a36; color:#fff; font-weight:normal; }}
pre {{ background:#1f2a36; color:#e6edf3; padding:14px; border-radius:8px; overflow:auto; font-size:12.5px; }}
code {{ background:#eef1f4; padding:1px 5px; border-radius:4px; }}
.h {{ fill:#4b4b4b; }} .lab {{ font-size:8.5px; fill:#8b8576; }} .rl {{ font-size:12px; font-weight:bold; }}
.pin {{ font-size:6.6px; fill:#d5dde6; font-family:"DejaVu Sans Mono",monospace; }} .pin.used {{ fill:#ffe27a; font-weight:bold; }}
.chip {{ font-size:11px; font-weight:bold; fill:#39414a; }} .chip2 {{ font-size:7.5px; fill:#4f5862; }} .title-b {{ font-size:10px; fill:#fff; font-weight:bold; }}
.wl,.cl,.cl2,.tiny {{ paint-order:stroke; stroke:#f7f5ee; stroke-width:3px; stroke-linejoin:round; }}
.wl {{ font-size:10px; font-weight:bold; }} .cl {{ font-size:10px; font-weight:bold; }} .cl2 {{ font-size:8px; fill:#5a6673; }} .tiny {{ font-size:7.5px; fill:#6b6457; }}
</style></head><body><main>
<header><img src="../dashboard/solarsense_shield_radar_logo.png" alt=""><div>
<h1>Louder buzzer test (D8 + D5)</h1><p>The buzzer sits between two pins that switch in opposite directions · 2 female–male wires · no resistor, no ground wire</p></div></header>
<div class="card">{svg}</div>
<div class="grid">
<div><h2>Wiring (USB unplugged)</h2>
<table><tr><th>Buzzer</th><th>Male end into</th><th>Board pin</th></tr>
<tr><td><b>leg 1</b></td><td><b>j5</b></td><td>D8</td></tr>
<tr><td><b>leg 2</b></td><td><b>j8</b></td><td>D5</td></tr></table>
<ol style="margin-top:12px">
<li>Same as the first test, but the wire that was in <b>j9 (G)</b> moves to <b>j8 (D5)</b> – one hole to the left of G, toward D8.</li>
<li><b>j5</b> and <b>j8</b> are the free holes right next to the pins <b>D8</b> and <b>D5</b> (check the labels on your board).</li>
<li>The legs can go either way round: it makes no difference here.</li>
<li>Plug in the USB.</li>
</ol>
<div class="tip"><b>Why louder?</b> With one pin and G, the buzzer gets 0 → 3.3 V. Between D8 and D5 it gets +3.3 V then −3.3 V:
twice the swing, about 4× the power.</div>
</div>
<div><h2>What you should hear</h2>
<ol>
<li>The blue LED on the board lights and the pitch <b>rises step by step</b> from low to very high (15 notes, ~5 s).</li>
<li>Then 1.5 s of silence, and it starts again.</li>
<li>Somewhere in the sweep it gets <b>clearly louder</b>: that is your buzzer's best note. Tell us roughly where (low, middle, high) – the alarm will use that note.</li>
</ol>
<h2>Still very quiet?</h2>
<ul>
<li>Push the female sockets fully onto the legs (pinch them a little).</li>
<li>Still faint everywhere: the buzzer is weak or damaged – an <b>active buzzer (3–5 V)</b> is the cheap fix.</li>
</ul>
</div></div>
<h2>The test program</h2>
<p><code>firmware/buzzer_loud_test/buzzer_loud_test.ino</code></p>
<pre>{H.escape(code)}</pre>
</main></body></html>"""
(HERE.parent / "buzzer_loud_test.html").write_text(page, encoding="utf-8")
print("wrote", HERE.parent / "buzzer_loud_test.html")
