"""Sugeneruoja profiliai_imu.ipynb: tracking profilių palyginimas ir IMU vs sekiklis (bandymas 2, 2026-12-03).

  python make_profiliai_nb.py
  jupyter nbconvert --to notebook --execute --inplace profiliai_imu.ipynb
"""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Shooting Range 1.7.0-beta3: tracking profiliai ir ginklo IMU

**Duomenys:** bandymas 2 (2026-12-03 14:28–14:37), 7 sesijos per `sr-session.ps1`, po vieną įrašą profiliui,
V4 TrackingRecordings (`data/sr_tracking/v170b3_bandymas2`). Ginklas veikė be užsiblokavimų.

**Klausimai:**
1. Kaip profiliai elgiasi judant: kiek ginklas atsilieka ir „prilimpa“ (A, B, C)?
2. Kiek profiliai nuramina ginklą ramybėje ir po šūvio (C, D)?
3. Ar ginklo šuolis po šūvio tikras, ar sekiklio klaida (E: ginklo IMU prieš PICO sekiklį)?

**Sąvokos:** *Raw* = PICO sekiklio poza be apdorojimo; *Shown* = poza, kurią žaidimas rodo po visų profilio etapų;
*mirties zona* (`Steady Aim.deadZoneAngle`) = kampo pokyčiai, mažesni už ją, nerodomi.

**Apribojimai:** vienas įrašas profiliui, nevienodos trukmės (LT2 judesio tik ~6 s, B4 4 šūviai).
Kryptis aiški, bet skaičiai nepatvirtinti pakartojimais.
""")

code("""
%matplotlib inline
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation as R
from profiles import analyze_file, profile_name, wrap

SRC = Path("../ShootingRange/data/sr_tracking/v170b3_bandymas2")

