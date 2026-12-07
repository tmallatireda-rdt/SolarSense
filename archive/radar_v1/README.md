# Archive – radar turret version (v1)

The first version of SolarSense was a **radar turret**: an HC-SR04 ultrasonic sensor on a
servo that swept 15°–165°, locked onto a target and followed it. The motor/arm was lost,
so the project became a **fixed detection station** (see the project README).

Kept here for reference only (not used by the current system):

- `solarsense_turret/` – turret firmware (ESP32 + HC-SR04 + servo + LDR + buzzer), Wokwi circuit
- `turret_sim.py` – Python twin of the turret
- `radar/` – early Arduino Uno Wokwi sketch
- `docs/` – guides written for the radar version (topics `radar`, events `lock`/`lost`, angles)
