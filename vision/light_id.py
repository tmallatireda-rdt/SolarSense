"""SolarSense – fast stage-2 identification (replaces the slow vision LLM on a CPU laptop).

YOLO (stage 1) already gives the class and the box. Here we look closer at that box only:
  * person   -> face detection (YuNet) + face recognition (SFace) against vision/faces/
                -> "Reda (known face)" or "unknown person"
  * animal   -> EfficientNet-B0 (ImageNet, 1000 classes) on the crop -> species / breed
  * phone / screen -> EfficientNet-B0 on the screen crop -> "a phone showing a tabby cat"
  * anything else -> the YOLO label
Everything runs on the CPU in about 0.1-0.3 s.

Known faces: put one or more photos per person in vision/faces/, named <Name>.jpg or
<Name>/<anything>.jpg (or run vision/enroll_face.py <Name> to take them with the webcam).
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
FACES = HERE / "faces"
YUNET = MODELS / "face_detection_yunet_2023mar.onnx"
SFACE = MODELS / "face_recognition_sface_2021dec.onnx"
FACE_MATCH = 0.363            # SFace cosine threshold recommended by OpenCV

ANIMALS = {"bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "teddy bear"}
SCREENS = {"cell phone", "tv", "laptop", "book"}
# ImageNet classes that just mean "a device / a screen" – skipped when reading what a phone shows
DEVICE_WORDS = ("phone", "screen", "monitor", "television", "laptop", "notebook", "computer", "iPod",
                "remote control", "modem", "web site", "envelope", "packet", "binder", "rule",
                "switch", "hard disc", "carton", "menu", "comic book", "book jacket", "slide rule")


def an(noun: str) -> str:
    """'a cat' / 'an Egyptian cat'."""
    return ("an " if noun[:1].lower() in "aeiou" else "a ") + noun


def imagenet_group(idx: int) -> str:
    """Rough family of an ImageNet class index (to say "a Labrador retriever (dog)")."""
    if 151 <= idx <= 268:
        return "dog"
    if 281 <= idx <= 285:
        return "cat"
    if 7 <= idx <= 24 or 80 <= idx <= 100 or 127 <= idx <= 146:
        return "bird"
    if 286 <= idx <= 293:
        return "wild cat"
    return ""


class LightIdentifier:
    def __init__(self) -> None:
        import torch
        import torchvision.models as M
        self.torch = torch
        w = M.EfficientNet_B0_Weights.DEFAULT
        self.cls = M.efficientnet_b0(weights=w).eval()
        self.tf = w.transforms()
        self.cats = w.meta["categories"]
        self.det = cv2.FaceDetectorYN.create(str(YUNET), "", (320, 320), 0.8)
        self.rec = cv2.FaceRecognizerSF.create(str(SFACE), "")
        self.known: list[tuple[str, np.ndarray]] = []
        self.load_faces()
        # warm-up so the first lock is not slow
        self.classify(np.zeros((224, 224, 3), np.uint8))

    # ------------------------------------------------------------------ faces
    def _faces(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        _, faces = self.det.detect(img)
        return faces if faces is not None else np.empty((0, 15), np.float32)

    def _embed(self, img: np.ndarray, face: np.ndarray) -> np.ndarray:
        return self.rec.feature(self.rec.alignCrop(img, face))

    def load_faces(self) -> None:
        self.known.clear()
        for p in sorted(FACES.glob("*.jpg")) + sorted(FACES.glob("*/*.jpg")):
            name = p.stem if p.parent == FACES else p.parent.name
            img = cv2.imread(str(p))
            if img is None:
                continue
            faces = self._faces(img)
            if len(faces):
                biggest = max(faces, key=lambda f: f[2] * f[3])
                self.known.append((name, self._embed(img, biggest)))
        names = sorted({n for n, _ in self.known})
        print(f"[light] {len(self.known)} face photo(s) enrolled: {', '.join(names) or 'none'}")

    def who(self, img: np.ndarray) -> tuple[str | None, bool]:
        """(name or None, face_seen)."""
        faces = self._faces(img)
        if not len(faces):
            return None, False
        face = max(faces, key=lambda f: f[2] * f[3])
        if not self.known:
            return None, True
        emb = self._embed(img, face)
        name, score = max(((n, self.rec.match(emb, k, cv2.FaceRecognizerSF_FR_COSINE)) for n, k in self.known),
                          key=lambda t: t[1])
        return (name if score >= FACE_MATCH else None), True

    # ------------------------------------------------------------- classifier
    def classify(self, img_bgr: np.ndarray, k: int = 5) -> list[tuple[int, str, float]]:
        from PIL import Image
        x = self.tf(Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))).unsqueeze(0)
        with self.torch.inference_mode():
            p = self.cls(x).softmax(1)[0]
        top = p.topk(k)
        return [(int(i), self.cats[int(i)], float(v)) for v, i in zip(top.values, top.indices)]

    # ------------------------------------------------------------------- main
    def describe(self, frame: np.ndarray, best) -> dict:
        """best = (label, conf, (x1,y1,x2,y2), dx) from YOLO, or None.
        Returns {"desc": str, "known": bool}."""
        if best is None:
            idx, name, p = self.classify(frame, 1)[0]
            return {"desc": f"maybe a {name} ({p:.0%})", "known": False}
        label, _, (x1, y1, x2, y2), _ = best
        h, w = frame.shape[:2]
        px, py = int((x2 - x1) * 0.1), int((y2 - y1) * 0.1)      # 10 % margin around the box
        crop = frame[max(0, y1 - py):min(h, y2 + py), max(0, x1 - px):min(w, x2 + px)]
        if crop.size == 0:
            crop = frame

        if label == "person":
            name, seen = self.who(crop)
            if name:
                return {"desc": f"{name} (known face)", "known": True}
            if seen:
                return {"desc": "an unknown person" if self.known else "a person (face visible)", "known": False}
            return {"desc": "a person (face not visible)", "known": False}

        if label in ANIMALS:
            idx, name, p = self.classify(crop, 1)[0]
            fam = imagenet_group(idx) or label
            if p < 0.15:
                return {"desc": an(label), "known": False}
            return {"desc": f"{an(name)} ({fam})" if fam not in name.lower() else an(name), "known": False}

        if label in SCREENS:
            for idx, name, p in self.classify(crop, 5):
                if p >= 0.08 and not any(d.lower() in name.lower() for d in DEVICE_WORDS):
                    fam = imagenet_group(idx)
                    what = f"{name} ({fam})" if fam and fam not in name.lower() else name
                    return {"desc": f"{an(label)} showing {an(what)}", "known": False}
            return {"desc": an(label), "known": False}

        return {"desc": an(label), "known": False}


if __name__ == "__main__":       # quick test: python vision/light_id.py img1.jpg img2.jpg ...
    import sys
    import time
    from ultralytics import YOLO
    yolo = YOLO(str(HERE / "yolov8n.pt"))
    lid = LightIdentifier()
    for path in sys.argv[1:]:
        img = cv2.imread(path)
        t = time.time()
        r = yolo.predict(img, imgsz=416, conf=0.35, verbose=False)[0]
        best = None
        for b in r.boxes:
            if best is None or float(b.conf[0]) > best[1]:
                best = (r.names[int(b.cls[0])], float(b.conf[0]), tuple(int(v) for v in b.xyxy[0]), 0.0)
        t1 = time.time()
        out = lid.describe(img, best)
        print(f"{Path(path).name:22s} yolo={best[0] if best else '-':10s} {1000*(t1-t):4.0f} ms | "
              f"light: {out['desc']:45s} {1000*(time.time()-t1):4.0f} ms")
