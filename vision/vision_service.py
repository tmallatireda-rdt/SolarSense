#!/usr/bin/env python3
"""SolarSense – vision / AI service + dashboard web server (runs on the PC).

  camera (phone with IP Webcam, laptop webcam, or simulated)
      -> YOLOv8n on every frame: box, class, confidence, dx (horizontal offset)
      -> publishes every person/animal it sees: <root>/vision {"yolo","conf","dx","zone","h"} (5/s)
         (the ESP32 station confirms them and decides "detect" / "clear")
      -> on a "detect" event: snapshot -> identification (faces / EfficientNet, or a vision LLM)
         -> publishes <root>/vision {"yolo","conf","desc","known","latency_ms","snapshot"}
      -> on an "alarm" alert from Node-RED: Telegram photo to the group
  Flask (port 5000): dashboard, annotated live video (/video), snapshots,
  history API, MQTT settings for the browser. Protected by a password.

Examples
  python vision/vision_service.py --source sim                 # no camera, no AI (simulation)
  python vision/vision_service.py --source 0                   # laptop webcam + YOLO + Ollama
  python vision/vision_service.py --source http://192.168.1.50:81/stream --profile local
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import math
import os
import random
import re
import socket
import threading
import time
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import requests

try:
    import cv2                      # needed for the camera, YOLO and the video panel
except ImportError:                 # simulation still works without it (no video)
    cv2 = None
from flask import Flask, Response, abort, jsonify, request, send_from_directory

from common import PROJECT_ROOT, load_settings, make_client, publish_json

DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
SNAP_DIR = PROJECT_ROOT / "vision" / "snapshots"
SNAP_DIR.mkdir(parents=True, exist_ok=True)

PROMPT = ("Look at the centre of this picture. What is the main animal, person or object? "
          "If it is a picture shown on a phone screen, say so and say what the picture shows. "
          "Answer with one short sentence.")
# Small models only answer simple prompts (moondream returns "" for the long one).
MODEL_PROMPTS = {"moondream": "Describe this image."}


def prompt_for(model: str) -> str:
    return MODEL_PROMPTS.get(model.split(":")[0], PROMPT)


def first_sentence(text: str) -> str:
    text = " ".join(text.split())
    for end in (". ", "! ", "? "):
        if end in text:
            return text.split(end, 1)[0] + end.strip()
    return text

SIM_SUBJECTS = [
    ("cat", "a phone screen showing a photo of a ginger cat"),
    ("dog", "a phone screen showing a photo of a dog"),
    ("bird", "a phone screen showing a photo of a small bird"),
    ("person", "a person standing in front of the camera"),
    ("drone", "a small quadcopter drone"),
    ("cell phone", "a phone showing a landscape picture"),
    ("cup", "a coffee mug on a table"),
]


class Camera:
    """One video source (phone, webcam, simulation). Each one has its own capture thread."""

    def __init__(self, cam_id: str, name: str, source: str):
        self.id, self.name, self.source = cam_id, name, source
        self.frame = None            # last raw frame (BGR)
        self.frame_t = 0.0           # time of that frame ("live" on the dashboard)
        self.best = None             # (label, conf, (x1,y1,x2,y2), dx) of the last YOLO pass
        self.boxes = []              # all YOLO boxes of the last analysed frame
        self.stop = threading.Event()

    @property
    def phone(self) -> str:
        """Base URL of the Android "IP Webcam" app if this camera is one (torch + sensors), else ''."""
        src = self.source
        if src.startswith("http") and ":8080/" in src:
            return src.split(":8080/")[0] + ":8080"
        return ""

    def info(self) -> dict:
        age = time.time() - self.frame_t if self.frame is not None else None
        return dict(id=self.id, name=self.name, source=self.source, phone=self.phone,
                    live=age is not None and age < 3)


class State:
    """Everything shared between the threads."""

    def __init__(self):
        self.lock = threading.Lock()
        self.cams: dict[str, Camera] = {}   # camera id -> Camera, in the order they were added
        self.next_id = 1
        self.best_cam = None         # id of the camera with the strongest current detection
        self.status = ""             # extra text drawn on the video ("AI identifying...")
        self.state = "?"             # station state: watch / detected
        self.station = {}            # last <root>/status message of the ESP32 station
        self.last_detect = None      # last detect event
        self.sim_visitor = None      # simulation only: (label, dx) of the simulated intruder
        self.last_vision = None
        self.latest_snapshot = None  # Path
        self.history = collections.deque(maxlen=300)
        self.fps = 0.0               # YOLO passes per second (all cameras together)
        self.ai_busy = 0             # >0 while the LLM is identifying (YOLO slows down)
        self.phone = ""              # explicit IP Webcam base URL (--phone)

    def cam_list(self) -> list:
        with self.lock:
            return list(self.cams.values())

    def focus_cam(self) -> "Camera | None":
        """Camera that sees the intruder (else the first one): used for snapshot, torch, AI."""
        with self.lock:
            return self.cams.get(self.best_cam) or next(iter(self.cams.values()), None)


ST = State()
STOP = threading.Event()         # set when the service exits
START_SOURCE = ""                # the --source camera (not saved in cameras.json)
CAMERAS_FILE = PROJECT_ROOT / "vision" / "cameras.json"   # cameras added from the dashboard


# ---------------------------------------------------------------------------
# Frame sources
# ---------------------------------------------------------------------------
def capture_loop(cam: Camera, stop: threading.Event) -> None:
    """Read frames from a webcam index or an MJPEG/RTSP URL, reconnecting if needed.
    Ends when the camera is removed from the dashboard."""
    source = cam.source
    src = int(source) if source.isdigit() else source
    active = lambda: not stop.is_set() and not cam.stop.is_set()
    while active():
        cap = cv2.VideoCapture(src)
        if not cap.isOpened():
            print(f"[camera {cam.name}] cannot open {source}, retrying in 3 s")
            cam.stop.wait(3)
            continue
        print(f"[camera {cam.name}] streaming from {source}")
        # a video file (tests) is played at its own frame rate and loops; streams are read live
        is_file = isinstance(src, str) and Path(src).is_file()
        delay = 1 / (cap.get(cv2.CAP_PROP_FPS) or 10) if is_file else 0
        while active():
            if delay:
                time.sleep(delay)
            ok, frame = cap.read()
            if not ok:
                print(f"[camera {cam.name}] stream lost")
                break
            with ST.lock:
                cam.frame, cam.frame_t = frame, time.time()
        cap.release()
        cam.stop.wait(1)
    print(f"[camera {cam.name}] stopped")


def add_camera(args, source: str, name: str = "", save: bool = True) -> Camera:
    """Start a capture thread for a new camera (simulation, webcam index or stream URL)."""
    with ST.lock:
        for c in ST.cams.values():
            if c.source == source:
                raise ValueError(f"this camera is already connected ({c.name})")
        cam_id = f"cam{ST.next_id}"
        ST.next_id += 1
        default = ("Simulation" if source == "sim" else f"Webcam {source}" if source.isdigit()
                   else urlparse(source).hostname or source)
        cam = Camera(cam_id, (name or default).strip()[:40], source)
        ST.cams[cam_id] = cam
    if source == "sim":
        target, targs = sim_frame_loop, (cam, STOP, args.sim_period)
    else:
        target, targs = capture_loop, (cam, STOP)
    threading.Thread(target=target, args=targs, daemon=True).start()
    if source != "sim":
        threading.Thread(target=warm_up_llm, args=(args,), daemon=True).start()
    if save:
        save_cameras()
    return cam


def remove_camera(cam_id: str) -> bool:
    with ST.lock:
        cam = ST.cams.pop(cam_id, None)
        if cam and ST.best_cam == cam_id:
            ST.best_cam = None
    if not cam:
        return False
    cam.stop.set()
    save_cameras()
    return True


def save_cameras() -> None:
    """Remembers the cameras added from the dashboard so they come back after a restart."""
    cams = [dict(name=c.name, source=c.source) for c in ST.cam_list() if c.source != START_SOURCE]
    try:
        CAMERAS_FILE.write_text(json.dumps(cams, indent=2))
    except OSError as e:
        print(f"[camera] could not save {CAMERAS_FILE.name}: {e}")


def load_cameras(args) -> None:
    try:
        saved = json.loads(CAMERAS_FILE.read_text())
    except (OSError, ValueError):
        return
    for c in saved:
        try:
            add_camera(args, normalize_source(c.get("source", "")), c.get("name", ""), save=False)
            print(f"[camera] restored {c.get('name')} ({c.get('source')}) from {CAMERAS_FILE.name}")
        except ValueError as e:
            print(f"[camera] skipped saved camera {c}: {e}")


def normalize_source(text: str) -> str:
    """What the dashboard sends -> a source for capture_loop.
    '192.168.1.23' or '192.168.1.23:8080' -> IP Webcam stream http://.../video ;
    a full http(s)/rtsp URL is kept ; '0', '1'… = laptop webcam ; 'sim' = simulation."""
    text = (text or "").strip()
    if text == "sim" or re.fullmatch(r"\d", text):
        return text
    if not re.match(r"^(https?|rtsp)://", text):
        if not re.fullmatch(r"[A-Za-z0-9.\-]+(:\d{1,5})?", text):
            raise ValueError("enter an IP address like 192.168.1.23 or 192.168.1.23:8080")
        host, _, port = text.partition(":")
        return f"http://{host}:{port or 8080}/video"
    u = urlparse(text)
    if not u.hostname or not re.fullmatch(r"[A-Za-z0-9.\-]+", u.hostname):
        raise ValueError("invalid camera URL")
    return text


def probe_source(source: str) -> str | None:
    """Quick reachability check of an http camera before adding it (None = OK)."""
    u = urlparse(source)
    if u.scheme not in ("http", "https"):
        return None
    try:
        requests.get(f"{u.scheme}://{u.netloc}/", timeout=3)
        return None
    except requests.RequestException as e:
        return f"camera not reachable at {u.netloc} ({e.__class__.__name__}) – same Wi-Fi? camera app started?"


def zone_of(dx: float) -> str:
    """Position of the object in the image: left / center / right third."""
    return "left" if dx < -0.17 else ("right" if dx > 0.17 else "center")


def sim_frame_loop(cam: Camera, stop: threading.Event, period: float = 20.0) -> None:
    """Synthetic camera for the simulation: every `period` seconds an intruder (random
    subject) walks through the image for 7 s. The detection stream it produces goes to the
    ESP32 station (real, Wokwi or sim/node_sim.py), which confirms it exactly as for a real camera."""
    t0 = time.time()
    visitor, v_start, v_dir = None, 0.0, 1
    next_visit = t0 + 6
    while not stop.is_set() and not cam.stop.is_set():
        now = time.time()
        if visitor is None and now >= next_visit:
            visitor, v_start, v_dir = random.choice(SIM_SUBJECTS), now, random.choice([-1, 1])
            print(f"[sim] intruder enters the camera view: {visitor[0]}")
        if visitor and now - v_start > 7:
            print(f"[sim] {visitor[0]} left the camera view")
            visitor, next_visit = None, now + period
        img = np.zeros((480, 640, 3), np.uint8)
        img[:] = (40, 32, 24)
        for x in range(0, 640, 40):
            cv2.line(img, (x, 0), (x, 480), (55, 48, 40), 1)
        for y in range(0, 480, 40):
            cv2.line(img, (0, y), (640, y), (55, 48, 40), 1)
        cv2.putText(img, "SIMULATED CAMERA", (12, 470),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)
        if visitor:
            dx = v_dir * (-0.38 + 0.76 * (now - v_start) / 7)      # walks across the image
            cx, cy = int(320 + dx * 640), 250
            cv2.ellipse(img, (cx, cy), (70, 55), 0, 0, 360, (90, 140, 200), -1)
            cv2.circle(img, (cx - 25, cy - 15), 8, (20, 20, 20), -1)
            cv2.circle(img, (cx + 25, cy - 15), 8, (20, 20, 20), -1)
            cv2.putText(img, visitor[0], (cx - 40, cy + 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        with ST.lock:
            cam.frame, cam.frame_t = img, time.time()
            ST.sim_visitor = (visitor[0], round(dx, 3)) if visitor else None
        time.sleep(0.08)
    with ST.lock:
        ST.sim_visitor = None


# ---------------------------------------------------------------------------
# Detection (YOLO) + overlay
# ---------------------------------------------------------------------------
def render_jpeg(cam: Camera) -> bytes | None:
    """Newest frame of one camera + its latest YOLO boxes, crosshair and status line, as JPEG."""
    with ST.lock:
        if cam.frame is None:
            return None
        frame = cam.frame.copy()
        best, boxes, mode, fps = cam.best, list(cam.boxes), ST.state, ST.fps
        status = ST.status if ST.best_cam == cam.id else ""
    h, w = frame.shape[:2]
    for (x1, y1, x2, y2) in boxes:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (80, 200, 255), 1)
    if status:
        cv2.putText(frame, status, (10, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
    if best:
        label, conf, (x1, y1, x2, y2), dx = best
        cv2.rectangle(frame, (x1, y1), (x2, y2), (60, 60, 255), 2)
        ty = y1 - 6 if y1 > 50 else y1 + 22          # keep clear of the status line
        cv2.putText(frame, f"{label} {conf:.2f}", (x1 + 4, ty),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (60, 60, 255), 2)
    for x in (int(w * 0.33), int(w * 0.67)):                 # left / center / right zones
        cv2.line(frame, (x, 0), (x, h), (0, 160, 120), 1)
    stamp = datetime.now().strftime("%H:%M:%S")
    cv2.putText(frame, f"{stamp}  {cam.name}  state={mode}  AI {fps:.0f} fps", (10, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 1)
    ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
    return jpg.tobytes() if ok else None


# classes that can start a detection: only people and pets (fewer false alarms than the old
# list with "cell phone", "teddy bear", "bird", farm animals …)
TARGETS = {"person", "cat", "dog", "cell phone"}   # cell phone: a picture of a pet/person on a phone
# (a phone alone never alarms: Node-RED's watch list needs "a phone showing a dog/cat/person")
MIN_CONF = {"person": 0.55, "cat": 0.40, "dog": 0.40, "cell phone": 0.45}   # how sure YOLO must be
YOLO_CONF = min(MIN_CONF.values())


def detect_loop(args, client, s, stop: threading.Event) -> None:
    """YOLO on every camera in turn. The strongest detection of the round goes to the ESP32
    station (with the camera id), so an intruder seen by ANY camera is confirmed and identified."""
    model = None
    last_pub, passes, t_fps = 0.0, 0, time.time()
    while not stop.is_set():
        t_round = time.time()
        round_best = None                                   # (conf, cam, best, frame height)
        for cam in ST.cam_list():
            with ST.lock:
                frame = None if cam.frame is None else cam.frame.copy()
            if frame is None:
                continue
            h, w = frame.shape[:2]
            best, boxes = None, []
            if cam.source == "sim":
                with ST.lock:
                    v = ST.sim_visitor
                if v:
                    cx = int(320 + v[1] * 640)
                    best = (v[0], 0.88, (cx - 70, 195, cx + 70, 305), v[1])
            else:
                if model is None:    # loaded on the first real camera (heavy, not needed for sim)
                    import torch
                    from ultralytics import YOLO
                    # leave most CPU cores to the vision LLM (both run on the CPU of the laptop)
                    torch.set_num_threads(max(1, (os.cpu_count() or 4) // 4))
                    model = YOLO(args.yolo)
                    print(f"[yolo] model {args.yolo} loaded")
                res = model.predict(frame, imgsz=args.imgsz, conf=YOLO_CONF, verbose=False)[0]
                for b in res.boxes:
                    conf = float(b.conf[0])
                    label = res.names[int(b.cls[0])]
                    if label not in TARGETS or conf < MIN_CONF[label]:   # people, pets, a phone showing one
                        continue
                    if best is None or conf > best[1]:
                        x1, y1, x2, y2 = (int(v) for v in b.xyxy[0])
                        dx = ((x1 + x2) / 2 - w / 2) / w       # -0.5 (left) .. +0.5 (right)
                        best = (label, conf, (x1, y1, x2, y2), round(dx, 3))
                boxes = [tuple(int(v) for v in b.xyxy[0]) for b in res.boxes]
                passes += 1
            # the video itself is drawn by render_jpeg() on the newest camera frame, so it
            # stays fluid even when YOLO runs slowly (the boxes just update less often)
            with ST.lock:
                cam.best, cam.boxes = best, boxes
            if best and (round_best is None or best[1] > round_best[0]):
                round_best = (best[1], cam, best, h)

        real = any(c.source != "sim" for c in ST.cam_list())
        with ST.lock:
            ST.status = "AI identifying..." if (real and ST.ai_busy) else ""
            if round_best:
                ST.best_cam = round_best[1].id

        # every detection goes to the ESP32 station, which confirms it (rule 1) and decides
        now = time.time()
        if round_best and now - last_pub > 0.2:
            _, cam, best, h = round_best
            bh = round((best[2][3] - best[2][1]) / h, 2)      # box height / frame height
            publish_json(client, s.topic("vision"),
                         dict(yolo=best[0], conf=round(best[1], 2), dx=best[3], zone=zone_of(best[3]),
                              h=bh, cam=cam.id, cam_name=cam.name))
            last_pub = now

        if now - t_fps >= 1:
            ST.fps, passes, t_fps = passes / (now - t_fps), 0, now
        if not real:
            time.sleep(0.07)
        else:
            # 10 rounds/s (cahier §3); ~3/s while the LLM is thinking, to leave it the CPU.
            # With several cameras each round takes longer; the video stays at camera speed.
            period = 0.33 if ST.ai_busy else 0.1
            time.sleep(max(0.0, period - (time.time() - t_round)))


# ---------------------------------------------------------------------------
# Identification on "detect" (faces / EfficientNet, or a local vision LLM through Ollama)
# ---------------------------------------------------------------------------
def phone_base(cam: "Camera | None" = None) -> str:
    """IP Webcam base URL for the torch/sensors: --phone, else the given camera if it is
    an IP Webcam phone, else the first IP Webcam phone connected (else '')."""
    if ST.phone:
        return ST.phone.rstrip("/")
    if cam is not None and cam.phone:
        return cam.phone
    return next((c.phone for c in ST.cam_list() if c.phone), "")


def set_flash(args, cam: "Camera | None", on: bool) -> None:
    """Night mode (rule 6): ESP32-CAM LED (/control?var=led_intensity) or the phone torch."""
    try:
        if args.cam_control:
            requests.get(f"{args.cam_control}/control",
                         params={"var": "led_intensity", "val": 255 if on else 0}, timeout=1)
        elif phone_base(cam):
            requests.get(f"{phone_base(cam)}/{'enabletorch' if on else 'disabletorch'}", timeout=1)
    except requests.RequestException:
        pass


def phone_sensors_loop(args, client, s, stop: threading.Event) -> None:
    """Reads the phone's light and sound sensors (IP Webcam /sensors.json) once per second
    and publishes them on <root>/vision as {"phone": {...}} for the ESP32 node."""
    warned, last_base = False, None
    while not stop.is_set():
        base = phone_base()
        if base != last_base:              # cameras changed from the dashboard
            warned, last_base, phone_sensors_loop.ok = False, base, False
        if not base:
            stop.wait(2.0)
            continue
        out = {}
        try:
            data = requests.get(f"{base}/sensors.json", params={"sense": "light,sound"}, timeout=2).json()
            def last(name):
                d = (data.get(name) or {}).get("data") or []
                return float(d[-1][1][0]) if d else None
            lux, db = last("light"), last("sound")
            if lux is not None:
                # log scale: 1 lx -> 10 %, 10 lx -> 35 %, 1000 lx -> 100 % ; night < 30 %
                out["lux"] = round(lux, 1)
                out["light_pct"] = int(max(0, min(100, math.log10(lux + 1) / 3 * 100)))
            if db is not None:
                out["sound_db"] = round(db, 1)
        except (requests.RequestException, ValueError, TypeError, IndexError, AttributeError) as e:
            if not warned:
                print(f"[phone] sensors not available ({e.__class__.__name__}) – enable them in IP Webcam")
                warned = True
        if out:
            if warned or not getattr(phone_sensors_loop, "ok", False):
                print(f"[phone] sensors OK: {out}")
                phone_sensors_loop.ok, warned = True, False
            publish_json(client, s.topic("vision"), {"phone": out})
        stop.wait(1.0)


def ask_llm(args, jpg: bytes) -> str:
    import ollama  # local import: optional dependency
    resp = ollama.Client(host=args.ollama_host, timeout=args.llm_timeout).chat(
        model=args.llm,
        messages=[{"role": "user", "content": prompt_for(args.llm), "images": [jpg]}],
        options={"num_predict": 40, "temperature": 0.1},
        keep_alive="30m",
    )
    return first_sentence(resp["message"]["content"])


LIGHT = None   # LightIdentifier, loaded at start-up when --stage2 light
WARM_LOCK = threading.Lock()


def warm_up_llm(args) -> None:
    """Load the stage-2 model at start-up so the first detection is not slowed by the model load."""
    global LIGHT
    with WARM_LOCK:
        if (args.stage2 == "none" or getattr(warm_up_llm, "done", False)
                or all(c.source == "sim" for c in ST.cam_list())):
            return
        warm_up_llm.done = True
    if args.stage2 == "light":
        t0 = time.time()
        try:
            from light_id import LightIdentifier
            LIGHT = LightIdentifier()
            print(f"[ai] light identifier (faces + EfficientNet-B0) ready in {time.time() - t0:.1f} s")
        except Exception as e:
            print(f"[ai] light identifier unavailable ({e}); identification will use YOLO labels")
        return
    t0 = time.time()
    try:
        import ollama
        ollama.Client(host=args.ollama_host, timeout=180).chat(
            model=args.llm, messages=[{"role": "user", "content": "hi"}],
            options={"num_predict": 1}, keep_alive="30m")
        print(f"[ai] {args.llm} loaded in {time.time() - t0:.1f} s – ready")
    except Exception as e:
        print(f"[ai] could not load {args.llm} ({e}); identification will use YOLO labels")


def identify(args, client, s, event: dict) -> None:
    t0 = time.time()
    cam = ST.focus_cam()                 # the camera that sees the intruder
    if cam is None:
        print("[ai] no camera connected")
        return
    where = dict(cam=cam.id, cam_name=cam.name)
    if cam.source == "sim":
        time.sleep(random.uniform(0.2, 0.6))            # pretend the AI is thinking
        truth = event.get("label")                       # the simulated intruder seen by the station
        matches = [x for x in SIM_SUBJECTS if x[0] == truth]
        label, desc = random.choice(matches or SIM_SUBJECTS)
        conf, dx = round(random.uniform(0.6, 0.95), 2), 0.0
        desc = f"[simulation] {desc}"
        known = False
    else:
        if event.get("night"):
            set_flash(args, cam, True)
            time.sleep(0.4)
        with ST.lock:
            frame = None if cam.frame is None else cam.frame.copy()
            best = cam.best
        if event.get("night"):
            set_flash(args, cam, False)
        if frame is None:
            print("[ai] no frame available")
            return
        label, conf, dx = (best[0], round(best[1], 2), best[3]) if best else ("unknown", 0.0, 0.0)
        ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        name = datetime.now().strftime("snap_%Y%m%d_%H%M%S.jpg")
        (SNAP_DIR / name).write_bytes(jpg.tobytes())
        with ST.lock:
            ST.latest_snapshot = SNAP_DIR / name
        # stage 1 (< 1 s): YOLO label right away, so rule 5 can raise the alarm quickly.
        # With the light stage 2 (~0.1 s more) we send one combined message instead, so a
        # known face is recognised BEFORE rule 5 sees "person".
        if best and not (args.stage2 == "light" and LIGHT is not None):
            publish_json(client, s.topic("vision"), dict(
                yolo=label, conf=conf, desc=label, dx=dx, stage="yolo", zone=event.get("zone"),
                detect_id=event.get("detect_id"), **where,
                latency_ms=int((time.time() - t0) * 1000), snapshot=name), qos=1)
            print(f"[ai] stage 1 (YOLO): {label} ({conf}) in {int((time.time() - t0) * 1000)} ms")
        if args.stage2 == "none":
            return
        if args.stage2 == "light":
            if LIGHT is None:
                return
            t1 = time.time()
            out = LIGHT.describe(frame, best)
            latency = int((time.time() - t0) * 1000)
            publish_json(client, s.topic("vision"), dict(
                yolo=label, conf=conf, desc=out["desc"], known=out["known"], dx=dx, stage="light",
                latency_ms=latency, zone=event.get("zone"), snapshot=name,
                detect_id=event.get("detect_id"), **where), qos=1)
            print(f"[ai] stage 2 (light): \"{out['desc']}\" in {int((time.time() - t1) * 1000)} ms "
                  f"(total {latency} ms)")
            return
        if ST.ai_busy:   # the LLM is still on a previous detection: don't queue (it would time out)
            print("[ai] LLM busy with a previous detection – keeping the YOLO label for this one")
            return
        # stage 2: natural-language description by the vision LLM (slow on a CPU-only laptop)
        ST.ai_busy += 1
        try:
            desc = ask_llm(args, jpg.tobytes())
        except Exception as e:  # Ollama down / model missing -> rules keep working (cahier §7)
            print(f"[ai] LLM unavailable ({e}); keeping the YOLO label")
            return
        finally:
            ST.ai_busy -= 1
        known = False

    latency = int((time.time() - t0) * 1000)
    snap = ST.latest_snapshot.name if ST.latest_snapshot else None
    payload = dict(yolo=label, conf=conf, desc=desc, known=known, dx=dx, latency_ms=latency,
                   stage="sim" if cam.source == "sim" else "llm", **where,
                   zone=event.get("zone"), snapshot=snap, detect_id=event.get("detect_id"))
    publish_json(client, s.topic("vision"), payload, qos=1)
    print(f"[ai] {cam.name}: {label} ({conf}) – \"{desc}\" in {latency} ms")


# ---------------------------------------------------------------------------
# Telegram (alerts decided by Node-RED rule 5)
# ---------------------------------------------------------------------------
TELEGRAM_COOLDOWN_S = float(os.environ.get("TELEGRAM_COOLDOWN_S", "30"))   # at most 1 message per 30 s
_tg_last = [0.0]


def alert_photos(alert: dict) -> list:
    """Photos for a Telegram alarm: [(caption-name, jpeg bytes), ...].
    Camera alarm -> the snapshot the AI analysed; ultrasonic / tamper alarm -> a fresh frame of every live camera."""
    snap = alert.get("snapshot")
    if snap and (SNAP_DIR / snap).exists():
        return [("", (SNAP_DIR / snap).read_bytes())]
    photos = []
    with ST.lock:
        cams = list(ST.cams.values())
    for cam in cams:
        if cam.info()["live"]:
            jpg = render_jpeg(cam)
            if jpg:
                photos.append((cam.name, jpg))
    return photos[:10]                      # Telegram albums hold at most 10 photos


def send_telegram(alert: dict) -> None:
    token = os.environ.get("TELEGRAM_TOKEN", "")
    chats = [c.strip() for c in os.environ.get("TELEGRAM_CHAT_IDS", "").split(",") if c.strip()]
    if not token or not chats:
        print("[telegram] not configured (TELEGRAM_TOKEN / TELEGRAM_CHAT_IDS) – skipped")
        return
    now = time.time()
    if now - _tg_last[0] < TELEGRAM_COOLDOWN_S:
        print(f"[telegram] skipped: last message less than {TELEGRAM_COOLDOWN_S:.0f} s ago")
        return
    _tg_last[0] = now
    zones = {"left": "left side", "center": "centre", "right": "right side", "station": "at the station"}
    title = {"intrusion": "INTRUSION", "tamper": "TAMPERING"}.get(alert.get("label"), f"{alert.get('label', '?')} detected")
    caption = (f"🚨 SolarSense: {title} ({zones.get(alert.get('zone'), 'camera')})"
               f"\n{alert.get('desc', '')}\n{datetime.now():%d/%m %H:%M:%S}")
    photos = alert_photos(alert)
    api = f"https://api.telegram.org/bot{token}"
    keys = json.dumps(TG_KEYBOARD)
    for chat in chats:                     # only the group members' chat IDs (cahier §8)
        try:
            if len(photos) > 1:            # several cameras -> one album, caption on the first photo
                media = [{"type": "photo", "media": f"attach://p{i}",
                          **({"caption": caption} if i == 0 else {"caption": name})}
                         for i, (name, _) in enumerate(photos)]
                files = {f"p{i}": (f"p{i}.jpg", jpg, "image/jpeg") for i, (_, jpg) in enumerate(photos)}
                r = requests.post(f"{api}/sendMediaGroup", data={"chat_id": chat, "media": json.dumps(media)},
                                  files=files, timeout=20)
                if r.ok:                   # an album cannot carry buttons: send them right after it
                    r = requests.post(f"{api}/sendMessage", data={"chat_id": chat, "reply_markup": keys,
                                      "text": "Control the station:"}, timeout=15)
            elif photos:
                r = requests.post(f"{api}/sendPhoto", data={"chat_id": chat, "caption": caption, "reply_markup": keys},
                                  files={"photo": ("alarm.jpg", photos[0][1], "image/jpeg")}, timeout=20)
            else:                          # no camera live: text only
                r = requests.post(f"{api}/sendMessage", data={"chat_id": chat, "text": caption, "reply_markup": keys},
                                  timeout=15)
            if not r.ok:
                print(f"[telegram] chat {chat}: HTTP {r.status_code} {r.text[:120]}")
        except requests.RequestException as e:
            print(f"[telegram] failed: {e}")
    print(f"[telegram] alert sent to {len(chats)} chat(s) with {len(photos)} photo(s)")


# Buttons under every alarm + /stop /arm /disarm /status. Commands go to the station on the "cmd" topic with
# the MQTT account "app" (the only one the ACL lets publish commands); the station's confirmation is sent back.
TG_KEYBOARD = {"inline_keyboard": [[{"text": "🔕 Stop the alarm", "callback_data": "off"}],
                                   [{"text": "🔓 Disarm", "callback_data": "disarm"},
                                    {"text": "🔒 Arm", "callback_data": "arm"}]]}
TG_CMDS = {"off": ({"alarm": "off"}, "alarm_off", "🔕 Alarm stopped"),
           "disarm": ({"armed": False}, "disarmed", "🔓 Station disarmed"),
           "arm": ({"armed": True}, "armed", "🔒 Station armed")}
_tg_pending = {}        # station event type -> (chat id, who, time) waiting for the station's confirmation


def tg_confirm(event_type: str) -> None:
    """Called for every station event: tells Telegram when a command sent from Telegram was applied."""
    pend = _tg_pending.pop(event_type, None)
    token = os.environ.get("TELEGRAM_TOKEN", "")
    if pend and token and time.time() - pend[2] < 15:
        text = TG_CMDS[{v[1]: k for k, v in TG_CMDS.items()}[event_type]][2]
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          data={"chat_id": pend[0], "text": f"✅ {text} (by {pend[1]}) – confirmed by the station"}, timeout=15)
        except requests.RequestException:
            pass


def start_telegram_bot(args, s) -> None:
    token = os.environ.get("TELEGRAM_TOKEN", "")
    chats = {c.strip() for c in os.environ.get("TELEGRAM_CHAT_IDS", "").split(",") if c.strip()}
    if not token or not chats:
        return
    api = f"https://api.telegram.org/bot{token}"
    cmd = make_client(load_settings(args.profile, role="app"), "telegram")
    cmd.connect_async(s.host, s.port, keepalive=30)
    cmd.loop_start()

    def say(chat, text, keys=False):
        data = {"chat_id": chat, "text": text}
        if keys:
            data["reply_markup"] = json.dumps(TG_KEYBOARD)
        requests.post(f"{api}/sendMessage", data=data, timeout=15)

    def status_text():
        with ST.lock:
            st = dict(ST.station or {})
        if not st:
            return "📡 No news from the station (unplugged or offline?)"
        dist = f" · sensor {st['dist']} cm" if "dist" in st else ""
        return (f"📡 Station: {'🔒 armed' if st.get('armed') else '🔓 disarmed'} · "
                f"{'🚨 ALARM' if st.get('alarm') else 'no alarm'} · {st.get('state', '?')}{dist}")

    def run(key, chat, who):
        payload, confirm, _ = TG_CMDS[key]
        publish_json(cmd, s.topic("cmd"), payload, qos=1)
        _tg_pending[confirm] = (chat, who, time.time())
        print(f"[telegram] {who}: {key} -> cmd {payload}")

    def loop():
        offset = None
        try:                               # skip what was sent while the service was off
            old = requests.get(f"{api}/getUpdates", params={"offset": -1}, timeout=15).json().get("result", [])
            offset = old[-1]["update_id"] + 1 if old else None
        except (requests.RequestException, ValueError):
            pass
        print("[telegram] bot listening for buttons and /stop /arm /disarm /status")
        while True:
            try:
                res = requests.get(f"{api}/getUpdates", params={"offset": offset, "timeout": 30,
                                   "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=40).json()
            except (requests.RequestException, ValueError):
                time.sleep(5)
                continue
            for up in res.get("result", []):
                offset = up["update_id"] + 1
                try:
                    if "callback_query" in up:
                        q = up["callback_query"]
                        chat, who = str(q["message"]["chat"]["id"]), q["from"].get("first_name", "?")
                        if chat not in chats:
                            requests.post(f"{api}/answerCallbackQuery", data={"callback_query_id": q["id"], "text": "Not allowed"}, timeout=15)
                            continue
                        key = q.get("data", "")
                        if key in TG_CMDS:
                            run(key, chat, who)
                        requests.post(f"{api}/answerCallbackQuery",
                                      data={"callback_query_id": q["id"], "text": "Sent to the station…"}, timeout=15)
                    elif "message" in up:
                        m = up["message"]
                        chat, who = str(m["chat"]["id"]), m.get("from", {}).get("first_name", "?")
                        text = (m.get("text") or "").split("@")[0].strip().lower()
                        if chat not in chats:
                            say(chat, "⛔ This bot only answers the SolarSense group members.")
                            continue
                        key = {"/stop": "off", "/off": "off", "/arm": "arm", "/disarm": "disarm"}.get(text)
                        if key:
                            run(key, chat, who)
                            say(chat, "Sent to the station…")
                        else:              # /status, /start or anything else: state + buttons
                            say(chat, status_text(), keys=True)
                except (requests.RequestException, KeyError) as e:
                    print(f"[telegram] update failed: {e}")

    threading.Thread(target=loop, daemon=True).start()


# ---------------------------------------------------------------------------
# MQTT
# ---------------------------------------------------------------------------
def start_mqtt(args, s):
    client = make_client(s, "vision")

    def on_connect(c, _u, _f, rc, _p):
        print(f"[mqtt] connected to {s.host}:{s.port} root '{s.root}' rc={rc}")
        c.subscribe(s.topic("#"))

    def on_message(c, _u, msg):
        try:
            doc = json.loads(msg.payload)
        except ValueError:
            return
        kind = msg.topic.rsplit("/", 1)[-1]
        if kind == "status":
            with ST.lock:
                ST.station, ST.state = doc, doc.get("state", ST.state)
            return
        rec = dict(ts=datetime.now(timezone.utc).isoformat(timespec="seconds"), topic=kind, **doc)
        if kind == "vision" and "desc" not in doc:
            return                                   # skip the 5 Hz detection stream in history
        with ST.lock:
            ST.history.appendleft(rec)
        if kind == "event":
            if doc.get("type") in ("alarm_off", "armed", "disarmed"):
                threading.Thread(target=tg_confirm, args=(doc["type"],), daemon=True).start()
            if doc.get("type") == "detect":
                doc["detect_id"] = int(time.time() * 1000)   # ties the AI result to this detection
                with ST.lock:
                    ST.state, ST.last_detect = "detected", doc
                threading.Thread(target=identify, args=(args, c, s, doc), daemon=True).start()
            elif doc.get("type") == "clear":
                with ST.lock:
                    ST.state = "watch"
        elif kind == "vision":
            with ST.lock:
                ST.last_vision = doc
        elif kind == "alert" and doc.get("level") == "alarm":
            threading.Thread(target=send_telegram, args=(doc,), daemon=True).start()

    client.on_connect, client.on_message = on_connect, on_message
    client.connect_async(s.host, s.port, keepalive=20)
    client.loop_start()
    return client


# ---------------------------------------------------------------------------
# Web server (dashboard)
# ---------------------------------------------------------------------------
def lan_ip() -> str:
    """The laptop's address on the local network (UDP 'connect' only picks the route: nothing is sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
            u.connect(("8.8.8.8", 80))
            return u.getsockname()[0]
    except OSError:
        return ""


