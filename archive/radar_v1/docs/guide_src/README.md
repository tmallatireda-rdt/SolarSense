# SolarSense – Architecture Guide (PDF) and the Python files that build it

`SolarSense_Architecture_Guide.pdf` is **generated** – nobody wrote it by hand in Word.
The three Python files in this folder produce it. They are **not part of the IoT system**
(the turret, MQTT, Node-RED, the AI do not use them); they only make the documentation.

| File | What it has to do with the PDF |
|------|--------------------------------|
| `draw.py` | Small SVG drawing library: the Wokwi-style parts (ESP32 DevKit-C with its real pin order, HC-SR04, servo, LED, resistor, buzzer, LDR module, push button, touch pad, power rails, coloured wires) and the Node-RED-style nodes and wires. |
| `figures.py` | Uses `draw.py` to make the 11 figures of the PDF: the 4 layers, both wiring diagrams, the MQTT topic map, the detection sequence, the Node-RED flow, the two state machines, the vision threads, the dashboard data paths, TLS. |
| `build.py` | Writes all the text of the guide (Parts 0–8, the 32 questions) into one HTML page, inserts the figures, and **copies the real code into it**: it reads `nodered/flows.json`, the two `.ino` firmwares, `mosquitto.conf`, `acl`, `docker-compose.yml`, `vision_service.py`, `wokwi_bridge.py`, `dashboard/app.js` and extracts the functions shown. So if the code changes, rebuilding the PDF updates the code listings automatically. |
| `SolarSense_Architecture_Guide.html` | The output of `build.py` (open it in a browser). |
| `SolarSense_Architecture_Guide.pdf` | The HTML printed to A4 PDF with Chrome. |

## Rebuild the PDF

These steps assume the three .py files are in `SolarSense/docs/guide_src/` of the project. They already are in the full project zip, and `build.py` needs the project files around it to copy the code from.

From the project root (`SolarSense/`), with the project's virtual environment:

```bash
cd docs/guide_src
python build.py ../.. ../SolarSense_Architecture_Guide.html      # args: <project root> <output html>
google-chrome --headless=new --no-pdf-header-footer \
  --print-to-pdf=../SolarSense_Architecture_Guide.pdf \
  "file://$(realpath ../SolarSense_Architecture_Guide.html)"
```

Only the Python standard library is needed (no extra package). Any Chromium-based browser can
print it (or open the HTML and use *Print → Save as PDF*, A4, no headers).

## Change something

* Text of a chapter → edit `build.py` (each `A("""…""")` block is a piece of the page).
* A drawing → edit the matching `fig_…` function in `figures.py`.
* A pin / part shape → `draw.py` (`esp32()`, `servo()`, `led()`, …).
