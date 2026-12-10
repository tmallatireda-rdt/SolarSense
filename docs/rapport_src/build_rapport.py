#!/usr/bin/env python3
"""Builds the PFM report: docs/PFM_IoT_Groupe5.pdf

    python3 docs/rapport_src/build_rapport.py

Two passes: the first PDF gives the page of every chapter (pdftotext), the second one
writes those pages in the table of contents. Needs google-chrome and pdftotext.
"""
import html
import json
import re
import subprocess
from pathlib import Path

import figures as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs/PFM_IoT_Groupe5.pdf"
TMP_HTML = HERE / "rapport.html"

# ----------------------------------------------------------------- helpers
def wiring_full_svg():
    """The complete wiring drawing of docs/wiring_src/build_wiring_full.py, with its CSS inside the SVG."""
    src_path = ROOT / "docs/wiring_src/build_wiring_full.py"
    src = src_path.read_text(encoding="utf-8").split("\nLOGO = ")[0]
    g = {"__file__": str(src_path)}
    exec(src, g)
    full = src_path.read_text(encoding="utf-8")
    css = full.split('CSS = """', 1)[1].split('"""', 1)[0]
    css += full.split('CSS += """', 1)[1].split('"""', 1)[0]
    keep = "".join(l + "\n" for l in css.splitlines() if l.startswith((".h ", ".lab", ".rl", ".pin", ".chip", ".title-b", ".wl", ".cl", ".leg", ".tiny", ".railtag", ".spin")))
    svg = g["svg"](99)
    return svg.replace(">", f"><style>{keep}</style>", 1)


fig_n = 0
tab_n = 0
toc = []          # (level, id, title)


# short conclusion at the end of each chapter (written just before the next chapter starts)
CONCL = {
    2: "Ce chapitre a fixé ce que le système doit faire. Le passage de la tourelle à la station fixe a changé le "
       "matériel, mais pas les besoins : détecter, identifier, alerter et garder un historique.",
    3: "L'architecture sépare clairement les quatre couches et les relie par MQTT. Le point clé est la séparation "
       "entre la détection rapide et l'identification, qui permet de rester réactif sur un PC modeste.",
    4: "La couche perception s'appuie sur le smartphone pour les mesures et sur l'ESP8266 pour les actionneurs. Le "
       "câblage reste simple : trois LED protégées par des résistances, un bouton, un capteur ultrason qui sert de barrière "
       "invisible et un buzzer monté en push-pull pour être audible.",
    5: "MQTT relie tous les éléments avec des messages JSON courts et des topics clairs. L'isolation du point "
       "d'accès nous a obligés à passer par un pont, sans rien changer au reste de la chaîne.",
    6: "Le traitement est réparti : la station confirme, Node-RED décide et InfluxDB garde la trace de tout. L'IA en "
       "deux étapes répond en 0,2 s environ, là où un modèle de langage demande une trentaine de secondes.",
    7: "Le tableau de bord donne une vue complète du système en temps réel et permet de le commander à distance. "
       "Chaque commande est confirmée par la station, ce qui rend son effet visible tout de suite.",
    8: "La plupart des scénarios ont réussi et les temps de réponse respectent le cahier des charges. Les points "
       "restants (évaluation sur 40 images, visages des membres à enregistrer) sont identifiés et ne remettent pas en cause la chaîne.",
    9: "Les échanges sont protégés par des mots de passe, des droits par topic et le chiffrement TLS. Le mode "
       "« broker public » reste la principale faiblesse et ne doit servir qu'aux tests.",
}


def h1(num, title):
    hid = f"c{num}"
    toc.append((1, hid, f"{num}. {title}"))
    prev = CONCL.get(num - 1)
    before = f'<div class="concl"><h3>Conclusion</h3><p>{prev}</p></div>' if prev else ""
    return f'{before}<h1 id="{hid}">{num}. {title}</h1>'


def h2(num, title):
    hid = "s" + num.replace(".", "_")
    toc.append((2, hid, f"{num} {title}"))
    return f'<h2 id="{hid}">{num} {title}</h2>'


def h3(title):
    return f"<h3>{title}</h3>"


def fig(content, caption, width="100%"):
    global fig_n
    fig_n += 1
    return (f'<figure><div class="fig" style="width:{width}">{content}</div>'
            f'<figcaption>Figure {fig_n} : {caption}</figcaption></figure>')


def img(name, caption, width="100%"):
    return fig(f'<img src="img/{name}" style="width:100%">', caption, width)


