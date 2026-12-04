"""V4 tracking profilių palyginimas iš TrackingRecordings (*_HK416.csv + *_summary.txt).

  python profiles.py <aplankas_su_TrackingRecordings> [<isvesties_aplankas>]
  pvz.: python profiles.py ../ShootingRange/data/sr_tracking out/profiliai

Kiekvienam įrašui (raundui) profilis nuskaitomas iš _summary.txt ("Profile: {...}").
Fazės nustatomos automatiškai pagal Raw kampinį greitį:
  ramybė  = Raw < 5 °/s bent 0,5 s ir ne arčiau kaip 0,6 s nuo šūvio
  judesys = Raw 15–200 °/s, ne arčiau kaip 0,6 s nuo šūvio
Metrikos (Shown = ką mato žaidėjas, Raw = PICO sekiklis):
  drebejimas_ramybeje_deg   Shown kampo pokytis tarp kadrų ramybėje, RMS (°)  [mažiau = stabiliau]
  raw_drebejimas_deg        tas pats Raw (sekiklio triukšmas, atskaitai)
  velinimas_judant_ms       kiek Shown atsilieka nuo Raw judant (kryžminė koreliacija, posūkio greitis)
  nuokrypis_judant_deg      |Shown − Raw| judant, mediana (°)
  stovi_judant_proc         % judesio kadrų, kai Shown nejuda (< 0,01°/kadrą): mirties zonos „prilipimas“
  atatranka_shown_deg       Shown kampo šuolis per 300 ms po šūvio, mediana (°)
  atatranka_raw_deg         tas pats Raw
  atatranka_shown_mm        Shown padėties šuolis per 300 ms po šūvio, mediana (mm)
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def wrap(d):
    return (d + 180.0) % 360.0 - 180.0


def profile_name(summary: Path) -> str:
    if not summary.exists():
        return "?"
    m = re.search(r"Profile:\s*(\{.*\})", summary.read_text(encoding="utf-8", errors="ignore"))
    try:
        return json.loads(m.group(1))["name"] if m else "?"
    except Exception:
        return "?"


def rot(df, stage):
    return np.stack([df[f"{stage} rot {a}"].to_numpy(float) for a in "xyz"], 1)


def pos(df, stage):
    return np.stack([df[f"{stage} pos {a}"].to_numpy(float) for a in "xyz"], 1)


def runs(mask, min_len):
    """Ištisinės True atkarpos ne trumpesnės nei min_len (kadrais)."""
    out, start = np.zeros_like(mask), None
    for i, m in enumerate(np.r_[mask, False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            if i - start >= min_len:
                out[start:i] = True
            start = None
    return out


def analyze_file(csv: Path) -> dict:
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    dur = t[-1] - t[0]
    res = {"failas": csv.name, "profilis": profile_name(csv.with_name(csv.stem + "_summary.txt")),
           "trukme_s": round(dur, 1), "kadrai": len(df)}
    if len(df) < 200:
        return res
    raw, shown = rot(df, "Raw"), rot(df, "Shown")
    dt = np.diff(t, prepend=t[0] - 1 / 75)
    dt[dt <= 0] = 1 / 75
    d_raw = np.linalg.norm(wrap(np.diff(raw, axis=0, prepend=raw[:1])), axis=1)
    d_sh = np.linalg.norm(wrap(np.diff(shown, axis=0, prepend=shown[:1])), axis=1)
    speed = d_raw / dt                                  # °/s
    speed_s = pd.Series(speed).rolling(5, center=True, min_periods=1).median().to_numpy()

    fr = df["firing"].to_numpy()
    on = np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1
    near_shot = np.zeros(len(df), bool)
    for i in on:
        near_shot |= (t >= t[i] - 0.6) & (t <= t[i] + 0.6)
    fps = len(df) / dur
    rest = runs((speed_s < 5) & ~near_shot, int(0.5 * fps))
    move = (speed_s > 15) & (speed_s < 200) & ~near_shot
    res.update({"shuviai": len(on), "ramybe_s": round(rest.sum() / fps, 1), "judesys_s": round(move.sum() / fps, 1)})

    if rest.sum() > 10:
        res["drebejimas_ramybeje_deg"] = round(float(np.sqrt(np.mean(d_sh[rest] ** 2))), 4)
        res["raw_drebejimas_deg"] = round(float(np.sqrt(np.mean(d_raw[rest] ** 2))), 4)
    if move.sum() > 20:
        dev = np.linalg.norm(wrap(shown - raw), axis=1)
        res["nuokrypis_judant_deg"] = round(float(np.median(dev[move])), 2)
        res["stovi_judant_proc"] = round(100 * float(np.mean(d_sh[move] < 0.01)), 1)
        res["judesio_greitis_dps"] = round(float(np.median(speed_s[move])))
        # palyginama tik vienodo greičio judesyje (nuokrypis auga su greičiu): lėtas vedimas 15-40 °/s
        slow = (speed_s >= 15) & (speed_s < 40) & ~near_shot
        res["letas_judesys_s"] = round(slow.sum() / fps, 1)
        if slow.sum() > 30:
            res["nuokrypis_15_40_deg"] = round(float(np.median(dev[slow])), 2)
            res["stovi_15_40_proc"] = round(100 * float(np.mean(d_sh[slow] < 0.01)), 1)
        # vėlinimas: posūkio (rot y) greičio kryžminė koreliacija tolygiame 5 ms tinkle, tik judesio atkarpose
        g = np.arange(t[0], t[-1], 0.005)
        yr = np.interp(g, t, np.unwrap(np.radians(raw[:, 1])))
        ys = np.interp(g, t, np.unwrap(np.radians(shown[:, 1])))
        vr, vs = np.gradient(yr), np.gradient(ys)
        mg = np.interp(g, t, move.astype(float)) > 0.5
        vr, vs = np.where(mg, vr, 0), np.where(mg, vs, 0)
        lags = np.arange(0, 101)                         # 0..500 ms
        cc = [np.dot(vr[: len(vr) - k], vs[k:]) for k in lags]
        res["velinimas_judant_ms"] = int(lags[int(np.argmax(cc))] * 5)

    if len(on):
        pr, ps = pos(df, "Raw"), pos(df, "Shown")
        jr, js, jp = [], [], []
        for i in on:
            b = np.searchsorted(t, t[i] - 0.03)
            w = (t >= t[i]) & (t <= t[i] + 0.3)
            jr.append(np.linalg.norm(wrap(raw[w] - raw[b]), axis=1).max())
            js.append(np.linalg.norm(wrap(shown[w] - shown[b]), axis=1).max())
            jp.append(np.linalg.norm(ps[w] - ps[b], axis=1).max() * 1000)
        res.update({"atatranka_raw_deg": round(float(np.median(jr)), 2),
                    "atatranka_shown_deg": round(float(np.median(js)), 2),
                    "atatranka_shown_mm": round(float(np.median(jp)), 1)})
    return res


COLS = ["profilis", "failas", "trukme_s", "shuviai", "ramybe_s", "judesys_s",
        "drebejimas_ramybeje_deg", "raw_drebejimas_deg", "velinimas_judant_ms", "nuokrypis_judant_deg",
        "stovi_judant_proc", "judesio_greitis_dps", "letas_judesys_s", "nuokrypis_15_40_deg", "stovi_15_40_proc",
        "atatranka_raw_deg", "atatranka_shown_deg", "atatranka_shown_mm"]


def main():
    src = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "out" / "profiliai"
    out.mkdir(parents=True, exist_ok=True)
    rows = [analyze_file(p) for p in sorted(src.glob("*_HK416.csv"))]
    df = pd.DataFrame(rows).reindex(columns=COLS)
    df.to_csv(out / "profiliai_irasai.csv", index=False)
    # profilio suvestinė: tik įrašai, kurie turi bent ramybės arba judesio duomenų
    num = [c for c in COLS[2:]]
    summ = df.groupby("profilis")[num].median(numeric_only=True).round(3)
    summ.insert(0, "irasu", df.groupby("profilis").size())
    summ.to_csv(out / "profiliai_suvestine.csv")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df.to_string(index=False))
        print("\nSuvestinė (medianos per profilį):")
        print(summ.to_string())
    print(f"\nĮrašyta: {out}")


if __name__ == "__main__":
    main()