def build_app(args, s) -> Flask:
    app = Flask(__name__, static_folder=None)
    dash_user = os.environ.get("DASH_USER", "admin")
    dash_pass = os.environ.get("DASH_PASS", "")

    def protected(view):
        @wraps(view)
        def wrapper(*a, **kw):
            if dash_pass:
                auth = request.authorization
                if not auth or auth.username != dash_user or auth.password != dash_pass:
                    return Response("Login required", 401,
                                    {"WWW-Authenticate": 'Basic realm="SolarSense"'})
            return view(*a, **kw)
        return wrapper

    @app.route("/")
    @protected
    def index():
        return send_from_directory(DASHBOARD_DIR, "index.html")

    @app.route("/<path:name>")
    @protected
    def static_files(name):
        if name.split("/")[0] in ("api", "video", "snapshot"):
            abort(404)
        return send_from_directory(DASHBOARD_DIR, name)

    @app.route("/api/config")
    @protected
    def config():
        app_user = "app" if s.profile == "local" else ""
        app_pass = os.environ.get("MQTT_APP_PASS", "") if app_user else ""
        return jsonify(ws_url=s.ws_url, root=s.root, user=app_user, password=app_pass,
                       profile=s.profile, video=cv2 is not None, lan_ip=lan_ip())

    @app.route("/api/cameras", methods=["GET", "POST"])
    @protected
    def cameras():
        """GET: connected cameras. POST {"ip": "192.168.1.23", "name": "Entrée"} adds one
        (ip may also be a URL, '0' = PC webcam, 'sim')."""
        if request.method == "POST":
            if cv2 is None:
                return jsonify(error="opencv is not installed: no camera possible"), 400
            body = request.get_json(silent=True) or {}
            try:
                source = normalize_source(body.get("ip", ""))
                err = probe_source(source)
                if err:
                    return jsonify(error=err), 502
                cam = add_camera(args, source, str(body.get("name") or ""))
            except ValueError as e:
                return jsonify(error=str(e)), 400
            print(f"[camera] {cam.name} added from the dashboard ({source})")
        with ST.lock:
            focus = ST.best_cam
        return jsonify(cameras=[c.info() for c in ST.cam_list()], fps=round(ST.fps, 1), focus=focus)

    @app.route("/api/cameras/<cam_id>", methods=["DELETE"])
    @protected
    def camera_remove(cam_id):
        if not remove_camera(cam_id):
            abort(404)
        print(f"[camera] {cam_id} removed from the dashboard")
        return jsonify(cameras=[c.info() for c in ST.cam_list()], fps=round(ST.fps, 1))

    @app.route("/api/history")
    @protected
    def history():
        rows = query_influx() if os.environ.get("INFLUX_TOKEN") else None
        if rows is None:
            with ST.lock:
                rows = list(ST.history)[:100]
        return jsonify(rows)

    @app.route("/video")
    @app.route("/video/<cam_id>")
    @protected
    def video(cam_id=None):
        with ST.lock:
            cam = ST.cams.get(cam_id) if cam_id else next(iter(ST.cams.values()), None)
        if cam is None:
            abort(404)

        def gen():
            while not cam.stop.is_set():
                t0 = time.time()
                jpg = render_jpeg(cam)
                if jpg:
                    yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
                time.sleep(max(0.0, 0.066 - (time.time() - t0)))   # ~15 fps
        return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")

    @app.route("/snapshot/<name>")
    @protected
    def snapshot(name):
        if name == "latest.jpg":
            with ST.lock:
                p = ST.latest_snapshot
            if not p:
                abort(404)
            return send_from_directory(p.parent, p.name)
        return send_from_directory(SNAP_DIR, name)

    return app


