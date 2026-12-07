"""SVG figures of the PFM report (sober, report style)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INK, GREY, LIGHT, ACC = "#1a1a1a", "#666", "#f3f3f3", "#1f4e79"


def _box(x, y, w, h, title, lines=(), fill=LIGHT, stroke=INK, tsize=13):
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>',
         f'<text x="{x + w / 2}" y="{y + 19}" text-anchor="middle" font-size="{tsize}" font-weight="bold">{title}</text>']
    for i, l in enumerate(lines):
        s.append(f'<text x="{x + w / 2}" y="{y + 37 + i * 15}" text-anchor="middle" font-size="11" fill="#333">{l}</text>')
    return "".join(s)


def _arrow(x1, y1, x2, y2, label="", both=False, dash=False, lx=None, ly=None, anchor="middle"):
    d = ' stroke-dasharray="5 4"' if dash else ""
    s = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="1.3"{d} '
         f'marker-end="url(#ah)"{" marker-start=\"url(#ah)\"" if both else ""}/>')
    if label:
        s += (f'<text x="{lx if lx is not None else (x1 + x2) / 2 + 6}" y="{ly if ly is not None else (y1 + y2) / 2}" '
              f'font-size="10.5" font-style="italic" fill="#333" text-anchor="{anchor}">{label}</text>')
    return s


DEFS = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#1a1a1a"/></marker></defs>')


def svg(w, h, body):
    return (f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="Liberation Sans, Arial, sans-serif" fill="{INK}">{DEFS}{body}</svg>')


def architecture():
    b = []
    bands = [("4. Application", 20), ("3. Traitement", 150), ("2. Réseau / passerelle", 280), ("1. Perception", 410)]
    for name, y in bands:
        b.append(f'<rect x="10" y="{y}" width="740" height="115" fill="#fafafa" stroke="#bbb" stroke-dasharray="4 3"/>')
        b.append(f'<text x="22" y="{y + 18}" font-size="12" font-weight="bold" fill="{ACC}">{name}</text>')
    # application
    b.append(_box(150, 45, 210, 70, "Tableau de bord web", ("vidéo, état, historique", "armer / désarmer / couper")))
    b.append(_box(430, 45, 180, 70, "Bot Telegram", ("alerte + photo", "(prévu, non configuré)"), fill="#fff"))
    # traitement
    b.append(_box(40, 175, 200, 70, "Service Python (PC)", ("YOLOv8n + identification", "flux vidéo, captures")))
    b.append(_box(290, 175, 170, 70, "Node-RED", ("règles de décision", "(règle 5 : alarme)")))
    b.append(_box(510, 175, 170, 70, "InfluxDB", ("historique horodaté", "bucket « detections »")))
    # reseau
    b.append(_box(150, 305, 220, 70, "Broker Mosquitto", ("MQTT 8883 (TLS), 9001 (WS)", "mots de passe + ACL")))
    b.append(_box(450, 305, 230, 70, "ESP8266 NodeMCU (Wi-Fi)", ("confirme les détections", "JSON sur MQTT")))
    # perception
    b.append(_box(40, 435, 220, 70, "Smartphone (IP Webcam)", ("caméra, lumière, son", "torche (éclairage de nuit)")))
    b.append(_box(300, 435, 180, 70, "Bouton + touche FLASH", ("armer / couper l'alarme",)))
    b.append(_box(520, 435, 200, 70, "LED (+ buzzer en option)", ("armé, présence, alarme",)))
    # arrows
    b.append(_arrow(140, 435, 140, 247, "vidéo MJPEG (HTTP)", lx=146, ly=398, anchor="start"))
    b.append(_arrow(210, 247, 230, 305, "", both=True))
    b.append(_arrow(375, 247, 300, 305, "", both=True))
    b.append(_arrow(460, 210, 510, 210, ""))
    b.append(_arrow(370, 340, 450, 340, "MQTT", both=True, lx=410, ly=333))
    b.append(_arrow(390, 435, 520, 377, ""))
    b.append(_arrow(600, 377, 615, 435, "commande"  , lx=618, ly=410, anchor="start"))
    b.append(_arrow(260, 305, 255, 117, "MQTT / WebSocket", both=True, lx=264, ly=165, anchor="start"))
    b.append(_arrow(240, 175, 470, 117, "", dash=True))
    b.append(_arrow(595, 175, 340, 117, "", dash=True))
    b.append(f'<text x="745" y="160" font-size="10" fill="{GREY}" text-anchor="end">--- requêtes HTTP (historique, alerte Telegram)</text>')
    return svg(760, 530, "".join(b))


def sequence():
    cols = [("Caméra + PC", 70), ("Station ESP8266", 230), ("Mosquitto", 390), ("Node-RED", 540), ("Tableau de bord", 690)]
    b = []
    for name, x in cols:
        b.append(_box(x - 62, 10, 124, 30, name, tsize=12))
        b.append(f'<line x1="{x}" y1="40" x2="{x}" y2="520" stroke="#999" stroke-dasharray="4 4"/>')
    X = dict((n, x) for n, x in cols)

    def msg(y, a, c, text, dash=False):
        x1, x2 = X[a], X[c]
        b.append(_arrow(x1, y, x2 - (6 if x2 > x1 else -6), y, dash=dash))
        b.append(f'<text x="{(x1 + x2) / 2}" y="{y - 5}" font-size="10.5" text-anchor="middle">{text}</text>')

    msg(70, "Caméra + PC", "Mosquitto", "1. vision {yolo:person, dx} – 5 fois/s")
    msg(100, "Mosquitto", "Station ESP8266", "vision (abonnement)")
    b.append(f'<rect x="{X["Station ESP8266"] - 70}" y="112" width="140" height="40" fill="#fff" stroke="{INK}"/>')
    b.append(f'<text x="{X["Station ESP8266"]}" y="128" font-size="10.5" text-anchor="middle">2. ≥ 3 détections</text>')
    b.append(f'<text x="{X["Station ESP8266"]}" y="143" font-size="10.5" text-anchor="middle">en &lt; 0,6 s et armé ?</text>')
    msg(180, "Station ESP8266", "Mosquitto", "3. event {type:detect, zone}")
    msg(205, "Mosquitto", "Node-RED", "event")
    msg(230, "Mosquitto", "Tableau de bord", "event (WebSocket)")
    msg(260, "Mosquitto", "Caméra + PC", "event detect")
    b.append(f'<rect x="{X["Caméra + PC"] - 62}" y="272" width="124" height="40" fill="#fff" stroke="{INK}"/>')
    b.append(f'<text x="{X["Caméra + PC"]}" y="288" font-size="10.5" text-anchor="middle">4. capture +</text>')
    b.append(f'<text x="{X["Caméra + PC"]}" y="303" font-size="10.5" text-anchor="middle">identification</text>')
    msg(335, "Caméra + PC", "Mosquitto", "5. vision {desc, known}")
    msg(360, "Mosquitto", "Node-RED", "vision")
    b.append(f'<rect x="{X["Node-RED"] - 62}" y="372" width="124" height="40" fill="#fff" stroke="{INK}"/>')
    b.append(f'<text x="{X["Node-RED"]}" y="388" font-size="10.5" text-anchor="middle">6. règle 5 : surveillé,</text>')
    b.append(f'<text x="{X["Node-RED"]}" y="403" font-size="10.5" text-anchor="middle">armé, inconnu ?</text>')
    msg(435, "Node-RED", "Mosquitto", "7. alert {level:alarm}")
    msg(460, "Mosquitto", "Station ESP8266", "alert → LED d'alarme")
    msg(485, "Mosquitto", "Tableau de bord", "alert → bandeau ALARME")
    msg(510, "Station ESP8266", "Mosquitto", "8. event clear (rien vu pendant 1,5 s)", dash=True)
    return svg(760, 530, "".join(b))


def nodered():
    b = []

    def node(x, y, w, label, color, port_in=True, outs=1):
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="5" fill="{color}" stroke="#777"/>')
        b.append(f'<text x="{x + w / 2}" y="{y + 19}" font-size="11" text-anchor="middle">{label}</text>')
        if port_in:
            b.append(f'<rect x="{x - 5}" y="{y + 10}" width="10" height="10" rx="2" fill="#ddd" stroke="#777"/>')
        for i in range(outs):
            yy = y + 15 if outs == 1 else y + 6 + i * (18 / (outs - 1))
            b.append(f'<rect x="{x + w - 5}" y="{yy - 5}" width="10" height="10" rx="2" fill="#ddd" stroke="#777"/>')

    def link(x1, y1, x2, y2):
        b.append(f'<path d="M{x1} {y1} C{x1 + 40} {y1} {x2 - 40} {y2} {x2} {y2}" fill="none" stroke="#999" stroke-width="2"/>')

    node(20, 160, 150, "mqtt in solarsense/#", "#d8bfd8", port_in=False)
    node(220, 160, 110, "par topic", "#e2d96e", outs=5)
    rows = [("status → historique", 30), ("événements", 95), ("RÈGLE 5 – alarme", 160), ("commandes", 225), ("alertes → historique", 290)]
    for i, (label, y) in enumerate(rows):
        node(400, y, 170, label, "#fdd0a2" if "RÈGLE" not in label else "#f4a582")
        link(330, 166 + i * 4.5, 395, y + 15)
    node(640, 230, 150, "→ line protocol", "#fdd0a2")
    node(640, 300, 150, "http request (InfluxDB)", "#e7e7ae")
    node(640, 100, 150, "mqtt out alert", "#d8bfd8", outs=0)
    for _, y in rows:
        link(570, y + 15, 635, 245)
    link(570, 175, 635, 115)
    b.append('<path d="M795 245 C830 245 830 282 715 282 C600 282 600 315 635 315" fill="none" stroke="#999" stroke-width="2"/>')
    return svg(820, 340, "".join(b))


def wiring():
    html = (ROOT / "docs/wiring_src/wiring.html").read_text(encoding="utf-8")
    s = re.search(r"<svg.*?</svg>", html, re.S).group(0)
    css = re.search(r"\.h \{.*?\.leg \{[^}]*\}", html, re.S).group(0).replace("{{", "{").replace("}}", "}")
    return s.replace('<svg ', '<svg font-family="DejaVu Sans, Arial, sans-serif" ', 1).replace(
        ">", f"><style>{css}</style>", 1)
