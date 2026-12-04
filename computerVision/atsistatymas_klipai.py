"""Klipai ir pavyzdžiai notebook'ui `profiliu_palyginimas.ipynb` (atsistatymas, aplinka, trikdžiai).

  python atsistatymas_klipai.py

Akinių video laikas: failo vardas ScreenRecording_YYYY.MM.DD-HH.MM.SS = pradžia UTC+1 (akinių laiko juosta),
tracking failų vardai - vietos laikas (UTC+2). Klipai su ±2,5 s atsarga, todėl ~1 s laikrodžių paklaida netrukdo.
Kiekvienam klipui: mp4 (ffmpeg, be perkodavimo), kadrų juosta png ir tracking grafikas png.
"""
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import palyginimas as P
from profiles import pos, rot

HERE = Path(__file__).resolve().parent
VID = HERE.parent / "ShootingRange" / "data" / "video" / "akiniai"
OUT = HERE / "out" / "atsistatymas"
KL = OUT / "klipai"


def video_start(name):
    """Akinių video pradžia vietos laiku (UTC+2)."""
    s = name.split("_")[1].replace(".mp4", "")
    return datetime.strptime(s, "%Y.%m.%d-%H.%M.%S") + timedelta(hours=1)


def tracking_start(csv):
    return datetime.strptime(csv.name[:19], "%Y-%m-%d_%H-%M-%S")


def clip(video, t_from, dur, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t_from:.2f}", "-i", str(VID / video), "-t", f"{dur:.2f}",
                    "-c", "copy", str(out)], check=True)


def strip(video, times, labels, out, title):
    """Kadrų juosta (vaizdo centras) nurodytais video laikais."""
    imgs = []
    for t in times:
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(VID / video), "-frames:v", "1",
                            "-vf", "crop=iw/2:ih/2,scale=360:-1", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True).stdout
        imgs.append(plt.imread(__import__("io").BytesIO(b), format="png") if b else None)
    fig, axs = plt.subplots(1, len(times), figsize=(3 * len(times), 3.3))
    for ax, im, lab in zip(axs, imgs, labels):
        if im is not None:
            ax.imshow(im)
        ax.set_title(lab, fontsize=9, color=P.TEXT)
        ax.axis("off")
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=P.TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=80)
    plt.close(fig)