def query_influx():
    """Last 24 h of events / vision results / commands from InfluxDB (None if unreachable)."""
    url = os.environ.get("INFLUX_URL", "http://localhost:8086")
    flux = f'''from(bucket: "{os.environ.get("INFLUX_BUCKET", "detections")}")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "event" or r._measurement == "vision" or r._measurement == "cmd" or r._measurement == "alert")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> group() |> sort(columns: ["_time"], desc: true) |> limit(n: 100)'''
    try:
        r = requests.post(f"{url}/api/v2/query", params={"org": os.environ.get("INFLUX_ORG", "solarsense")},
                          headers={"Authorization": f"Token {os.environ['INFLUX_TOKEN']}",
                                   "Accept": "application/csv", "Content-Type": "application/vnd.flux"},
                          data=flux, timeout=3)
        r.raise_for_status()
    except requests.RequestException:
        return None
    import csv
    rows = []
    reader = csv.DictReader(io.StringIO(r.text))
    for row in reader:
        if not row.get("_time"):
            continue
        rec = {k: v for k, v in row.items() if k and not k.startswith("_") and k not in ("result", "table", "") and v != ""}
        rec["ts"], rec["topic"] = row["_time"], row.get("_measurement", "")
        rows.append(rec)
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="sim",
                    help="first camera: 'sim', webcam index (0), stream URL, phone IP, or 'none' "
                         "(more cameras can be added from the dashboard)")
    ap.add_argument("--sim-period", type=float, default=20, help="simulation: seconds between two intruders")
    ap.add_argument("--profile", choices=["public", "local"], default=None)
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--host", default="0.0.0.0", help="0.0.0.0 = reachable from phones on the LAN")
    ap.add_argument("--yolo", default=str(PROJECT_ROOT / "vision" / "yolov8n.pt"))
    ap.add_argument("--imgsz", type=int, default=416)
    ap.add_argument("--llm", default=os.environ.get("VISION_MODEL", "moondream"))
    ap.add_argument("--ollama-host", default=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"))
    ap.add_argument("--llm-timeout", type=float, default=90)
    ap.add_argument("--no-llm", action="store_true", help="YOLO only (same as --stage2 none)")
    ap.add_argument("--stage2", choices=["light", "llm", "none"], default="light",
                    help="after YOLO: light = face recognition + EfficientNet (~0.1 s, default), "
                         "llm = Ollama vision model (--llm, ~30 s on this laptop), none = YOLO only")
    ap.add_argument("--https", action="store_true",
                    help="serve the dashboard over HTTPS and use wss:// (port 9443) – browsers must trust server/mosquitto/certs/ca.crt")
    ap.add_argument("--cam-control", default="", help="ESP32-CAM base URL for the flash, e.g. http://192.168.1.50")
    ap.add_argument("--phone", default="", help="IP Webcam base URL for torch + sensors "
                    "(default: taken from --source when it is http://<ip>:8080/...)")
    args = ap.parse_args()
    if args.no_llm:
        args.stage2 = "none"

    if cv2 is None and args.source != "sim":
        raise SystemExit("opencv-python is not installed: pip install opencv-python ultralytics")
    s = load_settings(args.profile, role="vision")
    ssl_ctx = None
    if args.https:
        certs = PROJECT_ROOT / "server" / "mosquitto" / "certs"
        ssl_ctx = (str(certs / "server.crt"), str(certs / "server.key"))
        if s.profile == "local":
            s.ws_url = "wss://{browser}:9443"
    global START_SOURCE
    stop = STOP
    ST.phone = args.phone
    client = start_mqtt(args, s)
    start_telegram_bot(args, s)
    if cv2 is not None:
        src = args.source
        START_SOURCE = "" if src == "none" else (src if Path(src).is_file() else normalize_source(src))
        if START_SOURCE:
            add_camera(args, START_SOURCE, save=False)
        load_cameras(args)            # cameras added from the dashboard last time
        threading.Thread(target=detect_loop, args=(args, client, s, stop), daemon=True).start()
        threading.Thread(target=phone_sensors_loop, args=(args, client, s, stop), daemon=True).start()
    else:
        print("[video] opencv not installed – running without video (simulation only)")

    threading.Thread(target=warm_up_llm, args=(args,), daemon=True).start()
    scheme = "https" if args.https else "http"
    print(f"Dashboard: {scheme}://localhost:{args.port}  (profile {s.profile}, source {args.source})")
    try:
        build_app(args, s).run(host=args.host, port=args.port, threaded=True, use_reloader=False,
                               ssl_context=ssl_ctx)
    finally:
        stop.set()
        client.loop_stop()


if __name__ == "__main__":
    main()