def table(head, rows, caption=None, cls=""):
    global tab_n
    out = []
    if caption:
        tab_n += 1
        out.append(f'<div class="tcap">Tableau {tab_n} : {caption}</div>')
    out.append(f'<table class="{cls}"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def code(text, lang=""):
    return f'<pre class="code">{html.escape(text.rstrip())}</pre>'


def P(*paras):
    return "".join(f"<p>{p}</p>" for p in paras)


def UL(*items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


# ----------------------------------------------------------------- code excerpts (read from the project)
ino = (ROOT / "firmware/solarsense_node/solarsense_node.ino").read_text(encoding="utf-8")


def c_func(src, start):
    i = src.index(start)
    depth, j = 0, src.index("{", i)
    while True:
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[i:j + 1]
        j += 1


ex_decide = c_func(ino, "void decide()")
ex_vision = ino[ino.index("  } else if (t == tVision) {"):ino.index("// ---------------------------------------------------------------------------\n// Connectivity")].rstrip()
flows = json.loads((ROOT / "nodered/flows.json").read_text(encoding="utf-8"))
ex_rule5 = next(n["func"] for n in flows if n.get("name", "").startswith("RULE 5"))
ex_acl = (ROOT / "server/mosquitto/config/acl").read_text(encoding="utf-8")
vs = (ROOT / "vision/vision_service.py").read_text(encoding="utf-8").splitlines()
i0 = next(i for i, l in enumerate(vs) if "every detection goes to the ESP32 station" in l)
ex_pub = "\n".join(vs[i0:i0 + 9])

# ----------------------------------------------------------------- content
body = []
A = body.append

# ---------- cover
A(f"""
<section class="cover">
  <img class="fssm" src="img/logo_fssm.png" alt="FSSM">
  <div class="univ">Université Cadi Ayyad<br>Faculté des Sciences Semlalia – Marrakech</div>
  <div class="filiere">Filière SI – 3<sup>e</sup> année Licence<br>Module : Internet des Objets (IoT)</div>
  <div class="rule"></div>
  <div class="kind">Rapport de Projet de Fin de Module</div>
  <img class="logo" src="img/logo.png" alt="">
  <div class="title">SolarSense</div>
  <div class="subtitle">Station IoT de détection d'intrusion<br>avec identification par intelligence artificielle</div>
  <div class="rule"></div>
  <table class="who">
    <tr><td><b>Réalisé par (Groupe 5) :</b><br>Adnane ERRAOUFI <i>(chef de projet)</i><br>Charaf Eddine NAAI<br>Reda TMALLATI</td>
        <td><b>Encadré par :</b><br>Pr. Abdelali GRIF<br>Pr. Amal SATIF<br>Pr. Abdelmoula ABOUHILAL</td></tr>
  </table>
  <div class="year">Année universitaire 2026 / 2027</div>
</section>
""")

A('<section class="toc"><h1 class="notoc">Sommaire</h1>@@TOC@@</section>')

# ---------- 1. Introduction
A(h1(1, "Introduction"))
A(h2("1.1", "Contexte"))
A(P(
    "Les toits, les installations de panneaux solaires, les jardins ou les entrées de locaux sont des zones que "
    "personne ne surveille en permanence. Elles peuvent pourtant recevoir des visites indésirables : une personne "
    "qui n'a rien à faire là, un chien ou un chat, des oiseaux, et de plus en plus souvent de petits drones.",
    "Les solutions habituelles répondent mal à ce besoin. Une caméra de vidéosurveillance enregistre, mais "
    "quelqu'un doit regarder les images. Un détecteur de mouvement infrarouge déclenche une alarme, mais il ne dit "
    "pas <i>ce qui</i> a bougé : un chat et un cambrioleur produisent la même alerte. C'est ce qui nous a donné "
    "l'idée de SolarSense, une station qui voit, comprend ce qu'elle voit et prévient l'utilisateur en temps réel.",
))
A(h2("1.2", "Problématique"))
A(P(
    "La question à laquelle notre projet essaie de répondre est la suivante : <b>comment détecter un intrus, "
    "savoir ce que c'est (personne, animal, objet) et prévenir l'utilisateur en quelques secondes, avec du matériel "
    "bon marché et sans multiplier les fausses alertes ?</b>",
    "Derrière cette question se cachent plusieurs difficultés propres à l'IoT : un microcontrôleur trop limité "
    "pour faire tourner de l'intelligence artificielle, un réseau sans fil qui doit rester fiable, des données à "
    "stocker et à afficher, et un système qui doit rester sécurisé puisqu'il commande une alarme.",
))
A(h2("1.3", "Objectifs"))
A(P("Les objectifs que nous nous sommes fixés sont :"))
A(UL(
    "réaliser une chaîne IoT complète, du capteur jusqu'à l'application, organisée en quatre couches ;",
    "détecter les personnes et les animaux dans l'image d'une caméra et confirmer la détection sur la station avant de réagir ;",
    "identifier l'objet par IA en local (sans service payant) et ne déclencher l'alarme que lorsque c'est justifié ;",
    "stocker l'historique et l'afficher, avec la vidéo en direct, dans un tableau de bord web ;",
    "pouvoir armer, désarmer et couper l'alarme à distance ;",
    "sécuriser les échanges (identifiants, chiffrement TLS, droits par topic).",
))
A(h2("1.4", "Organisation du rapport"))
A(P(
    "Nous présentons d'abord l'existant et le cahier des charges (chapitre 2), puis l'architecture générale "
    "(chapitre 3). Les chapitres 4 à 7 détaillent chacune des quatre couches. Le chapitre 8 regroupe les tests et "
    "les mesures, le chapitre 9 la sécurité. Nous terminons par une conclusion, la répartition des tâches et les "
    "annexes (extraits de code commentés)."
))

# ---------- 2. Existant + cahier des charges
A(h1(2, "Étude de l'existant et cahier des charges"))
A(h2("2.1", "Solutions existantes"))
A(P("Nous avons comparé trois familles de solutions que l'on trouve facilement dans le commerce :"))
A(table(
    ["Solution", "Points forts", "Limites"],
    [["Détecteur de mouvement (PIR) + sirène", "Très bon marché, simple, autonome",
      "Ne sait pas ce qui a bougé ; fausses alarmes avec les animaux ; pas d'historique"],
     ["Caméra IP / vidéosurveillance classique", "Image de bonne qualité, enregistrement",
      "Pas d'analyse : il faut regarder les vidéos ; alerte souvent absente ou basique"],
     ["Caméra connectée grand public avec détection de personnes", "Détection intelligente, application mobile",
      "Analyse dans le cloud du fabricant, souvent avec abonnement ; images envoyées à l'extérieur ; peu personnalisable"],
     ["<b>SolarSense (notre projet)</b>", "Détection + identification locale, règles modifiables, historique, alarme sur place",
      "Prototype : demande un PC pour l'IA et un réseau Wi-Fi"]],
    "comparaison des solutions existantes"))
A(P(
    "Aucune de ces solutions ne combine à la fois une identification de ce qui a été vu, un traitement local des "
    "images et des règles que l'on peut adapter. C'est l'espace que SolarSense essaie d'occuper, à l'échelle d'un "
    "prototype pédagogique."
))
A(h2("2.2", "Évolution du projet"))
A(P(
    "Notre cahier des charges validé décrivait une <b>tourelle radar</b> : un capteur ultrason HC-SR04P monté sur un "
    "servomoteur balayait la zone de 15° à 165°, se tournait vers un objet qui apparaissait et le suivait, pendant "
    "qu'une ESP32-CAM filmait la cible pour l'IA.",
    "Le projet a dû évoluer pendant la réalisation. Le servomoteur et son bras ont été perdus, ce qui rendait la "
    "tourelle impossible à monter. Nous avons alors transformé le système en <b>station de détection fixe</b> : la "
    "caméra d'un smartphone remplace l'ESP32-CAM et le balayage ultrason, et c'est l'image qui sert à détecter. "
    "La logique (confirmation, armement, perte de la cible, alarme décidée par Node-RED) a été gardée et adaptée.",
    "Un second imprévu est arrivé au moment du montage : les deux cartes ESP32 DevKit dont nous disposions ne "
    "répondaient plus (aucune donnée sur le port série malgré un convertisseur USB fonctionnel, et l'une des deux "
    "chauffait anormalement, signe d'un court-circuit). Nous avons donc porté le firmware sur une carte "
    "<b>ESP8266 NodeMCU</b>. Le même fichier source compile pour les deux microcontrôleurs, ce qui permet de revenir "
    "à l'ESP32 sans réécrire le code. L'ancienne version « tourelle » est conservée dans le dépôt et reste "
    "utilisable en simulation Wokwi.",
    "Enfin, une fois la station fixe en place, nous avons <b>réintégré le capteur ultrason HC-SR04</b>, cette fois "
    "sans servomoteur : orienté vers la zone à surveiller, il sert de <b>barrière invisible</b>. Au démarrage, la "
    "station mesure la distance de la scène vide ; si un objet passe nettement plus près pendant une demi-seconde, "
    "c'est une intrusion. La station dispose ainsi d'un second capteur, indépendant de la caméra et du PC.",
))
A(h2("2.3", "Besoins fonctionnels"))
A(UL(
    "détecter une personne ou un animal dans le champ de la caméra et le situer (gauche, centre, droite) ;",
    "confirmer la détection sur plusieurs images avant de la signaler ;",
    "identifier l'objet par IA (membre connu du groupe, personne inconnue, espèce de l'animal) ;",
    "déclencher l'alarme (LED, buzzer optionnel) et l'afficher dans l'application si l'objet est surveillé ;",
    "mesurer la luminosité et le niveau sonore, et allumer la torche du téléphone la nuit ;",
    "afficher en temps réel l'état de la station, la vidéo, le résultat de l'IA et l'historique ;",
    "armer / désarmer le système et couper l'alarme depuis le tableau de bord ou les boutons de la station.",
))
A(h2("2.4", "Besoins non fonctionnels"))
A(table(
    ["Exigence", "Valeur visée", "Où c'est traité"],
    [["Réactivité", "décision d'alarme en moins de 1 s après la détection", "chapitre 8 (mesures)"],
     ["Identification IA", "moins de 5 s, modèle local", "§ 6.4"],
     ["Vidéo", "environ 10 images/s au minimum", "§ 7.1"],
     ["Fausses alertes", "confirmation sur plusieurs images", "règle 1, § 6.1"],
     ["Sécurité", "identifiants + TLS + droits par topic", "chapitre 9"],
     ["Ergonomie", "interface simple, sur PC et téléphone, en français et en anglais", "chapitre 7"],
     ["Code", "commenté, avec README de lancement", "annexes"]],
    "besoins non fonctionnels"))
A(h2("2.5", "Modalité choisie : hybride"))
A(P(
    "L'énoncé laisse le choix entre réalisation pratique, simulation ou hybride. Nous avons choisi la modalité "
    "<b>hybride</b> :",
))
A(UL(
    "<b>partie réelle</b> : la station ESP8266 avec ses LED et ses boutons, le smartphone qui sert de caméra et de "
    "capteurs, et le serveur sur le PC (Mosquitto, Node-RED, InfluxDB, service d'IA, tableau de bord) ;",
    "<b>partie simulée</b> : la version ESP32 de la station dans Wokwi (même firmware), ainsi qu'une caméra simulée "
    "et un « jumeau » Python de la station qui permettent de faire une démonstration complète sans matériel.",
))
A(P(
    "L'interface entre les deux parties est simple : tous les éléments utilisent <b>les mêmes topics MQTT et les "
    "mêmes messages JSON</b>. Wokwi ne peut joindre qu'un broker public ; un petit programme de pont "
    "(<code>sim/wokwi_bridge.py</code>) recopie donc les messages entre ce broker et notre Mosquitto. Le reste de la "
    "chaîne (Node-RED, InfluxDB, tableau de bord) ne voit aucune différence entre la carte réelle et la carte "
    "simulée. Ce choix nous a aussi servi de solution de secours lorsque le matériel nous a fait défaut."
))

# ---------- 3. Architecture
A(h1(3, "Architecture du système"))
A(h2("3.1", "Vue d'ensemble des quatre couches"))
A(P(
    "La figure 1 montre l'architecture complète. Les données montent de la caméra et des capteurs vers "
    "l'application, et les décisions redescendent jusqu'aux actionneurs de la station."
))
A(fig(F.architecture(), "architecture de SolarSense en quatre couches", "92%"))
A(UL(
    "<b>Perception</b> : le smartphone (caméra, capteur de lumière, microphone, torche), le capteur ultrason "
    "HC-SR04, les trois LED, le buzzer et le bouton de la station.",
    "<b>Réseau / passerelle</b> : l'ESP8266 relié en Wi-Fi, qui échange des messages JSON en MQTT avec le broker "
    "Mosquitto. La vidéo, trop lourde pour MQTT, arrive au PC en HTTP (flux MJPEG).",
    "<b>Traitement</b> : le service Python analyse les images (YOLOv8n puis identification), Node-RED applique "
    "les règles de décision et écrit l'historique dans InfluxDB.",
    "<b>Application</b> : le tableau de bord web, connecté au broker en MQTT sur WebSocket, et les alertes "
    "Telegram (bot <i>@solarsense_g5_alarm_bot</i>, avec la photo de l'intrusion).",
))
A(h2("3.2", "Justification des choix techniques"))
A(table(
    ["Choix", "Alternatives envisagées", "Pourquoi ce choix"],
    [["ESP8266 NodeMCU (ESP32 prévu)", "Arduino Uno, Raspberry Pi",
      "Wi-Fi intégré, programmable avec l'IDE Arduino, très bon marché ; l'Uno n'a pas de réseau et la Raspberry Pi est plus chère et plus gourmande"],
     ["MQTT", "HTTP, WebSocket direct",
      "Publish/subscribe léger, connexion permanente, adapté aux petits messages fréquents et à plusieurs abonnés"],
     ["Mosquitto (Docker)", "broker cloud (HiveMQ Cloud…)",
      "Local, gratuit, supporte TLS, mots de passe et ACL ; les données restent chez nous"],
     ["Node-RED", "règles codées en Python",
      "Règles visibles sous forme de flux, faciles à modifier et à expliquer ; nœuds MQTT et HTTP prêts"],
     ["InfluxDB 2", "MySQL, fichiers CSV",
      "Base orientée séries temporelles : chaque point est horodaté, requêtes par période simples"],
     ["Smartphone + IP Webcam", "ESP32-CAM",
      "Meilleure image, capteurs de lumière et de son déjà présents, torche pilotable ; l'ESP32-CAM n'était plus utilisable sans la tourelle"],
     ["YOLOv8n + identification légère", "LLM de vision seul (Ollama)",
      "YOLO réagit en temps réel ; le LLM prend environ 30 s par image sur notre PC sans carte graphique"]],
    "justification des choix"))
A(h2("3.3", "Déroulement d'une détection"))
A(P(
    "La figure 2 suit une détection du début à la fin. L'idée principale est de séparer ce qui doit être rapide "
    "(YOLO et la confirmation par la station, en moins d'une seconde) de ce qui peut prendre un peu plus de temps "
    "(l'identification de l'objet)."
))
A(fig(F.sequence(), "diagramme de séquence d'une détection suivie d'une alarme", "95%"))
A(P(
    "(1) Le service Python analyse chaque image et publie, cinq fois par seconde, ce que YOLO voit. (2) La station "
    "compte ces détections : il en faut au moins sept consécutives (environ 1,3 s), et le système doit être armé. "
    "(3) Elle publie alors un événement <code>detect</code>. (4–5) Le PC prend une capture et identifie l'objet, "
    "puis publie le résultat. (6–7) Node-RED applique la règle 5 et, si besoin, publie une alerte que la station et "
    "le tableau de bord reçoivent. (8) Quand plus rien n'est vu pendant 1,5 s, la station publie <code>clear</code>.",
    "Un second chemin, plus court, ne passe pas par l'IA : si le capteur ultrason voit un objet entrer dans la zone, "
    "la station déclenche aussitôt son alarme locale et publie <code>event intrusion</code> avec la distance. "
    "Node-RED (règle 7) le transforme en alerte, et le service Python envoie sur Telegram une photo prise au même "
    "instant par chaque caméra active."
))

# ---------- 4. Perception
A(h1(4, "Couche perception"))
A(h2("4.1", "Capteurs"))
A(P(
    "L'énoncé demande au moins deux capteurs de natures différentes. Dans la version fixe du projet, le smartphone "
    "joue le rôle de module capteur : l'application <i>IP Webcam</i> donne accès à sa caméra et à ses capteurs "
    "par le réseau."
))
A(table(
    ["Capteur", "Nature de la mesure", "Utilisation"],
    [["Caméra du smartphone", "image (flux vidéo MJPEG)", "détection et identification par IA"],
     ["Capteur ultrason HC-SR04 (station)", "distance (2 cm à 4 m, temps de vol d'une onde à 40 kHz)",
      "barrière invisible : intrusion si un objet passe à moins de 80 cm et 20 cm plus près que la scène vide"],
     ["Capteur de lumière du smartphone", "luminosité (convertie en %)", "mode nuit : en dessous de 30 %, la torche s'allume"],
     ["Microphone du smartphone", "niveau sonore (dB)", "affiché et enregistré avec l'état de la station"],
     ["Bouton ARM (D7) et touche FLASH (station)", "entrée tout-ou-rien", "armer / désarmer ; pendant une alarme : la couper"],
     ["Fil tactile GPIO 4 (version ESP32)", "capacité (touchRead)", "détection d'une tentative de manipulation"]],
    "capteurs utilisés"))
A(h2("4.2", "Actionneurs"))
A(table(
    ["Actionneur", "Broche", "Rôle"],
    [["LED « armé » (verte)", "D1", "allumée quand le système est armé"],
     ["LED « présence » (jaune)", "D2", "allumée quand la caméra ou le capteur ultrason voit quelque chose"],
     ["LED « alarme » (rouge)", "RX (GPIO3)", "clignote vite pendant l'alarme, jusqu'à l'arrêt manuel"],
     ["Buzzer passif", "entre D8 et D5", "sirène à deux tons (2,2 et 3 kHz) pendant l'alarme, bip au démarrage"],
     ["LED intégrée de la carte", "D4", "clignote pendant la connexion Wi-Fi et pendant l'alarme"],
     ["Torche du smartphone", "commande HTTP", "éclairage de la scène la nuit"]],
    "actionneurs pilotés par le système"))
A(P(
    "Le buzzer passif, branché entre une broche et la masse, était à peine audible : une broche de l'ESP8266 ne "
    "fournit que 3,3 V et peu de courant. Nous l'avons donc monté en <b>push-pull</b> entre D8 et D5 : le "
    "générateur d'ondes de l'ESP8266 joue la même note sur les deux broches, décalée d'une demi-période "
    "(<code>startWaveform</code> en mode « phase verrouillée »). Quand une broche est à 3,3 V, l'autre est à 0 V : "
    "le buzzer voit +3,3 V puis −3,3 V, soit deux fois plus d'amplitude et environ quatre fois plus de puissance. "
    "D5 étant pris, la LED rouge est passée sur la broche RX ; c'est possible car la station n'utilise le port série "
    "qu'en émission (<code>SERIAL_TX_ONLY</code>), les journaux et le téléversement fonctionnent toujours.",
    "Depuis la mise à jour du 9 décembre, l'alarme ne s'arrête plus seule au bout de 30 s : elle continue jusqu'à "
    "un arrêt manuel (bouton, touche FLASH ou tableau de bord). Après un arrêt manuel, les nouvelles alarmes sont "
    "ignorées pendant 60 s, le temps de quitter la zone."
))
A(h2("4.3", "Microcontrôleur"))
A(P(
    "La carte utilisée est une NodeMCU v1.0 (module ESP-12E, puce ESP8266EX, 4 Mo de mémoire flash, convertisseur "
    "USB-série CP2102). Elle fonctionne en 3,3 V et se connecte uniquement aux réseaux Wi-Fi 2,4 GHz. Par rapport à "
    "l'ESP32 prévu au départ, elle a un seul cœur, moins de mémoire et pas de capteur tactile, mais elle suffit "
    "largement : la station ne fait que compter des détections, gérer quatre entrées/sorties et échanger des "
    "messages MQTT. Les parties propres à chaque puce sont isolées par <code>#ifdef ESP8266</code>."
))
A(h2("4.4", "Schéma de câblage"))
A(P(
    "La figure 3 reprend le câblage réel : la carte est enfoncée dans la breadboard (rangées b et i, colonnes 1 à "
    "15), chaque broche se prolonge donc par le trou libre de la rangée j. Le capteur ultrason reste hors de la "
    "breadboard, relié par quatre fils femelle–mâle. Les guides pas à pas sont dans <code>docs/</code>."
))
A(fig(wiring_full_svg(), "câblage complet de la station sur breadboard (ESP8266 NodeMCU, HC-SR04 hors breadboard)", "100%"))
A(table(
    ["Élément", "Broche NodeMCU", "Trous de la breadboard"],
    [["LED « armé » (verte)", "D1 (GPIO5)", "D1 (j14) → f18 · résistance g18–g21 · LED + j21, − rail bleu"],
     ["LED « présence » (jaune)", "D2 (GPIO4)", "D2 (j13) → f24 · résistance g24–g27 · LED + j27, − rail bleu"],
     ["LED « alarme » (rouge)", "RX (GPIO3)", "RX (j4) → f30 · résistance g30–g33 · LED + j33, − rail bleu"],
     ["Bouton ARM", "D7 (GPIO13)", "bouton à cheval sur la rainure · D7 (j6) → h37 · GND (a6) → a39"],
     ["HC-SR04", "D0 (TRIG), D6 (ECHO)", "VCC → a1 (VIN 5 V) · TRIG → j15 · GND → rail bleu · ECHO → rail rouge, résistance 1 kΩ rail rouge → j7 (D6)"],
     ["Buzzer passif", "D8 (GPIO15) + D5 (GPIO14)", "D8 (j5) → f42 · 100 Ω g42–g45 · pattes j45 et j48 · D5 (j8) → f48"],
     ["Masse", "G", "G (j9) → rail bleu du bas"]],
    "brochage de la station"))
A(P(
    "Chaque LED est protégée par une résistance (100 Ω à 1 kΩ). Avec une tension de sortie de 3,3 V et une chute "
    "d'environ 2 V dans la LED, le courant vaut au plus (3,3 − 2) / 100 ≈ 13 mA, sous la limite d'une broche de "
    "l'ESP8266. Le bouton est câblé entre la broche et la masse et lu avec la résistance de tirage interne "
    "(<code>INPUT_PULLUP</code>) : un appui donne un niveau bas, avec un anti-rebond de 40 ms.",
    "Le HC-SR04 doit être alimenté en 5 V (broche VIN, qui vient de l'USB) : en 3,3 V il ne répond pas, ce qui nous "
    "a d'abord donné des mesures de « 0 cm ». Sa sortie ECHO vaut alors 5 V, trop pour une entrée de l'ESP8266 ; la "
    "résistance de 1 kΩ en série limite le courant à environ 1 mA, absorbé par la diode de protection de la broche. "
    "Le rail rouge, inutilisé par ailleurs, sert seulement à relier ECHO et cette résistance. Enfin, D3 et D4 "
    "restent libres : une charge sur ces broches empêche la carte de démarrer."
))
A(h2("4.5", "Simulation Wokwi"))
A(P(
    "La version ESP32 de la station est simulée dans Wokwi avec le même fichier <code>solarsense_node.ino</code> "
    "et un fichier <code>diagram.json</code> qui décrit le circuit (LED sur les GPIO 27, 25 et 26, boutons sur 32 et "
    "33, fil tactile sur 4). La carte simulée se connecte au réseau <i>Wokwi-GUEST</i> et au broker public "
    "<code>broker.hivemq.com</code> avec la racine de topics <code>solarsense-g5</code>. Grâce au pont décrit au "
    "chapitre 5, les détections faites par la webcam du PC arrivent à la carte simulée, et ses événements "
    "arrivent dans notre base et dans le tableau de bord."
))

# ---------- 5. Réseau
A(h1(5, "Couche réseau / passerelle"))
A(h2("5.1", "Rôle de la passerelle"))
A(P(
    "L'ESP8266 joue le rôle de passerelle entre le monde physique (LED, boutons) et le réseau. Il se connecte au "
    "Wi-Fi, ouvre une connexion MQTT avec le broker, s'abonne aux topics qui le concernent et publie son état deux "
    "fois par seconde. S'il perd la connexion, il la rétablit automatiquement (nouvel essai toutes les 2 s) et "
    "republie les événements <code>online</code> et <code>ready</code>."
))
A(h2("5.2", "Choix du protocole MQTT"))
A(P(
    "Nous avons choisi MQTT plutôt que HTTP. Avec HTTP, la station devrait interroger le serveur régulièrement pour "
    "savoir s'il y a une alarme, ce qui ajoute du délai et du trafic inutile. MQTT fonctionne en "
    "<i>publish/subscribe</i> au-dessus d'une connexion TCP qui reste ouverte : la station reçoit l'alerte dès "
    "qu'elle est publiée, et un même message peut être reçu par plusieurs abonnés (Node-RED, tableau de bord, "
    "service Python) sans que l'émetteur les connaisse. L'en-tête d'un message MQTT ne fait que quelques octets, "
    "ce qui convient à un microcontrôleur. Côté ESP8266, nous utilisons les bibliothèques PubSubClient et "
    "ArduinoJson.",
))
A(h2("5.3", "Le broker Mosquitto"))
A(P("Mosquitto tourne dans un conteneur Docker sur le PC, avec quatre points d'écoute :"))
A(table(
    ["Port", "Protocole", "Utilisé par", "Accès"],
    [["1883", "MQTT (avec mot de passe)", "Node-RED, tests locaux", "PC uniquement (127.0.0.1)"],
     ["8883", "MQTT sur TLS", "station ESP, service Python", "réseau local"],
     ["9001", "MQTT sur WebSocket", "tableau de bord dans le navigateur", "réseau local"],
     ["9443", "MQTT sur WebSocket sécurisé (wss)", "tableau de bord en mode HTTPS", "réseau local"]],
    "points d'écoute du broker"))
A(h2("5.4", "Topics et format des messages"))
A(P(
    "Tous les messages sont des objets JSON courts. La racine des topics est <code>solarsense</code> sur notre "
    "broker et <code>solarsense-g5</code> sur le broker public."
))
A(table(
    ["Topic", "Émetteur → récepteurs", "Exemple de contenu"],
    [["<code>status</code>", "station → Node-RED, application (2 fois/s)",
      '<code>{"state":"watch","obj":true,"label":"person","zone":"left","armed":true,"alarm":false,"light":63,"night":false}</code>'],
     ["<code>event</code>", "station → Node-RED, PC, application",
      '<code>{"type":"detect","label":"person","zone":"left","armed":true}</code> ; types : detect, clear, armed, disarmed, alarm_off, online, ready'],
     ["<code>vision</code>", "PC → station, Node-RED, application",
      'flux : <code>{"yolo":"person","conf":0.91,"dx":-0.21,"zone":"left"}</code> ; résultat : <code>{"desc":"an unknown person","known":false}</code> ; capteurs : <code>{"phone":{"light_pct":45,"sound_db":52}}</code>'],
     ["<code>alert</code>", "Node-RED → station, PC, application",
      '<code>{"level":"alarm","label":"person","desc":"an unknown person","zone":"left"}</code>'],
     ["<code>cmd</code>", "application → station, Node-RED",
      '<code>{"armed":true}</code> ou <code>{"alarm":"off"}</code>']],
    "topics MQTT", cls="small"))
A(P(
    "La valeur <code>dx</code> est la position horizontale du centre de l'objet dans l'image, entre −0,5 (bord "
    "gauche) et +0,5 (bord droit). La station en déduit la zone : au-delà de ±0,17 l'objet est à gauche ou à "
    "droite, sinon au centre."
))
A(h2("5.5", "Problème rencontré : isolation des clients du point d'accès"))
A(P(
    "Pour les essais, le PC et la station étaient connectés au point d'accès Wi-Fi d'un téléphone. La station se "
    "connectait bien au Wi-Fi, mais la connexion MQTT vers le PC échouait (code d'erreur −2 de PubSubClient). En "
    "cherchant, nous avons constaté que le PC ne recevait même pas de réponse ARP de la carte : le point d'accès "
    "<b>isole les appareils</b> les uns des autres et ne leur laisse que l'accès à Internet.",
    "Plutôt que de dépendre d'un routeur que nous n'avions pas, nous avons utilisé le mode « broker public » prévu "
    "pour Wokwi : la station publie sur <code>broker.hivemq.com</code> (port 1883), et le pont Python recopie les "
    "messages vers notre Mosquitto. Chaque topic ne circule que dans un seul sens dans le pont, ce qui évite qu'un "
    "message tourne en boucle. Cette solution fonctionne, mais elle n'est pas chiffrée : elle ne sert que pour les "
    "tests, et sur un réseau classique la station utilise directement le port TLS 8883 (voir chapitre 9).",
))
A(h2("5.6", "Transport de la vidéo"))
A(P(
    "La vidéo ne passe pas par MQTT : un flux de plusieurs images par seconde serait trop lourd pour le broker et "
    "inutile pour la station. Le service Python lit directement le flux MJPEG du téléphone en HTTP "
    "(<code>http://&lt;ip-du-téléphone&gt;:8080/video</code>) et renvoie au tableau de bord sa propre version "
    "annotée (cadres YOLO, état de la station). Plusieurs caméras peuvent être ajoutées depuis le tableau de bord."
))

# ---------- 6. Traitement
A(h1(6, "Couche traitement"))
A(h2("6.1", "Règles de décision"))
A(P(
    "Les règles du cahier des charges ont été adaptées à une station fixe. La confirmation se fait maintenant sur "
    "les images de la caméra ; l'ultrason, revenu comme barrière fixe, a sa propre confirmation (cinq mesures de "
    "suite). Le principe reste le même : ne pas réagir à une seule mesure isolée."
))
A(table(
    ["Règle", "Exécutée par", "Condition", "Action"],
    [["1. Confirmation", "station", "≥ 7 détections YOLO consécutives (≈ 1,3 s), écart < 1 s", "la présence est confirmée"],
     ["2. Armement", "station", "le système doit être armé", "publie <code>event detect</code>, LED présence fixe"],
     ["4. Perte", "station", "rien vu pendant 1,5 s", "publie <code>event clear</code>"],
     ["5. Alarme", "Node-RED", "objet de la liste surveillée, système armé, visage non reconnu, une seule alarme par détection",
      "publie <code>alert</code> niveau <i>alarm</i> ; sinon simple information dans l'historique"],
     ["6. Nuit", "station + PC", "luminosité du téléphone < 30 %", "<code>night:true</code>, le PC allume la torche"],
     ["7. Intrusion", "station + Node-RED", "HC-SR04 : objet < 80 cm et 20 cm plus près que la scène vide pendant 0,5 s, système armé",
      "alarme locale immédiate, <code>event intrusion</code> ; Node-RED publie <code>alert</code> niveau <i>alarm</i> (aussi pour <code>tamper</code>)"],
     ["Fin d'alarme", "station", "bouton, touche FLASH ou commande « couper » (pas d'arrêt automatique)",
      "arrêt de l'alarme, <code>event alarm_off</code>, nouvelles alarmes ignorées 60 s"]],
    "règles de décision"))
A(P(
    "La règle 3 du cahier (suivi de la cible par le servomoteur) n'a plus de sens sans tourelle ; elle est remplacée "
    "par l'indication de la zone (gauche, centre, droite)."
))
A(h2("6.2", "Le flux Node-RED"))
A(P(
    "Le flux Node-RED (figure 4) reçoit tous les topics avec un seul nœud <i>mqtt in</i> sur <code>solarsense/#</code>, "
    "puis les aiguille selon le topic. Chaque branche transforme le message en un point de l'historique. La branche "
    "<code>vision</code> contient la règle 5 : elle ne traite que les résultats d'identification (le flux à 5 "
    "messages par seconde est ignoré), cherche dans la description un mot de la liste surveillée (personne, chat, "
    "chien, oiseau, drone…) et vérifie que le système est armé et que le visage n'est pas celui d'un membre connu."
))
A(fig(F.nodered(), "flux Node-RED (reproduction simplifiée de l'éditeur)", "92%"))
A(P(
    "Comme la réponse de l'IA peut arriver après une nouvelle détection, chaque détection reçoit un identifiant "
    "(<code>detect_id</code>) et Node-RED garde la liste des vingt dernières détections déjà alarmées : une même "
    "détection ne déclenche jamais deux alarmes."
))
A(h2("6.3", "Stockage dans InfluxDB"))
A(P(
    "L'historique est écrit dans InfluxDB 2.7, dans le bucket <code>detections</code>. Node-RED construit chaque "
    "écriture au format <i>line protocol</i> et l'envoie par une requête HTTP authentifiée par jeton. Chaque point "
    "est horodaté à la milliseconde."
))
A(table(
    ["Mesure", "Tags", "Champs principaux", "Points enregistrés*"],
    [["status", "state", "obj, label, zone, armed, alarm, light, sound, night", "11 006"],
     ["event", "type", "label, zone, armed, night", "354"],
     ["alert", "level", "label, desc, zone, reason", "88"],
     ["cmd", "–", "armed, alarm", "11"]],
    "structure de l'historique (* points enregistrés au 7 décembre 2026)"))
A(P(
    "Une base de séries temporelles convient bien ici : on n'a jamais besoin de modifier un point, seulement d'en "
    "ajouter et de les relire par période. Le tableau de bord interroge InfluxDB à travers le service Python, qui "
    "garde le jeton côté serveur."
))
A(h2("6.4", "Traitement par intelligence artificielle"))
A(P(
    "L'IA tourne sur le PC, car un microcontrôleur n'a ni la mémoire ni la puissance nécessaires. Le traitement se "
    "fait en deux étapes."
))
A(h3("Étape 1 : détection avec YOLOv8n"))
A(P(
    "YOLOv8n (Ultralytics), pré-entraîné sur les 80 classes du jeu COCO, analyse chaque image et donne pour chaque "
    "objet un cadre, une classe et un score de confiance. Nous ne gardons que ce qui peut être un intrus : personne, "
    "chat, chien, oiseau, cheval, mouton, vache, ours, ainsi que le téléphone (pour la démonstration avec la photo "
    "d'un animal affichée sur un écran). Sur notre PC, YOLOv8n traite une image en environ 70 ms, soit à peu près "
    "14 images par seconde. Quand plusieurs caméras sont actives, elles sont analysées à tour de rôle et la "
    "détection la plus forte est envoyée à la station."
))
A(h3("Étape 2 : identification au moment de la détection"))
A(P(
    "Quand la station confirme une détection, le service prend une capture et identifie l'objet dans le cadre "
    "YOLO. Pour une personne, un détecteur de visages (YuNet) puis un modèle de reconnaissance (SFace) comparent "
    "le visage aux photos des membres du groupe enregistrées dans <code>vision/faces/</code>. Un membre reconnu "
    "n'entraîne pas d'alarme. Pour un animal, un classifieur EfficientNet-B0 entraîné sur ImageNet donne l'espèce "
    "(par exemple « Labrador retriever »). Cette étape prend environ 0,2 s.",
    "Le cahier des charges prévoyait un modèle de vision multimodal local via Ollama (Gemma 3 ou Qwen2.5-VL). Nous "
    "l'avons testé, mais notre PC n'a pas de carte graphique (processeur Intel Core i5-10310U) : moondream répond "
    "en environ 30 s par image, Gemma 3 4B en 90 s environ et Qwen2.5-VL dépasse deux minutes. C'est incompatible "
    "avec l'objectif de 5 s. Le modèle de langage reste disponible en option (<code>--stage2 llm</code>) et nous "
    "l'avons utilisé pour la comparaison du chapitre 8.",
))

# ---------- 7. Application
A(h1(7, "Couche application"))
A(h2("7.1", "Le tableau de bord web"))
A(P(
    "Le tableau de bord est une application web (HTML, CSS et JavaScript) servie par le service Python (Flask) sur "
    "le port 5000. Il se connecte directement au broker en MQTT sur WebSocket grâce à la bibliothèque MQTT.js, ce "
    "qui lui permet de recevoir les messages en temps réel sans recharger la page. Il fonctionne sur PC et sur "
    "téléphone, en français et en anglais."
))
A(img("dash_alarme.png", "tableau de bord pendant une alarme (essai avec la caméra simulée)", "92%"))
A(P("On y trouve :"))
A(UL(
    "l'état de la station (surveillance, détection, ALARME, hors ligne) et la zone où se trouve l'objet ;",
    "la vidéo en direct de chaque caméra, avec les cadres de YOLO, et un formulaire pour ajouter une caméra par son adresse IP ;",
    "le résultat de l'identification par IA, avec la classe YOLO, la confiance et le temps de réponse ;",
    "des compteurs (détections, alarmes, dernière détection) et l'historique des événements ;",
    "les boutons Armer, Désarmer et Couper l'alarme, ainsi que la luminosité et le niveau sonore du téléphone.",
))
A(img("multicam.png", "partie vidéo avec plusieurs caméras (le visage de la webcam a été flouté pour le rapport)", "80%"))
A(P(
    "Le flux vidéo affiché est produit par le service Python indépendamment de l'analyse YOLO, ce qui permet de "
    "garder une vidéo fluide (environ 12 images par seconde) même quand l'IA est plus lente."
))
A(h2("7.2", "Commandes et alertes"))
A(P(
    "Les trois boutons publient sur le topic <code>cmd</code> : <code>{\"armed\":true}</code>, "
    "<code>{\"armed\":false}</code> ou <code>{\"alarm\":\"off\"}</code>. La station applique la commande et "
    "confirme par un événement, que le tableau de bord affiche ; on voit donc tout de suite si l'ordre a bien été "
    "reçu. Les mêmes actions sont possibles sur la station avec le bouton ARM et la touche FLASH.",
    "Lorsqu'une alerte de niveau <i>alarm</i> arrive, un bandeau rouge apparaît en haut de la page avec la "
    "description de l'objet et un bouton pour couper l'alarme, et l'alarme est ajoutée à l'historique avec la "
    "capture.",
    "Chaque alarme est aussi envoyée sur <b>Telegram</b> par le bot <i>@solarsense_g5_alarm_bot</i>, uniquement aux "
    "conversations des membres enregistrés (<code>TELEGRAM_CHAT_IDS</code>). Pour une alarme décidée par l'IA, le "
    "message contient la capture analysée et sa description ; pour une intrusion détectée par l'ultrason, le service "
    "prend une image fraîche de chaque caméra active et les envoie en un seul album. Un délai de 30 s entre deux "
    "messages évite d'inonder les téléphones. Le script <code>vision/telegram_setup.py</code> configure le bot "
    "(il détecte les membres qui ont appuyé sur START) et envoie une alerte de test.",
))

# ---------- 8. Tests
A(h1(8, "Tests et résultats"))
A(h2("8.1", "Conditions de test"))
A(P(
    "Les essais ont été faits sur un ordinateur portable sans carte graphique (Intel Core i5-10310U) qui héberge "
    "Mosquitto, Node-RED et InfluxDB dans Docker, ainsi que le service d'IA et le tableau de bord. La station "
    "ESP8266 était alimentée par le port USB du PC et connectée soit au point d'accès d'un téléphone, soit à une box "
    "domestique (essais des 8, 9 et 10 décembre). Selon les essais, "
    "la caméra était le smartphone, la webcam du PC ou une caméra simulée qui fait passer un intrus devant "
    "l'objectif à intervalles réguliers."
))
A(h2("8.2", "Scénarios testés"))
A(table(
    ["N°", "Scénario", "Résultat attendu", "Résultat observé", "Statut"],
    [["T1", "Mise sous tension de la station", "connexion Wi-Fi puis MQTT, événements online et ready",
      "connectée en quelques secondes, LED testées au démarrage", "Réussi"],
     ["T2", "Désarmer puis armer depuis le PC", "LED « armé » éteinte puis allumée, événements reçus",
      "disarmed / armed reçus en moins d'une seconde", "Réussi"],
     ["T3", "12 détections « person » en 1,8 s", "detect confirmé, puis clear 1,5 s après la dernière",
      "detect (zone centre) puis clear 3 s plus tard", "Réussi"],
     ["T4", "Alerte de Node-RED", "LED d'alarme et LED de la carte clignotent",
      "« [alarm] ON » sur la station, LED en alternance", "Réussi"],
     ["T5", "Couper l'alarme à distance", "fin de l'alarme", "« alarm off (remote command) »", "Réussi"],
     ["T6", "Appui sur la touche FLASH", "alarme coupée", "appuis reconnus (3 pendant l'essai)", "Réussi"],
     ["T7", "Appui sur le bouton ARM (D7)", "bascule armé / désarmé", "7/12 : aucun appui (fil sur D3) ; 9/12 après recâblage : reconnu", "Réussi (2ᵉ essai)"],
     ["T8", "Connexion TLS (8883) sur le point d'accès du téléphone", "connexion au broker du PC",
      "échec : clients isolés par le point d'accès ; contourné par le broker public", "Contourné"],
     ["T9", "Chaîne complète avec la caméra simulée", "détection → identification → alarme → tableau de bord",
      "alarme affichée et enregistrée dans InfluxDB", "Réussi"],
     ["T10", "Connexion TLS directe sur une box domestique", "connexion au broker du PC sur 8883",
      "connectée en quelques secondes (8 et 10/12), après ajout du nom DNS au certificat", "Réussi"],
     ["T11", "Mesure du HC-SR04 face à un mur", "distance stable",
      "« 0 cm » tant que VCC était mal branché ; puis 208 à 210 cm, stable", "Réussi"],
     ["T12", "Événement intrusion → règle 7", "Node-RED publie une alerte <i>alarm</i>",
      "alerte reçue avec « something 42 cm in front of the station »", "Réussi"],
     ["T13", "Alerte Telegram de test", "message avec photo sur le téléphone", "reçue par le membre enregistré", "Réussi"],
     ["T14", "Buzzer passif", "sirène audible", "à peine audible entre D8 et GND ; audible en push-pull D8/D5", "Réussi (après modification)"]],
    "scénarios de test sur le montage réel (7 au 10 décembre 2026)", cls="small"))
A(P(
    "Le premier échec du test T7 venait du montage et non du programme : la station a bien reconnu les appuis sur la touche "
    "FLASH, qui est lue de la même façon. Les appuis sur le bouton de la breadboard étaient d'ailleurs reconnus "
    "comme des appuis sur FLASH, ce qui laisse penser que le fil était branché sur D3 au lieu de D7."
))
A(h2("8.3", "Mesures"))
A(table(
    ["Mesure", "Résultat", "Méthode"],
    [["Délai détection → décision d'alarme", "médiane 0,37 s ; moyenne 0,41 s ; max 4,3 s",
      "écart entre <code>event detect</code> et l'alerte suivante dans InfluxDB, 77 détections"],
     ["Identification légère (étape 2)", "≈ 0,2 s ; de 21 à 335 ms dans les journaux du 7 décembre",
      "champ <code>latency_ms</code> publié par le service"],
     ["YOLOv8n seul", "≈ 70 ms par image (≈ 14 images/s)", "compteur d'images analysées par seconde du service"],
     ["Vidéo affichée", "≈ 12 images/s", "flux du tableau de bord"],
     ["Classification sur 6 images de test", "6 / 6 catégories correctes", "oiseau, bus, chat, chien, cheval, personne"],
     ["LLM moondream sur les mêmes images", "6 / 6 correctes, 22 à 32 s par image (30,4 s en moyenne)",
      "<code>vision/benchmark_llm.py</code>"]],
    "mesures obtenues"))
A(P(
    "Le délai maximal de 4,3 s correspond aux cas où l'IA était occupée par une autre caméra. Nous avons aussi "
    "remarqué que lorsque trois flux vidéo sont analysés en même temps et qu'un autre programme utilise le "
    "processeur, le temps de YOLO monte à environ 2 s par image : sur ce PC, le nombre de caméras est donc la "
    "principale limite.",
))
A(h2("8.4", "Bilan par rapport au cahier des charges"))
A(table(
    ["Exigence", "Visé", "Obtenu", "Atteint ?"],
    [["Décision après détection", "< 1 s", "0,37 s (médiane)", "Oui"],
     ["Identification IA locale", "< 5 s", "≈ 0,2 s (légère) ; ≈ 30 s (LLM)", "Oui avec l'identification légère"],
     ["Vidéo", "≥ 10 images/s", "≈ 12 images/s", "Oui"],
     ["Fausses alertes", "confirmation sur plusieurs mesures", "7 détections (≈ 1,3 s) ; ultrason : 5 mesures", "Oui"],
     ["Au moins 2 capteurs de natures différentes", "2", "caméra, ultrason, lumière, son", "Oui"],
     ["Alerte à distance", "notification", "Telegram avec photo, en quelques secondes", "Oui"],
     ["Communication sécurisée", "identifiants + TLS", "TLS sur box domestique ; broker public sans TLS seulement sur un point d'accès qui isole", "Oui (sauf point d'accès isolant)"],
     ["Évaluation de l'IA", "≈ 40 images", "6 images", "Non (à compléter)"]],
    "bilan des exigences"))
A(h2("8.5", "Limites"))
A(UL(
    "l'IA dépend d'un PC ; sans carte graphique, plusieurs caméras ralentissent fortement l'analyse ;",
    "l'évaluation sur 40 images prévue dans le cahier des charges n'a été faite que sur 6 images ;",
    "aucune photo de membre n'était enregistrée lors des essais : toutes les personnes étaient donc « inconnues » ;",
    "le point d'accès du téléphone isole les appareils, ce qui nous a obligés à passer par un broker public non chiffré ;",
    "l'ESP8266 n'a pas de capteur tactile : la détection de manipulation n'existe que dans la version ESP32 ;",
    "le HC-SR04 ne mesure que dans un cône étroit (≈ 15°) : c'est une barrière, pas une surveillance de toute la pièce ;",
    "le buzzer passif reste modeste même en push-pull ; un buzzer actif 5 V serait plus fort.",
))

# ---------- 9. Sécurité
A(h1(9, "Sécurité"))
A(P(
    "Un système d'alarme est une cible intéressante : si quelqu'un peut le désarmer ou empêcher les alertes, il ne "
    "sert plus à rien. Nous avons listé les principales menaces et les mesures prises."
))
A(table(
    ["Menace", "Mesure mise en place"],
    [["Écoute des messages sur le réseau", "MQTT sur TLS (port 8883) avec notre propre autorité de certification ; le certificat du broker est vérifié par la station"],
     ["Client MQTT non autorisé", "connexion anonyme interdite (<code>allow_anonymous false</code>) ; un compte et un mot de passe par client : esp32, nodered, vision, app"],
     ["Commande malveillante (désarmer le système)", "listes de contrôle d'accès par topic : seuls l'application et Node-RED peuvent écrire sur <code>cmd</code> ; la station ne peut écrire que <code>status</code> et <code>event</code>"],
     ["Accès au tableau de bord", "authentification par mot de passe ; service accessible uniquement sur le réseau local"],
     ["Accès aux services internes", "Node-RED (avec connexion administrateur), InfluxDB et le port MQTT 1883 n'écoutent que sur 127.0.0.1"],
     ["Fuite des secrets", "mots de passe dans <code>server/.env</code> et <code>secrets.h</code>, générés par script et exclus des archives partagées"],
     ["Alertes envoyées à des inconnus", "le bot Telegram n'écrit qu'aux identifiants de conversation des membres du groupe"]],
    "menaces et mesures de sécurité"))
A(P("Les droits par topic sont définis dans le fichier d'ACL de Mosquitto (extrait) :"))
A(code("user esp32\ntopic write solarsense/status\ntopic write solarsense/event\ntopic read  solarsense/cmd\n\nuser app\ntopic read  solarsense/#\ntopic write solarsense/cmd"))
A(P(
    "Nous connaissons aussi les limites de ces mesures. Le mode « broker public » utilisé pour contourner "
    "l'isolation du point d'accès n'est pas chiffré, et n'importe qui connaissant la racine des topics pourrait y "
    "publier : il ne doit servir qu'aux tests. L'authentification du tableau de bord passe en clair si on n'active "
    "pas le mode HTTPS (prévu avec <code>--https</code> et le port wss 9443). Enfin, le certificat du broker est lié "
    "à l'adresse IP du PC : il faut le régénérer (<code>server/make_certs.sh</code>) quand le PC change de réseau."
))

# ---------- 10. Conclusion
A(h1(10, "Conclusion et perspectives"))
A(P(
    "SolarSense réalise une chaîne IoT complète : la caméra et les capteurs du téléphone, une station "
    "ESP8266 qui confirme les détections et pilote les LED, un broker MQTT sécurisé, des règles Node-RED, un "
    "historique InfluxDB et un tableau de bord en temps réel. La séparation entre une détection rapide (YOLO et la "
    "station, environ 0,4 s jusqu'à la décision) et une identification plus fine nous a permis de respecter les "
    "temps de réponse du cahier des charges sur un PC modeste.",
    "Ce projet nous a surtout appris à nous adapter. Il a fallu transformer la tourelle en station fixe après la "
    "perte du servomoteur, changer de microcontrôleur quand les ESP32 sont tombés en panne, et trouver une solution "
    "quand le réseau empêchait la carte de joindre le PC. Avoir gardé les mêmes topics et le même format de messages "
    "pour la carte réelle, la simulation Wokwi et le jumeau Python nous a beaucoup aidés : à chaque problème "
    "matériel, le reste du système continuait de fonctionner.",
))
A(P("Les améliorations que nous envisageons :"))
A(UL(
    "terminer l'évaluation sur 40 images et comparer deux tailles de modèle, comme prévu ;",
    "ajouter un capteur PIR à la station, pour une vraie seconde confirmation indépendante de la caméra ;",
    "enregistrer les visages des membres du groupe et ajouter des commandes au bot Telegram (armer, désarmer, photo) ;",
    "utiliser un routeur dédié pour garder le chiffrement TLS de bout en bout ;",
    "remonter la tourelle avec un nouveau servomoteur pour suivre la cible ;",
    "faire tourner l'IA sur une carte dédiée (Raspberry Pi 5 avec accélérateur, Jetson) et alimenter la station "
    "par un petit panneau solaire, ce qui justifierait pleinement le nom du projet.",
))

# ---------- 11. Répartition
A(h1(11, "Répartition des tâches"))
A(table(
    ["Membre", "Contributions principales"],
    [["Adnane ERRAOUFI<br><i>chef de projet</i>",
      "Coordination du groupe et échanges avec les encadrants ; cahier des charges ; flux Node-RED (règles de décision) ; base InfluxDB et historique ; rédaction du rapport"],
     ["Charaf Eddine NAAI",
      "Couche perception : firmware de la station (ESP32 puis ESP8266), câblage et schéma, simulation Wokwi ; communication MQTT côté station ; tests du montage"],
     ["Reda TMALLATI",
      "Traitement IA (YOLO, identification) et service Python ; tableau de bord web ; sécurité (TLS, mots de passe, ACL, Docker) ; mesures de performance"]],
    "répartition des tâches"))
A(P(
    "Les décisions importantes (changement de version, choix des règles, préparation de la soutenance) ont été "
    "prises ensemble, et chacun a participé aux tests de la chaîne complète."
))

# ---------- 12. Références et annexes
A(h1(12, "Références et annexes"))
A(h2("12.1", "Références"))
A('<ol class="refs">' + "".join(f"<li>{r}</li>" for r in [
    "OASIS, <i>MQTT Version 3.1.1</i>, OASIS Standard, 2014.",
    "Eclipse Foundation, <i>Mosquitto – documentation</i> (mosquitto.conf, ACL, TLS), mosquitto.org.",
    "OpenJS Foundation, <i>Node-RED – documentation utilisateur</i>, nodered.org.",
    "InfluxData, <i>InfluxDB 2.7 – line protocol et API d'écriture</i>, docs.influxdata.com.",
    "Ultralytics, <i>YOLOv8 – documentation</i>, docs.ultralytics.com.",
    "M. Tan, Q. Le, « EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks », ICML 2019.",
    "OpenCV, <i>Modèles YuNet (détection de visages) et SFace (reconnaissance de visages)</i>, OpenCV Zoo.",
    "ESP8266 Community, <i>Arduino core for ESP8266</i> (WiFi, BearSSL), arduino-esp8266.readthedocs.io.",
    "N. O'Leary, <i>PubSubClient</i> ; B. Blanchon, <i>ArduinoJson 7</i> – documentation des bibliothèques.",
    "Wokwi, <i>ESP32 simulation – documentation</i>, docs.wokwi.com.",
    "Pr. A. Grif, Pr. A. Satif, Pr. A. Abouhilal, <i>Cours d'Internet des Objets</i> et énoncé du PFM, FSSM, 2026/2027.",
]) + "</ol>")
A(h2("12.2", "Code source"))
A(P(
    "Le code complet (firmware, service Python, tableau de bord, flux Node-RED, configuration Docker) est publié "
    "sur GitHub : <a href=\"https://github.com/tmallatireda-rdt/SolarSense\">github.com/tmallatireda-rdt/SolarSense</a>. "
    "Le dépôt contient un README et un fichier <code>HOW_TO_RUN.txt</code> qui expliquent comment lancer le projet, "
    "ainsi que ce rapport et le schéma de câblage (<code>docs/</code>). Les mots de passe, les clés TLS et les "
    "réglages Wi-Fi n'y sont pas : ils sont générés sur chaque PC par les scripts. Les principales commandes :"
))
A(code("server/setup.sh                         # une fois : mots de passe, certificats, Docker\n"
       "./run_sim.sh                            # démonstration complète sans matériel\n"
       "SOURCE=http://<ip-telephone>:8080/video ./run_wokwi.sh   # station réelle + pont\n"
       "# puis http://localhost:5000 (tableau de bord)"))
A(h2("12.3", "Annexe A – Décision de la station (firmware)"))
A(P("Fonction appelée à chaque tour de boucle : confirmation (règles 1 et 2) et perte de la cible (règle 4)."))
A(code(ex_decide))
A(P("Réception du flux de détection envoyé par le PC (topic <code>vision</code>) :"))
A(code(ex_vision))
A(h2("12.4", "Annexe B – Règle 5 dans Node-RED"))
A(code(ex_rule5))
A(h2("12.5", "Annexe C – Publication des détections par le service Python"))
A(code(ex_pub))
A(h2("12.6", "Annexe D – Listes de contrôle d'accès de Mosquitto"))
A(code(ex_acl))

# ----------------------------------------------------------------- page layout
CSS = """
@page { size: A4; margin: 24mm 22mm 22mm 25mm;
  @bottom-center { content: counter(page); font-family: 'Liberation Serif', serif; font-size: 11pt; }
  @top-right { content: "PFM IoT – Groupe 5 – SolarSense"; font-family: 'Liberation Serif', serif; font-size: 9pt; color: #666; } }
@page :first { @bottom-center { content: none; } @top-right { content: none; } }
html { font-family: 'Liberation Serif', 'Times New Roman', serif; font-size: 12pt; line-height: 1.42; color: #000; }
body { margin: 0; }
p { text-align: justify; hyphens: auto; margin: 0 0 8pt; }
h1 { font-size: 17pt; color: #106802; margin: 0 0 12pt; padding-bottom: 4pt; border-bottom: 1.2pt solid #106802; break-before: page; break-after: avoid; }
h2 { font-size: 13.5pt; color: #106802; margin: 14pt 0 6pt; break-after: avoid; }
h3 { font-size: 12pt; color: #2f7d1f; font-style: italic; margin: 10pt 0 4pt; break-after: avoid; }
ul, ol { margin: 0 0 8pt; padding-left: 22pt; } li { margin-bottom: 2pt; text-align: justify; }
code { font-family: 'Liberation Mono', monospace; font-size: 9.5pt; }
pre.code { font-family: 'Liberation Mono', monospace; font-size: 8.6pt; line-height: 1.3; background: #f6f6f6;
  border: 0.6pt solid #bbb; padding: 6pt 8pt; white-space: pre-wrap; margin: 4pt 0 10pt; }
figure { margin: 10pt 0 12pt; break-inside: avoid; text-align: center; }
.fig { margin: 0 auto; } .fig svg { width: 100%; height: auto; display: block; }
figcaption, .tcap { font-size: 10.5pt; font-style: italic; text-align: center; margin-top: 5pt; }
.tcap { margin: 10pt 0 4pt; break-after: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 10.5pt; margin: 0 0 10pt; break-inside: auto; }
th, td { border: 0.6pt solid #000; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #e8e8e8; } tr { break-inside: avoid; }
table.small { font-size: 9.5pt; } table.small code { font-size: 8pt; word-break: break-all; }
.refs li { font-size: 11pt; }
a { color: #1f4e79; }
.toc a { color: inherit; }
/* cover */
.cover { text-align: center; height: 245mm; display: flex; flex-direction: column; align-items: center; }
.cover .univ { font-size: 14pt; font-weight: bold; line-height: 1.35; }
.cover .filiere { font-size: 12pt; margin-top: 6pt; }
.cover .rule { width: 70%; border-top: 1pt solid #106802; margin: 14pt 0; }
.cover .kind { font-size: 15pt; text-transform: uppercase; letter-spacing: .5pt; }
.cover .logo { width: 28mm; margin: 10pt 0 4pt; }
.cover .title { font-size: 30pt; font-weight: bold; color: #106802; }
.cover .fssm { width: 38mm; margin-bottom: 10pt; }
.concl { margin-top: 12pt; padding: 4pt 10pt 2pt; border-left: 3pt solid #106802; background: #f3f8f1; break-inside: avoid; }
.concl h3 { margin-top: 2pt; font-style: normal; font-weight: bold; color: #106802; }
.cover .subtitle { font-size: 15pt; margin-top: 6pt; line-height: 1.35; }
.cover .who { width: 88%; border: none; font-size: 12pt; margin-top: 4pt; }
.cover .who td { border: none; width: 50%; padding: 0 8pt; line-height: 1.45; }
.cover .who td:last-child { text-align: right; }
.cover .year { margin-top: auto; font-size: 12.5pt; font-weight: bold; }
/* toc */
.toc h1 { border-bottom: 1.2pt solid #106802; }
.toc .l1, .toc .l2 { display: flex; align-items: baseline; color: inherit; text-decoration: none; }
.toc .l1 { font-weight: bold; margin-top: 7pt; } .toc .l2 { padding-left: 16pt; font-size: 11.5pt; }
.toc .dots { flex: 1; border-bottom: 1pt dotted #555; margin: 0 4pt; transform: translateY(-3pt); }
"""


def build(pages=None):
    toc_html = []
    for lvl, hid, title in toc:
        p = (pages or {}).get(hid, "")
        toc_html.append(f'<a class="l{lvl}" href="#{hid}"><span>{title}</span><span class="dots"></span><span>{p}</span></a>')
    doc = (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>PFM_IoT_Groupe5</title>'
           f'<style>{CSS}</style></head><body>' + "".join(body).replace("@@TOC@@", "".join(toc_html)) + "</body></html>")
    TMP_HTML.write_text(doc, encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT}", str(TMP_HTML)], check=True, capture_output=True)


def find_pages():
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(OUT)], capture_output=True, text=True).stdout).group(1))
    texts = [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", str(OUT), "-"],
                            capture_output=True, text=True).stdout for i in range(1, n + 1)]
    pages, start = {}, 3                     # skip cover + table of contents
    for lvl, hid, title in toc:
        key = re.sub(r"\s+", " ", title)[:38]
        for i in range(start, n + 1):
            if key in re.sub(r"\s+", " ", texts[i - 1]):
                pages[hid] = i
                start = i
                break
    return pages, n


build({hid: "00" for _, hid, _ in toc})
pages, n = find_pages()
build(pages)
pages2, n = find_pages()
missing = [t for _, h, t in toc if h not in pages2]
print(f"{OUT}  –  {n} pages ; figures {fig_n}, tableaux {tab_n}" + (f" ; non trouvés: {missing}" if missing else ""))