# Spalvos: dataviz paletės kategorinės vietos fiksuota tvarka (tas pats objektas = ta pati spalva visur)
C = {"raw": "#257de0", "shown": "#f47230", "imu": "#00b894"}
PROF = ["HK416 Static", "HK416 B4 DZ 2", "HK416 B5 Drift 3", "LT1 DZ 1.0", "LT2 DZ 0.5", "HK416_1stTest"]
PCOL = dict(zip(PROF, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
SHORT = {"HK416 Static": "Static", "HK416 B4 DZ 2": "B4", "HK416 B5 Drift 3": "B5", "LT1 DZ 1.0": "LT1",
         "LT2 DZ 0.5": "LT2", "HK416_1stTest": "1stTest", "Raw": "Raw"}
DZ = {"HK416 Static": 3.0, "HK416 B4 DZ 2": 2.0, "HK416 B5 Drift 3": 2.0, "LT1 DZ 1.0": 1.0, "LT2 DZ 0.5": 0.5}
INK, INK2, REF = "#191919", "#666666", "#9c9c9c"
plt.rcParams.update({
    "figure.dpi": 110, "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": "#bbbbbb",
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 2, "legend.frameon": False, "axes.axisbelow": True,
})

def load(f):
    df = pd.read_csv(f, sep=";")
    t = df["time (s)"].to_numpy(float)
    eul = lambda s: df[[f"{s} rot y", f"{s} rot x", f"{s} rot z"]].to_numpy(float)
    raw, shown = R.from_euler("YXZ", eul("Raw"), degrees=True), R.from_euler("YXZ", eul("Shown"), degrees=True)
    q3 = df[["HK_IMU_RX", "HK_IMU_RY", "HK_IMU_RZ"]].to_numpy(float)
    imu = R.from_quat(np.c_[q3, np.sqrt(np.clip(1 - (q3 ** 2).sum(1), 0, 1))])     # HK_IMU_RW visada 0
    acc = np.linalg.norm(df[["HK_IMU_ACC_X", "HK_IMU_ACC_Y", "HK_IMU_ACC_Z"]].to_numpy(float), axis=1)
    fr = df["firing"].to_numpy()
    on = np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1
    dt = np.diff(t, prepend=t[0] - 1 / 90); dt[dt <= 0] = 1 / 90
    er = df[["Raw rot x", "Raw rot y", "Raw rot z"]].to_numpy(float)
    es = df[["Shown rot x", "Shown rot y", "Shown rot z"]].to_numpy(float)
    d_raw = np.linalg.norm(wrap(np.diff(er, axis=0, prepend=er[:1])), axis=1)
    d_sh = np.linalg.norm(wrap(np.diff(es, axis=0, prepend=es[:1])), axis=1)
    speed = pd.Series(d_raw / dt).rolling(5, center=True, min_periods=1).median().to_numpy()
    near = np.zeros(len(t), bool)
    for i in on:
        near |= (t >= t[i] - 0.6) & (t <= t[i] + 0.6)
    return dict(name=profile_name(f.with_name(f.stem + "_summary.txt")), t=t, df=df, raw=raw, shown=shown, imu=imu,
                acc=acc, on=on, speed=speed, near=near, d_sh=d_sh,
                dev=np.linalg.norm(wrap(es - er), axis=1),                      # tas pats kaip profiles.py
                yaw_r=np.degrees(np.unwrap(np.radians(er[:, 1]))), yaw_s=np.degrees(np.unwrap(np.radians(es[:, 1]))),
                pr=df[["Raw pos x", "Raw pos y", "Raw pos z"]].to_numpy(float),
                ps=df[["Shown pos x", "Shown pos y", "Shown pos z"]].to_numpy(float))

REC = {r["name"]: r for r in (load(f) for f in sorted(SRC.glob("*_HK416.csv")))}
summ = pd.DataFrame([analyze_file(f) for f in sorted(SRC.glob("*_HK416.csv"))]).set_index("profilis")
cols = ["trukme_s", "shuviai", "ramybe_s", "judesys_s", "judesio_greitis_dps", "letas_judesys_s",
        "drebejimas_ramybeje_deg", "nuokrypis_15_40_deg", "stovi_15_40_proc", "atatranka_shown_deg", "atatranka_shown_mm"]
summ.loc[["Raw"] + PROF, cols]
""")

md("""
## A. „Prilipimas“ lėtai vedant taikiklį

Kiekvienam profiliui parinktas 4 s langas su daugiausia lėto judesio (15–40 °/s). Mėlyna = kur ginklas iš tikrųjų
(Raw, posūkis kairė–dešinė), oranžinė = ką rodo žaidimas (Shown). **Pilki stulpeliai** = kadrai, kai ranka juda, o rodomas
ginklas stovi vietoje. Kuo daugiau pilkos ir kuo toliau oranžinė nuo mėlynos, tuo labiau ginklas „prilimpa“ ir atsilieka.

Pastaba: LT2 lange matomas staigus abiejų linijų laiptelis: tai sekiklio trūkis (Raw irgi šokteli), ne profilio savybė.
LT2 judesio įrašyta mažai (~6 s), todėl jo vaizdas mažiau patikimas nei kitų.
""")

code("""
def best_window(r, win_s=4.0):
    slow = (r["speed"] >= 15) & (r["speed"] < 40) & ~r["near"]
    n = int(win_s * 90)
    s = np.convolve(slow.astype(float), np.ones(n), "valid")
    i0 = int(np.argmax(s))
    return slice(i0, min(i0 + n, len(r["t"])))

fig, axes = plt.subplots(2, 3, figsize=(13, 6.2), sharex=True)
for ax, p in zip(axes.flat, PROF):
    r = REC[p]; w = best_window(r)
    t = r["t"][w] - r["t"][w][0]
    y0 = r["yaw_r"][w][0]
    stuck = (r["d_sh"][w] < 0.01) & (r["speed"][w] > 15) & ~r["near"][w]
    ax.fill_between(t, 0, 1, where=stuck, step="mid", color="#d9d9d9", transform=ax.get_xaxis_transform(), lw=0)
    ax.plot(t, r["yaw_r"][w] - y0, color=C["raw"], label="Raw (tikra)")
    ax.plot(t, r["yaw_s"][w] - y0, color=C["shown"], label="Shown (rodoma)")
    dz = f", mirties zona {DZ[p]:g}°" if p in DZ else ""
    ax.set_title(f"{SHORT[p]}{dz}" + chr(10) + f"stovi {100 * stuck.mean():.0f} % lango", fontsize=11)
for ax in axes[:, 0]: ax.set_ylabel("posūkis, °")
for ax in axes[1]: ax.set_xlabel("s")
axes[0, 0].legend(loc="upper left")
fig.suptitle("Lėtas vedimas: tikra ginklo kryptis prieš rodomą", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
""")

md("""
## B. Atsilikimas priklauso nuo judesio greičio

Atsilikimas (kampas tarp Shown ir Raw) didėja, kai judama greičiau, todėl profilius galima lyginti tik **tame pačiame
greičio intervale**. Kiekvienas taškas yra mediana kadrų, kurių greitis tame intervale (rodomi intervalai su ≥ 30 kadrų).
Kuo žemiau linija, tuo mažiau ginklas atsilieka.
""")

code("""
edges = np.array([15, 25, 40, 60, 80, 120, 200])
mid = (edges[:-1] + edges[1:]) / 2
fig, ax = plt.subplots(figsize=(9, 4.6))
rows = []
for p in PROF:
    r = REC[p]; y = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (r["speed"] >= a) & (r["speed"] < b) & ~r["near"]
        y.append(np.median(r["dev"][m]) if m.sum() >= 30 else np.nan)
    y = np.array(y); rows.append([SHORT[p]] + list(np.round(y, 2)))
    ax.plot(mid, y, color=PCOL[p], marker="o", ms=6, mec="white", mew=1.5, label=SHORT[p])
    k = np.where(~np.isnan(y))[0][-1]
    ax.annotate(SHORT[p], (mid[k], y[k]), xytext=(6, 0), textcoords="offset points", va="center", color=INK, fontsize=9)
ax.set_xlabel("judesio greitis (Raw), °/s"); ax.set_ylabel("atsilikimas: Shown – Raw, °")
ax.set_title("Atsilikimas pagal judesio greitį"); ax.set_xlim(10, 175); ax.set_ylim(bottom=0)
ax.legend(ncol=6, loc="upper left", bbox_to_anchor=(0, -0.15))
fig.tight_layout()
pd.DataFrame(rows, columns=["profilis"] + [f"{a}-{b} °/s" for a, b in zip(edges[:-1], edges[1:])]).set_index("profilis")
""")

md("""
## C. Mirties zonos dydis: kompromisas tarp ramybės ir sekimo

Steady Aim profiliai išrikiuoti pagal mirties zoną (3 → 2 → 1 → 0,5°). Kairėje ir viduryje: lėtas vedimas (15–40 °/s).
Dešinėje: drebėjimas ramybėje; pilka brūkšninė linija = Raw (be filtro). Norim profilio, kuris visuose trijuose
grafikuose būtų žemai.
""")

code("""
sa = [p for p in PROF if p in DZ]
x = np.array([DZ[p] for p in sa])
panels = [("nuokrypis_15_40_deg", "Atsilikimas lėtai judant", "°"),
          ("stovi_15_40_proc", "Kiek laiko ginklas „prilimpa“", "% kadrų"),
          ("drebejimas_ramybeje_deg", "Drebėjimas ramybėje", "° per kadrą (RMS)")]
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for ax, (col, title, unit) in zip(axes, panels):
    y = summ.loc[sa, col].to_numpy(float)
    ax.scatter(x, y, s=64, color=C["raw"], edgecolor="white", linewidth=1.5, zorder=2)
    seen = {}
    for xi, yi, p in zip(x, y, sa):
        k = seen.get(xi, 0); seen[xi] = k + 1
        ax.annotate(SHORT[p], (xi, yi), xytext=(8, 6 if k == 0 else -12), textcoords="offset points", fontsize=9, color=INK)
    if col == "drebejimas_ramybeje_deg":
        ref = summ.loc["Raw", col]
        ax.axhline(ref, color=REF, ls="--", lw=1.5)
        ax.annotate("Raw (be filtro)", (3.05, ref), xytext=(0, 4), textcoords="offset points", ha="right", color=INK2, fontsize=9)
        hi = int(np.argmax(y))
        if y[hi] > 2 * np.median(y):
            ax.annotate("ramybės fazėje buvo judesio", (x[hi], y[hi]), xytext=(-10, 0), textcoords="offset points", ha="right", va="center", fontsize=8, color=INK2)
    ax.set_title(title); ax.set_xlabel("mirties zona, °"); ax.set_ylabel(unit)
    ax.set_xticks([0.5, 1, 2, 3]); ax.set_xlim(0.2, 3.3); ax.set_ylim(bottom=0)
fig.tight_layout()
summ.loc[sa, [c for c, _, _ in panels] + ["letas_judesys_s"]].assign(mirties_zona=x)
""")

md("""
## D. Atatranka: kaip profiliai slopina šuolį po šūvio

Visi šūviai sulygiuoti pagal šūvio pradžią žaidime (0 ms). Linija = mediana, juosta = 25–75 % šūvių. Viršuje
pasisukimas, apačioje padėtis, abu nuo pozos 30 ms prieš šūvį. Mėlyna = ginklas iš tikrųjų (Raw), oranžinė = rodomas (Shown).
Raw profilyje abi linijos sutampa (filtro nėra).
""")

code("""
G = np.arange(-0.1, 0.6, 0.01)
def aligned(r):
    A = {"rr": [], "rs": [], "pr": [], "ps": []}
    t = r["t"]
    for i in r["on"]:
        b = np.searchsorted(t, t[i] - 0.03)
        w = np.where((t >= t[i] - 0.12) & (t <= t[i] + 0.62))[0]
        if len(w) < 20: continue
        tt = t[w] - t[i]
        A["rr"].append(np.interp(G, tt, np.degrees((r["raw"][w] * r["raw"][b].inv()).magnitude())))
        A["rs"].append(np.interp(G, tt, np.degrees((r["shown"][w] * r["shown"][b].inv()).magnitude())))
        A["pr"].append(np.interp(G, tt, np.linalg.norm(r["pr"][w] - r["pr"][b], axis=1) * 1000))
        A["ps"].append(np.interp(G, tt, np.linalg.norm(r["ps"][w] - r["ps"][b], axis=1) * 1000))
    return {k: np.array(v) for k, v in A.items()}

show = ["Raw", "HK416_1stTest", "HK416 Static", "LT1 DZ 1.0", "LT2 DZ 0.5"]
fig, axes = plt.subplots(2, len(show), figsize=(14, 5.6), sharex=True, sharey="row")
for j, p in enumerate(show):
    A = aligned(REC[p])
    for row, (kr, ks, unit) in enumerate([("rr", "rs", "pasisukimas, °"), ("pr", "ps", "padėtis, mm")]):
        ax = axes[row, j]
        for k, col, lab in ((kr, C["raw"], "Raw (tikra)"), (ks, C["shown"], "Shown (rodoma)")):
            q = np.percentile(A[k], [25, 50, 75], axis=0)
            ax.fill_between(G * 1000, q[0], q[2], color=col, alpha=0.18, lw=0)
            ax.plot(G * 1000, q[1], color=col, label=lab)
        ax.axvline(0, color=REF, lw=1, ls=":")
        if j == 0: ax.set_ylabel(unit)
        if row == 1: ax.set_xlabel("ms po šūvio")
    axes[0, j].set_title(f"{SHORT[p]} ({len(A['rr'])} šūv.)")
axes[0, 0].legend(loc="upper left")
fig.suptitle("Šuolis po šūvio: tikras prieš rodomą", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
""")

md("""
## E. Ar šuolis tikras? Ginklo IMU prieš PICO sekiklį

Ginklas turi savo IMU, ir tracking CSV jo orientaciją įrašo kiekviename kadre (`HK_IMU_RX/RY/RZ`: kvaternionas be `w`,
nes `HK_IMU_RW` visada 0). IMU ir sekiklio ašys skiriasi, todėl lyginamas tik **pasisukimo dydis**.

**E1. Ar IMU galima pasitikėti?** Toli nuo šūvių (−0,5…+1,5 s nuo bet kurio šūvio) kas 100 ms lyginami pasisukimai.
Jei taškai ant įstrižainės, IMU ir sekiklis mato tą patį judesį.
""")

code("""
xs, ys = [], []
for p, r in REC.items():
    t = r["t"]; far = np.ones(len(t), bool)
    for i in r["on"]: far &= ~((t > t[i] - 0.5) & (t < t[i] + 1.5))
    k = 9
    a_r = np.degrees((r["raw"][k:] * r["raw"][:-k].inv()).magnitude())
    a_i = np.degrees((r["imu"][k:] * r["imu"][:-k].inv()).magnitude())
    m = far[k:]; idx = np.where(m)[0][::k]
    xs.append(a_r[idx]); ys.append(a_i[idx])
xs, ys = np.concatenate(xs), np.concatenate(ys)
fig, ax = plt.subplots(figsize=(5.2, 5))
ax.scatter(xs, ys, s=10, color=C["imu"], alpha=0.35, lw=0)
lim = np.percentile(np.r_[xs, ys], 99.5)
ax.plot([0, lim], [0, lim], color=REF, ls="--", lw=1.5)
ax.set_xlim(0, lim); ax.set_ylim(0, lim)
ax.set_xlabel("sekiklis (Raw): pasisukimas per 100 ms, °"); ax.set_ylabel("ginklo IMU: pasisukimas per 100 ms, °")
c = np.corrcoef(xs, ys)[0, 1]
ax.set_title(f"Toli nuo šūvių: koreliacija {c:.2f}")
fig.tight_layout()
""")

md("""
**E2. Kas vyksta po šūvio.** Pavieniai šūviai (kitas ne anksčiau kaip po 1,3 s), sulygiuoti pagal šūvio pradžią žaidime.
Viršuje: pasisukimo dydis nuo pozos prieš šūvį (mediana ir 25–75 % juosta). Apačioje: ginklo pagreitis (replikos smūgis).
Brūkšninė linija = smūgio akimirka (mediana).
""")

code("""
G2 = np.arange(-0.05, 0.8, 0.005)
Sr, Si, Sa, shock = [], [], [], []
for r in REC.values():
    t = r["t"]
    for n, i in enumerate(r["on"]):
        if n + 1 < len(r["on"]) and t[r["on"][n + 1]] - t[i] < 1.3: continue
        b = np.searchsorted(t, t[i] - 0.03)
        w = np.where((t >= t[i] - 0.06) & (t <= t[i] + 0.81))[0]
        if len(w) < 40 or t[w[-1]] - t[i] < 0.8: continue
        tt = t[w] - t[i]
        Sr.append(np.interp(G2, tt, np.degrees((r["raw"][w] * r["raw"][b].inv()).magnitude())))
        Si.append(np.interp(G2, tt, np.degrees((r["imu"][w] * r["imu"][b].inv()).magnitude())))
        Sa.append(np.interp(G2, tt, r["acc"][w]))
        a = np.where(r["acc"][i:i + 40] > 20)[0]
        if len(a): shock.append((t[i + a[0]] - t[i]) * 1000)
Sr, Si, Sa = map(np.array, (Sr, Si, Sa)); t_sh = np.median(shock)

fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
for S, col, lab in ((Sr, C["raw"], "PICO sekiklis (Raw)"), (Si, C["imu"], "ginklo IMU")):
    q = np.percentile(S, [25, 50, 75], axis=0)
    a1.fill_between(G2 * 1000, q[0], q[2], color=col, alpha=0.18, lw=0)
    a1.plot(G2 * 1000, q[1], color=col, label=lab)
    a1.annotate(lab, (800, q[1][-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
q = np.percentile(Sa, [25, 50, 75], axis=0)
a2.fill_between(G2 * 1000, q[0], q[2], color=REF, alpha=0.25, lw=0)
a2.plot(G2 * 1000, q[1], color=INK2)
for ax in (a1, a2): ax.axvline(t_sh, color=REF, ls="--", lw=1.5)
a1.annotate(f"smūgis ~{t_sh:.0f} ms", (t_sh, a1.get_ylim()[1]), xytext=(4, -14), textcoords="offset points", color=INK2, fontsize=9)
a1.set_ylabel("pasisukimas nuo pozos prieš šūvį, °"); a1.set_title(f"Po šūvio: sekiklis prieš ginklo IMU ({len(Sr)} pavieniai šūviai)")
a1.set_xlim(-50, 870)
a2.set_ylabel("|pagreitis|, m/s²"); a2.set_xlabel("ms po šūvio pradžios žaidime")
fig.tight_layout()
pts = [0, 50, 75, 100, 125, 150, 200, 300, 500, 800]
pd.DataFrame({"ms": pts,
              "Raw °": [round(float(np.median(Sr[:, np.argmin(abs(G2 * 1000 - p))])), 2) for p in pts],
              "IMU °": [round(float(np.median(Si[:, np.argmin(abs(G2 * 1000 - p))])), 2) for p in pts]}).set_index("ms").T
""")

md("""
**E3. Vienas šūvis iš arti** (Raw profilis, be filtro): sekiklis, IMU ir rodoma poza sutampa iki smūgio; smūgio akimirką
sekiklis ir IMU šokteli tiek pat, o po to IMU nuvažiuoja toliau ir nebegrįžta.
""")

code("""
r = REC["Raw"]; t = r["t"]
cand = [i for n, i in enumerate(r["on"]) if n + 1 == len(r["on"]) or t[r["on"][n + 1]] - t[i] > 1.3]
i = cand[len(cand) // 2]
b = np.searchsorted(t, t[i] - 0.03)
w = np.where((t >= t[i] - 0.1) & (t <= t[i] + 0.6))[0]; tt = (t[w] - t[i]) * 1000
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
a1.plot(tt, np.degrees((r["raw"][w] * r["raw"][b].inv()).magnitude()), color=C["raw"], marker="o", ms=3, label="PICO sekiklis (Raw)")
a1.plot(tt, np.degrees((r["imu"][w] * r["imu"][b].inv()).magnitude()), color=C["imu"], marker="o", ms=3, label="ginklo IMU")
a1.set_ylabel("pasisukimas, °"); a1.legend(loc="upper left"); a1.set_title(f"Vienas pavienis šūvis (Raw profilis, t = {t[i]:.1f} s)")
a2.plot(tt, r["acc"][w], color=INK2); a2.set_ylabel("|pagreitis|, m/s²"); a2.set_xlabel("ms po šūvio pradžios žaidime")
for ax in (a1, a2): ax.axvline(0, color=REF, lw=1, ls=":")
fig.tight_layout()
""")

md("""
## Išvados

- **Profiliai (A–C).** Mažinant mirties zoną 3 → 2 → 1 → 0,5°, ginklas lėtai judant atsilieka vis mažiau ir rečiau
  „prilimpa“, o ramybėje lieka keliskart ramesnis nei Raw. LT2 (0,5°) kol kas geriausias kompromisas, bet jo judesio įraše
  tik ~6 s: reikia pakartojimų (tyrimo 5 skyrius, bandymas 3).
- **Atatranka (D).** Visi Steady Aim profiliai slopina ir pasisukimą, ir padėties šuolį po šūvio; 1stTest padėties beveik
  neslopina.
- **IMU (E).** Toli nuo šūvių ginklo IMU ir sekiklis mato tą patį judesį, taigi duomenys teisingi. Smūgio akimirką (~100 ms po
  šūvio pradžios žaidime) abu jutikliai rodo tą patį šuolį (~3,5°): **šuolis tikras, ne sekiklio klaida**, todėl jį turi
  slopinti žaidimo filtras. Po smūgio IMU orientacija „nuvažiuoja“ (~8°) ir nebegrįžta, todėl vėlesnės fazės IMU patvirtinti
  negali. Kūrėjui: `HK_IMU_*` laukų prasmė, `RW`, giroskopo diapazonas (tyrimo 9 skyrius, 6 klausimas).
""")

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).with_name("profiliai_imu.ipynb")
nbf.write(nb, out)
print(f"Įrašyta: {out}")
