"""Kadrų signalai iš video -> CSV (vienas eilutė = vienas kadras).

Signalai skaičiuojami sumažintame kadre (160 px pločio), 4x4 langelių tinkle, kad būtų atsparu
uždengtoms vietoms (pvz., V4 Settings langas VM vaizde):
  luma        vidutinis šviesumas (0-255)
  warm        „šiltumas“ = vidurkis max(0, (R+G)/2 - B): šūvio žybsnis geltonas
  motion      vidutinis |kadras - ankstesnis kadras| (pilkas): judesys / užstrigimas (0 = identiškas kadras)
  warm_cNN    warm kiekviename iš 16 langelių (eilutė*4 + stulpelis)

Naudojimas:
  python signals.py <video> [<out.csv>]
"""
import csv
import sys
import time
from pathlib import Path

import cv2
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
W = 160
GRID = 4


def frame_signals(path: Path, out: Path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise SystemExit(f"Nepavyko atidaryti: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    n_total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cols = ["frame", "t_ms", "luma", "warm", "motion"] + [f"warm_c{i:02d}" for i in range(GRID * GRID)]
    prev = None
    t0 = time.time()
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        i = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            t_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            h = int(img.shape[0] * W / img.shape[1])
            small = cv2.resize(img, (W, h), interpolation=cv2.INTER_AREA).astype(np.float32)
            b, g, r = small[..., 0], small[..., 1], small[..., 2]
            gray = 0.114 * b + 0.587 * g + 0.299 * r
            warm = np.maximum(0.0, (r + g) / 2 - b)
            motion = float(np.abs(gray - prev).mean()) if prev is not None else 0.0
            prev = gray
            cells = [warm[y * h // GRID:(y + 1) * h // GRID, x * W // GRID:(x + 1) * W // GRID].mean()
                     for y in range(GRID) for x in range(GRID)]
            w.writerow([i, f"{t_ms:.3f}", f"{gray.mean():.3f}", f"{warm.mean():.3f}", f"{motion:.4f}"]
                       + [f"{c:.3f}" for c in cells])
            i += 1
            if i % 1000 == 0:
                print(f"  {i}/{n_total} kadrų ({time.time() - t0:.0f} s)", flush=True)
    cap.release()
    print(f"{path.name}: {i} kadrų, {fps:.2f} fps -> {out}")


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_name(src.stem + "_signals.csv")
    frame_signals(src, dst)
