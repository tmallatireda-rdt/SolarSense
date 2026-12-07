#!/usr/bin/env python3
"""SolarSense – virtual radar turret.

A Python twin of firmware/solarsense_turret/solarsense_turret.ino. It runs the
same state machine (calibrate -> patrol -> detect/lock -> track -> lost) in a
virtual room where intruders appear, move and leave, and talks MQTT exactly
like the ESP32 (same topics, same JSON). Use it to develop/test Node-RED, the
vision service and the dashboard without Wokwi or hardware.

    python sim/turret_sim.py                  # public broker (same as Wokwi)
    python sim/turret_sim.py --profile local  # Mosquitto on this PC
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vision"))
from common import load_settings, make_client, publish_json  # noqa: E402

# --- same constants as the firmware ----------------------------------------
ANGLE_MIN, ANGLE_MAX, ANGLE_STEP = 15, 165, 3
DETECT_DELTA_CM, MAX_RANGE_CM, NO_ECHO_CM = 20.0, 250.0, 400.0
TRACK_HALF_SPAN, LOST_HALF_SPAN, TRACK_STEP = 10, 25, 5
LOST_TIMEOUT, STEP_PERIOD, ALARM_TIMEOUT, DX_VALID = 1.5, 0.035, 30.0, 0.6
CAM_FOV_DEG, NIGHT_LIGHT_PCT, REF_SWEEPS = 60.0, 30, 2
N_ANGLES = (ANGLE_MAX - ANGLE_MIN) // ANGLE_STEP + 1


# --- virtual world -----------------------------------------------------------
def background_cm(theta: float) -> float:
    """Static scene: a wall on the left, a box in the middle, open space right."""
    if theta < 50:
        return 210 + 30 * math.cos(math.radians(theta * 3))
    if 80 <= theta <= 100:
        return 160.0            # a box / bench that must NOT trigger detections
    if theta > 140:
        return 230.0
    return NO_ECHO_CM           # nothing within 4 m


@dataclass
class Intruder:
    label: str
    angle: float
    dist: float
    v_angle: float      # °/s
    v_dist: float       # cm/s
    born: float
    life: float
    size_deg: float = 6.0


class World:
    LABELS = ["cat", "dog", "bird", "person", "drone", "cell phone"]

    def __init__(self, rng: random.Random, period: float):
        self.rng, self.period = rng, period
        self.intruders: list[Intruder] = []
        self.next_spawn = time.time() + 8      # leave time for calibration
        self.light = 70.0

    def update(self, now: float, dt: float) -> None:
        if now >= self.next_spawn and not self.intruders:
            r = self.rng
            self.intruders.append(Intruder(
                label=r.choice(self.LABELS), angle=r.uniform(35, 145), dist=r.uniform(70, 190),
                v_angle=r.choice([-1, 1]) * r.uniform(3, 9), v_dist=r.uniform(-4, 4),
                born=now, life=r.uniform(9, 15)))
            self.next_spawn = now + self.period
            print(f"[world] intruder '{self.intruders[-1].label}' enters at "
                  f"{self.intruders[-1].angle:.0f}° / {self.intruders[-1].dist:.0f} cm")
        for it in list(self.intruders):
            it.angle = min(160, max(20, it.angle + it.v_angle * dt))
            if it.angle in (20, 160):
                it.v_angle = -it.v_angle
            it.dist = min(230, max(50, it.dist + it.v_dist * dt))
            if now - it.born > it.life:
                self.intruders.remove(it)
                print(f"[world] intruder '{it.label}' leaves")
        # slow day/night drift so the LDR value moves
        self.light = 55 + 40 * math.sin(now / 90)

    def ping(self, theta: float) -> float:
        """Simulated HC-SR04: closest echo inside a ~15° beam, with noise."""
        if self.rng.random() < 0.02:
            return NO_ECHO_CM                  # missed echo
        d = background_cm(theta)
        for it in self.intruders:
            if abs(theta - it.angle) <= 7.5 + it.size_deg / 2:
                d = min(d, it.dist)
        if d >= NO_ECHO_CM:
            return NO_ECHO_CM
        return max(2.0, d + self.rng.gauss(0, 1.5))


# --- turret: same logic as the firmware --------------------------------------
class Turret:
    def __init__(self, world: World, client, s):
        self.w, self.c, self.s = world, client, s
        self.ref = [0.0] * N_ANGLES
        self.mode, self.armed = "calib", True
        self.angle, self.dir, self.calib_sweeps = ANGLE_MIN, 1, 0
        self.target_angle, self.target_dist, self.last_seen = 90.0, 0.0, 0.0
        self.scan_offset, self.scan_span = 0, TRACK_HALF_SPAN
        self.best_dist, self.best_angle = NO_ECHO_CM, -1
        self.cam_dx, self.cam_dx_t = 0.0, 0.0
        self.alarm, self.alarm_since = False, 0.0
        self.light = 100
        self._leds = None

    # helpers
    @staticmethod
    def idx(a: int) -> int:
        a = min(ANGLE_MAX, max(ANGLE_MIN, a))
        return min(N_ANGLES - 1, max(0, (a - ANGLE_MIN + ANGLE_STEP // 2) // ANGLE_STEP))

    def deviates(self, a: int, d: float) -> bool:
        return d < MAX_RANGE_CM and abs(d - self.ref[self.idx(a)]) > DETECT_DELTA_CM

    def move(self, a: int) -> None:
        self.angle = min(ANGLE_MAX, max(ANGLE_MIN, int(a)))

    def radar(self, d: float, obj: bool) -> None:
        publish_json(self.c, self.s.topic("radar"), dict(
            angle=self.angle, dist=round(d), mode=self.mode, obj=obj,
            armed=self.armed, light=self.light, alarm=self.alarm))

    def event(self, typ: str, a: float, d: float) -> None:
        p = dict(type=typ, angle=round(a), dist=round(d), armed=self.armed,
                 night=self.light < NIGHT_LIGHT_PCT)
        if typ in ("detect", "lock") and self.w.intruders:
            # simulation only: tell the simulated AI what is really there
            p["sim_truth"] = min(self.w.intruders, key=lambda it: abs(it.angle - a)).label
        publish_json(self.c, self.s.topic("event"), p, qos=1)
        print(f"[event] {json.dumps(p)}")

    # transitions
    def start_patrol(self):
        self.mode, self.dir = "patrol", (-1 if self.angle >= 90 else 1)

    def start_track(self, a: int, d: float):
        self.mode, self.target_angle, self.target_dist = "track", float(a), d
        self.last_seen, self.scan_span = time.time(), TRACK_HALF_SPAN
        self.scan_offset, self.best_dist, self.best_angle = -self.scan_span, NO_ECHO_CM, -1
        self.cam_dx_t = 0
        self.move(a - self.scan_span)
        self.event("lock", a, d)

    def lose(self):
        self.event("lost", self.target_angle, self.target_dist)
        self.start_patrol()

    def stop_alarm(self, why: str):
        if self.alarm:
            self.alarm = False
            print(f"[alarm] off ({why})")

    # MQTT input
    def on_message(self, topic: str, doc: dict) -> None:
        if topic == self.s.topic("cmd"):
            if isinstance(doc.get("armed"), bool):
                self.armed = doc["armed"]
                self.event("armed" if self.armed else "disarmed", self.angle, 0)
                if not self.armed:
                    self.stop_alarm("disarmed")
                    if self.mode == "track":
                        self.lose()
            if doc.get("alarm") == "off":
                self.stop_alarm("remote command")
            if doc.get("recalibrate") is True:
                self.mode, self.calib_sweeps = "calib", 0
        elif topic == self.s.topic("alert"):
            if doc.get("level") == "alarm" and self.armed:
                self.alarm, self.alarm_since = True, time.time()
                print(f"[alarm] ON – {doc.get('label', '?')}  (buzzer + red LED blinking)")
        elif topic == self.s.topic("vision"):
            if doc.get("dx") is not None:
                self.cam_dx, self.cam_dx_t = float(doc["dx"]), time.time()

    # one step per mode
    def step(self) -> None:
        self.light = int(self.w.light)
        getattr(self, f"step_{self.mode}")()
        self.outputs()

    def step_calib(self):
        d = self.w.ping(self.angle)
        i = self.idx(self.angle)
        self.ref[i] = d if self.calib_sweeps == 0 else min(self.ref[i], d)
        self.radar(d, False)
        nxt = self.angle + self.dir * ANGLE_STEP
        if nxt > ANGLE_MAX or nxt < ANGLE_MIN:
            self.dir = -self.dir
            self.calib_sweeps += 1
            if self.calib_sweeps >= REF_SWEEPS:
                print("Reference map ready – patrolling")
                self.event("ready", self.angle, 0)
                self.start_patrol()
                return
            nxt = self.angle + self.dir * ANGLE_STEP
        self.move(nxt)

    def step_patrol(self):
        d = self.w.ping(self.angle)
        obj = False
        if self.deviates(self.angle, d):
            d2 = self.w.ping(self.angle)        # rule 1: confirmation
            if self.deviates(self.angle, d2):
                obj, d = True, (d + d2) / 2
        self.radar(d, obj)
        if obj and self.armed:                  # rule 2
            self.event("detect", self.angle, d)
            self.start_track(self.angle, d)
            return
        nxt = self.angle + self.dir * ANGLE_STEP
        if nxt > ANGLE_MAX or nxt < ANGLE_MIN:
            self.dir = -self.dir
            nxt = self.angle + self.dir * ANGLE_STEP
        self.move(nxt)

    def step_track(self):
        d = self.w.ping(self.angle)
        hit = self.deviates(self.angle, d)
        if hit and d < self.best_dist:
            self.best_dist, self.best_angle = d, self.angle
        self.radar(d, hit)
        self.scan_offset += TRACK_STEP
        if self.scan_offset > self.scan_span:
            now = time.time()
            if self.best_angle >= 0:            # rule 3: re-centre
                self.target_angle = 0.6 * self.best_angle + 0.4 * self.target_angle
                self.target_dist, self.last_seen = self.best_dist, now
                self.scan_span = TRACK_HALF_SPAN
            else:
                self.scan_span = LOST_HALF_SPAN
            if self.cam_dx_t and now - self.cam_dx_t < DX_VALID:
                self.target_angle -= self.cam_dx * CAM_FOV_DEG * 0.8
                self.cam_dx_t = 0
            self.target_angle = min(ANGLE_MAX, max(ANGLE_MIN, self.target_angle))
            if now - self.last_seen > LOST_TIMEOUT or self.target_dist > MAX_RANGE_CM:
                self.lose()                     # rule 4
                return
            self.scan_offset, self.best_dist, self.best_angle = -self.scan_span, NO_ECHO_CM, -1
        self.move(round(self.target_angle) + self.scan_offset)

    def outputs(self):
        now = time.time()
        if self.alarm and now - self.alarm_since > ALARM_TIMEOUT:
            self.stop_alarm("timeout")
        if self.alarm:
            leds = "RED blinking + BUZZER"
        elif self.mode == "track":
            leds = "RED solid (locked)"
        elif self.armed:
            leds = "GREEN (armed)"
        else:
            leds = "off (disarmed)"
        if leds != self._leds:
            self._leds = leds
            print(f"[leds] {leds}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", choices=["public", "local"], default=None)
    ap.add_argument("--period", type=float, default=25.0, help="seconds between intruders")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--duration", type=float, default=0, help="stop after N seconds (0 = forever)")
    args = ap.parse_args()

    s = load_settings(args.profile, role="esp32")
    client = make_client(s, "turret-sim")
    world = World(random.Random(args.seed), args.period)
    turret = Turret(world, client, s)

    def on_connect(c, _u, _f, rc, _p):
        print(f"MQTT connected to {s.host}:{s.port} (root '{s.root}') rc={rc}")
        for t in ("cmd", "alert", "vision"):
            c.subscribe(s.topic(t))
        turret.event("online", turret.angle, 0)

    def on_message(_c, _u, msg):
        try:
            turret.on_message(msg.topic, json.loads(msg.payload))
        except (ValueError, TypeError):
            pass

    client.on_connect, client.on_message = on_connect, on_message
    client.connect(s.host, s.port, keepalive=15)
    client.loop_start()
    print("SolarSense virtual turret – building reference map (2 sweeps)")

    start = last = time.time()
    try:
        while not args.duration or time.time() - start < args.duration:
            now = time.time()
            world.update(now, now - last)
            last = now
            turret.step()
            time.sleep(max(0.0, STEP_PERIOD - (time.time() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
