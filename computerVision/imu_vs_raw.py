"""Ar ginklo šuolis po šūvio tikras? PICO sekiklio (Raw) ir ginklo IMU pasisukimas po šūvio.

  python imu_vs_raw.py <TrackingRecordings_aplankas> [išvestis.csv]

IMU stulpeliai V4 tracking CSV (mūsų interpretacija, patikrinta): HK_IMU_RX/RY/RZ = orientacijos kvaterniono
x, y, z (HK_IMU_RW visada 0, todėl w = sqrt(1 - x² - y² - z²)); HK_IMU_ACC_* = pagreitis m/s².
Patikrinimas: toli nuo šūvių IMU ir Raw pasisukimai per 100 ms koreliuoja 0,96-0,98, mastelis 0,99.
IMU ir sekiklio ašys skiriasi (montavimas, koordinačių sistema), todėl lyginamas tik pasisukimo DYDIS
(kampas tarp pozos prieš šūvį ir po jo), ne kryptis.
Imami tik pavieniai šūviai (kitas šūvis ne anksčiau kaip po 1,3 s).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation as R

from profiles import profile_name

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

GRID_MS = [0, 25, 50, 75, 100, 125, 150, 200, 300, 500, 800]


def load(f: Path):
    df = pd.read_csv(f, sep=";")
    t = df["time (s)"].to_numpy(float)
    q3 = df[["HK_IMU_RX", "HK_IMU_RY", "HK_IMU_RZ"]].to_numpy(float)
    w = np.sqrt(np.clip(1 - (q3 ** 2).sum(1), 0, 1))
    imu = R.from_quat(np.c_[q3, w])
    raw = R.from_euler("YXZ", df[["Raw rot y", "Raw rot x", "Raw rot z"]].to_numpy(float), degrees=True)
    acc = np.linalg.norm(df[["HK_IMU_ACC_X", "HK_IMU_ACC_Y", "HK_IMU_ACC_Z"]].to_numpy(float), axis=1)
    fr = df["firing"].to_numpy()
    on = np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1
    return t, imu, raw, acc, on


def check_quiet(t, imu, raw, on, k=9):
    """IMU vs Raw toli nuo šūvių: 100 ms pasisukimų koreliacija ir mastelis (patikrina interpretaciją)."""
    far = np.ones(len(t), bool)
    for i in on:
        far &= ~((t > t[i] - 0.5) & (t < t[i] + 1.5))
    a_r = np.degrees((raw[k:] * raw[:-k].inv()).magnitude())
    a_i = np.degrees((imu[k:] * imu[:-k].inv()).magnitude())
    m = far[k:] & (a_r > 1)
    if m.sum() < 20:
        return np.nan, np.nan
    return float(np.corrcoef(a_r[m], a_i[m])[0, 1]), float(np.median(a_i[m] / a_r[m]))


def main():
    src = Path(sys.argv[1])
    rows, quiet = [], []
    for f in sorted(src.glob("*_HK416.csv")):
        t, imu, raw, acc, on = load(f)
        prof = profile_name(f.with_name(f.stem + "_summary.txt"))
        quiet.append((prof, *check_quiet(t, imu, raw, on)))
        for n, i in enumerate(on):
            if n + 1 < len(on) and t[on[n + 1]] - t[i] < 1.3:
                continue
            b = np.searchsorted(t, t[i] - 0.03)
            idx = [np.searchsorted(t, t[i] + g / 1000) for g in GRID_MS]
            if idx[-1] >= len(t):
                continue
            a = np.where(acc[i:i + 40] > 20)[0]
            r = {"failas": f.name, "profilis": prof, "smugis_ms": (t[i + a[0]] - t[i]) * 1000 if len(a) else np.nan}
            for g, j in zip(GRID_MS, idx):
                r[f"raw_{g}"] = np.degrees((raw[j] * raw[b].inv()).magnitude())
                r[f"imu_{g}"] = np.degrees((imu[j] * imu[b].inv()).magnitude())
            rows.append(r)
    d = pd.DataFrame(rows)
    print("Patikrinimas toli nuo šūvių (IMU vs Raw, 100 ms pasisukimai):")
    for p, c, s in quiet:
        print(f"  {p:<18} koreliacija {c:.2f}, mastelis {s:.2f}")
    print(f"\nPavienių šūvių: {len(d)}; smūgis (|ACC| > 20 m/s²) po V4 šūvio pradžios: mediana {np.nanmedian(d.smugis_ms):.0f} ms")
    cur = pd.DataFrame({"ms po V4 šūvio": GRID_MS,
                        "Raw pasisukimas °": [round(float(np.median(d[f'raw_{g}'])), 2) for g in GRID_MS],
                        "IMU pasisukimas °": [round(float(np.median(d[f'imu_{g}'])), 2) for g in GRID_MS]})
    print(cur.to_string(index=False))
    if len(sys.argv) > 2:
        d.to_csv(sys.argv[2], index=False)


if __name__ == "__main__":
    main()
