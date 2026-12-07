"""Register a group member's face for SolarSense (known faces do not trigger the alarm).

    python vision/enroll_face.py Reda                 # laptop webcam
    python vision/enroll_face.py Adnane --source http://<phone-ip>:8080/video

Look at the camera and turn your head a little: it saves 5 photos that contain a face
in vision/faces/<Name>/. Stop the vision service first if it is using the same webcam.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--source", default="0")
ap.add_argument("--count", type=int, default=5)
args = ap.parse_args()

out = HERE / "faces" / args.name
out.mkdir(parents=True, exist_ok=True)
det = cv2.FaceDetectorYN.create(str(HERE / "models" / "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.9)
cap = cv2.VideoCapture(int(args.source) if args.source.isdigit() else args.source)
if not cap.isOpened():
    raise SystemExit(f"cannot open camera {args.source} (is the vision service using it?)")

print(f"Look at the camera, {args.name}…")
saved, last, t_end = 0, 0.0, time.time() + 30
while saved < args.count and time.time() < t_end:
    ok, frame = cap.read()
    if not ok:
        continue
    det.setInputSize((frame.shape[1], frame.shape[0]))
    _, faces = det.detect(frame)
    if faces is not None and len(faces) == 1 and time.time() - last > 0.7:
        saved += 1
        last = time.time()
        cv2.imwrite(str(out / f"{saved}.jpg"), frame)
        print(f"  photo {saved}/{args.count} saved")
cap.release()
print(f"{saved} photo(s) in {out}" if saved else "no face found – more light, face the camera")