def sustojimas_grafikas(csv, t0, out, title, pries=1.0, po=3.0):
    """Raw ir Shown posūkis + padėtis aplink sustojimą (t0 - tracking laikas, s)."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    m = (t >= t0 - pries) & (t <= t0 + po)
    raw, sh = rot(df, "Raw"), rot(df, "Shown")
    yr = np.degrees(np.unwrap(np.radians(raw[:, 1])))
    ys = np.degrees(np.unwrap(np.radians(sh[:, 1])))
    e_deg = P._kampas(raw, sh)
    e_mm = np.linalg.norm(pos(df, "Shown") - pos(df, "Raw"), axis=1) * 1000
    x = t[m] - t0
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.2))
    ax = axs[0]
    ax.plot(x, yr[m] - yr[m][0], color=P.SPALVA["Raw"], linewidth=2, label="Raw (tikras)")
    ax.plot(x, ys[m] - yr[m][0], color="#257de0", linewidth=2, label="Shown (rodomas)")
    ax.axvline(0, color=P.TEXT2, linewidth=1, linestyle=(0, (3, 3)))
    P._style(ax, "Posūkis (yaw)", "s nuo sustojimo", "°")
    ax.legend(frameon=False, fontsize=8)
    ax = axs[1]
    ax.plot(x, e_deg[m], color="#257de0", linewidth=2)
    ax.axhline(P.SLENKSTIS_DEG, color=P.TEXT2, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(x[-1], P.SLENKSTIS_DEG, f" {P.SLENKSTIS_DEG}°", color=P.TEXT2, fontsize=8, va="bottom", ha="right")
    ax.axvline(0, color=P.TEXT2, linewidth=1, linestyle=(0, (3, 3)))
    ax.set_ylim(0, max(1.0, float(np.nanmax(e_deg[m])) * 1.1))
    P._style(ax, f"Shown nuo Raw (padėtis po sustojimo {e_mm[m][x >= 0][-1]:.0f} mm)", "s nuo sustojimo", "°")
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=P.TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=90)
    plt.close(fig)


def geriausias_sustojimas(csv):
    """Ryškiausias sustojimas: greičiausias judesys prieš, ramybė ≥ 1,5 s."""
    ev = [e for e in P.sustojimai_failas(csv) if e["ramybe_s"] >= 1.5]
    if not ev:
        ev = P.sustojimai_failas(csv)
    return max(ev, key=lambda e: e["greitis_pries"]) if ev else None


def main():
    KL.mkdir(parents=True, exist_ok=True)
    rows = []
    # 1. Sustojimai: bandymo 4 video 15.11.49 (16:11:49–16:15:36) dengia LT2 16-12-56, LT5 16-13-49, Raw 16-14-36
    video = "ScreenRecording_2026.12.03-15.11.49.mp4"
    v0 = video_start(video)
    for f, nm in (("2026-12-03_16-14-36_HK416.csv", "Raw"), ("2026-12-03_16-12-56_HK416.csv", "LT2"),
                  ("2026-12-03_16-11-54_HK416.csv", "LT5")):
        csv = P.BANDYMAI[4] / f
        e = geriausias_sustojimas(csv)
        if e is None:
            continue
        t_first = pd.read_csv(csv, sep=";", usecols=["time (s)"])["time (s)"].iloc[0]
        tv = (tracking_start(csv) + timedelta(seconds=e["t0"] - t_first) - v0).total_seconds()
        stem = f"sustojimas_{nm}"
        clip(video, tv - 2.5, 6.0, KL / f"{stem}.mp4")
        strip(video, [tv - 0.3, tv, tv + 0.5, tv + 1.0, tv + 2.0], ["−0,3 s", "sustojo", "+0,5 s", "+1 s", "+2 s"],
              OUT / f"{stem}_kadrai.png", f"{nm}: kadrai aplink sustojimą (video {tv:.1f} s)")
        sustojimas_grafikas(csv, e["t0"], OUT / f"{stem}.png",
                            f"{nm}: sustojimas po {e['greitis_pries']:.0f} °/s judesio ({f[11:19]}, +{e['t0'] - t_first:.1f} s)")
        rows.append({"klipas": f"{stem}.mp4", "video": video, "video_s": round(tv, 1), "profilis": nm, "failas": f,
                     "nuokrypis_sustojus_deg": round(e["deg_0"], 2), "laikas_iki_vietos_s": e["laikas_abu_s"]})

    # 2. Aplinka: video 15.56.19 (16:56:18–16:59:56): Shooting Range 0–30 s, Hub ~100–169 s, Shooting Range 170–184 s
    video = "ScreenRecording_2026.12.03-15.56.19.mp4"
    for stem, a, d, ttl in (("aplinka_range_A", 2, 18, "Shooting Range (165538 Raw)"), ("aplinka_hub", 120, 20, "Hub (165731 Raw)"),
                            ("aplinka_perejimas_i_range", 160, 25, "Hub → Shooting Range (165731 Raw)")):
        clip(video, a, d, KL / f"{stem}.mp4")
        rows.append({"klipas": f"{stem}.mp4", "video": video, "video_s": a, "profilis": "Raw", "failas": ttl})
    strip(video, [10, 130, 150, 174, 180], ["Range 10 s", "Hub 130 s", "Hub 150 s", "Range 174 s", "Range 180 s"],
          OUT / "aplinka_kadrai.png", "Paskutinis akinių video: Shooting Range ir Hub")

    # 3. Trikdis (frozen hold) judant, kurį dengia video: bandymas 3 LT2 15-15-38, +10,1 s; video 14.09.06 (15:09:06–)
    video = "ScreenRecording_2026.12.03-14.09.06.mp4"
    csv = P.BANDYMAI[3] / "2026-12-03_15-15-38_HK416.csv"
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    e = np.linalg.norm(pos(df, "Shown") - pos(df, "Raw"), axis=1) * 1000
    i = int(np.argmax((e > 100) & (t - t[0] > 3)))
    tv = (tracking_start(csv) + timedelta(seconds=t[i] - t[0]) - video_start(video)).total_seconds()
    clip(video, tv - 2.5, 5.0, KL / "trikdis_frozen_hold_LT2.mp4")
    strip(video, [tv - 0.3, tv, tv + 0.15, tv + 0.3, tv + 0.6], ["−0,3 s", "pradžia", "+0,15 s", "+0,3 s", "+0,6 s"],
          OUT / "trikdis_kadrai.png", f"LT2: Fire Hold „frozen hold“ (padėtis iki {e[i:i + 60].max():.0f} mm nuo Raw)")
    m = (t >= t[i] - 1) & (t <= t[i] + 2)
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(t[m] - t[i], e[m], color="#257de0", linewidth=2)
    P._style(ax, "LT2: rodomos padėties nuokrypis nuo Raw trikdžio metu", "s", "mm")
    fig.tight_layout()
    fig.savefig(OUT / "trikdis.png", dpi=90)
    plt.close(fig)
    rows.append({"klipas": "trikdis_frozen_hold_LT2.mp4", "video": video, "video_s": round(tv, 1), "profilis": "LT2",
                 "failas": csv.name})

    pd.DataFrame(rows).to_csv(OUT / "klipai.csv", index=False)
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
