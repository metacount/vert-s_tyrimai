"""Akinių video: kadrų stingimai ir aplinka (Hub / Shooting Range / akinių kamera) kiekvienam kadrui.

  python video_aplinka.py <video.mp4> <isvestis.csv>

Aplinka pagal spalvas viršutinėje kadro pusėje (32x32 sumažintas kadras):
  hub   - mėlynas dangus (B > R + 25 ir B > 120) > 15 % viršaus;
  range - tamsūs pilki tonai, be dangaus;
  rankinis koregavimas: notebook'e pagal kadrų lapą (kadrų lapas tikrinamas akimis).
Stingimas = kadras (64x64, pilkas) identiškas ankstesniam (vidutinis skirtumas < 0,05); tarpas_ms - laikas tarp kadrų (pts).
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def frames(video, w=64, h=64):
    cmd = ["ffmpeg", "-v", "error", "-i", str(video), "-fps_mode", "passthrough", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3).astype(np.int16)


def main():
    video, out = Path(sys.argv[1]), Path(sys.argv[2])
    fps = 30.0
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip()
    if "/" in r:
        a, b = r.split("/")
        fps = float(a) / float(b)
    rows, prev = [], None
    for i, f in enumerate(frames(video)):
        top = f[:32]
        sky = np.mean((top[..., 2] > top[..., 0] + 25) & (top[..., 2] > 120))
        g = f.mean(axis=2)
        diff = float(np.abs(g - prev).mean()) if prev is not None else np.nan
        prev = g
        rows.append({"kadras": i, "t_s": i / fps, "dangus": float(sky), "sviesumas": float(g.mean()), "skirtumas": diff})
    d = pd.DataFrame(rows)
    pts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.split()
    pts = np.sort(np.array([float(x) for x in pts if x and x != "N/A"]))
    if len(pts) == len(d):                      # tikras kadro laikas (kintamas kadrų dažnis)
        d["t_s"] = pts - pts[0]
    d["tarpas_ms"] = d.t_s.diff() * 1000
    d["stingimas"] = d.skirtumas < 0.05         # identiškas kadras (srautas nepateikė naujo)
    d.to_csv(out, index=False)
    print(f"{len(d)} kadrų, {fps:.2f} fps -> {out}")


if __name__ == "__main__":
    main()
