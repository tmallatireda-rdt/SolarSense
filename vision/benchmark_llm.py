#!/usr/bin/env python3
"""AI evaluation (cahier des charges §7): accuracy + response time per model.

Put test images in a folder, named after what they show (the expected word
first): cat_1.jpg, dog_kitchen.jpg, bird-2.png, person_01.jpg ...
For each model, every image is sent with the same prompt as the live service.
An answer counts as correct if it contains the expected word (or a synonym).

    python vision/benchmark_llm.py test_images/ --models moondream gemma3:4b qwen2.5vl:3b
Results: table on screen + CSV (default vision/benchmark_results.csv).
"""
from __future__ import annotations

import argparse
import csv
import re
import statistics
import time
from pathlib import Path

import cv2
import numpy as np
import ollama

from vision_service import first_sentence, prompt_for

SYNONYMS = {
    "cat": ["cat", "kitten", "kitty", "chat"],
    "dog": ["dog", "puppy", "chien", "labrador", "retriever"],
    "bird": ["bird", "oiseau", "pigeon", "sparrow", "parrot", "eagle", "owl"],
    "person": ["person", "persons", "man", "men", "woman", "women", "boy", "girl", "child", "children", "people", "human", "player"],
    "drone": ["drone", "quadcopter"],
    "horse": ["horse"], "cow": ["cow", "cattle"], "sheep": ["sheep", "lamb"],
    "bus": ["bus"], "car": ["car", "vehicle"],
}


def fresh_bytes(path: Path) -> bytes:
    """Re-encode with one random pixel changed: Ollama caches images it has already seen,
    which would make the timing look much better than with a real camera (always new frames)."""
    img = cv2.imread(str(path))
    y, x = np.random.randint(0, img.shape[0]), np.random.randint(0, img.shape[1])
    img[y, x] = np.random.randint(0, 255, 3)
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()


def expected_of(path: Path) -> str:
    return re.split(r"[_\-\s\d.]", path.stem.lower())[0]


def is_correct(expected: str, answer: str) -> bool:
    words = SYNONYMS.get(expected, [expected])
    return any(re.search(rf"\b{re.escape(w)}s?\b", answer.lower()) for w in words)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--models", nargs="+", default=["moondream", "gemma3:4b"])
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--timeout", type=float, default=60, help="seconds per image before counting a failure")
    ap.add_argument("--csv", type=Path, default=Path(__file__).with_name("benchmark_results.csv"))
    args = ap.parse_args()

    images = sorted(p for p in args.folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not images:
        raise SystemExit(f"no images in {args.folder}")
    client = ollama.Client(host=args.host, timeout=args.timeout)
    rows, summary = [], []
    for model in args.models:
        print(f"\n=== {model}: warming up (first load is not counted)")
        client.chat(model=model, messages=[{"role": "user", "content": "hi"}],
                    options={"num_predict": 1}, keep_alive="30m")
        times, ok = [], 0
        for img in images:
            exp = expected_of(img)
            t0 = time.time()
            try:
                r = client.chat(model=model, keep_alive="30m",
                                messages=[{"role": "user", "content": prompt_for(model), "images": [fresh_bytes(img)]}],
                                options={"num_predict": 40, "temperature": 0.1})
                full = r["message"]["content"].strip().replace("\n", " ")
            except Exception as e:          # timeout = counts as a failure
                full = f"<error: {type(e).__name__}>"
            dt = time.time() - t0
            ans = first_sentence(full) or full
            good = is_correct(exp, ans)
            ok += good
            times.append(dt)
            rows.append(dict(model=model, image=img.name, expected=exp, correct=int(good),
                             seconds=round(dt, 2), answer=ans))
            print(f"  {'✓' if good else '✗'} {img.name:<28} {dt:5.1f} s  {ans[:90]}")
        summary.append((model, ok, len(images), statistics.mean(times), max(times)))

    with open(args.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"\n{'model':<16}{'accuracy':>12}{'mean time':>12}{'max time':>11}   (target < 5 s)")
    for model, ok, n, mean, mx in summary:
        print(f"{model:<16}{f'{ok}/{n} ({100 * ok / n:.0f}%)':>12}{mean:>10.1f} s{mx:>9.1f} s")
    print(f"details: {args.csv}")


if __name__ == "__main__":
    main()
