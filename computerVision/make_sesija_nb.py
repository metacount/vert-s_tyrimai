"""Sugeneruoja computerVision/sesija.ipynb ir jį įvykdo.
Paleisti iš computerVision aplanko:  ..\\.venv\\Scripts\\python.exe make_sesija_nb.py"""
import subprocess
import sys
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# Shooting Range V4: vienos sesijos sujungimas (vaizdas + ginklas + V4 tracking)

Šis notebook'as parodo, kaip keturi skirtingi šaltiniai sujungiami į **vieną laiko ašį** ir ką iš to galima išmatuoti.

| # | Šaltinis | Failas | Laikrodis | Kaip pririšamas prie UTC |
|---|---|---|---|---|
| 1 | Ginklo tinklo paketai | `data/gun/<bandymas>/gun_events.csv` | VM (pktmon) | tiesiogiai |
| 2 | VM vaizdas (V4 langas) | `data/gun/<bandymas>/video_vm.mp4` | VM (ffmpeg gdigrab) | pirmo kadro laikas iš `ffmpeg_vm.log` |
| 3 | V4 tracking (žaidimo vidus) | `data/sr_tracking/*_HK416.csv` | Unity laikas | V4 šūviai ↔ **žybsniai VM vaizde** (OpenCV) |
| 4 | Akinių vaizdas (PICO įrašas) | `data/video/akiniai/*.mp4` | akinių | V4 šūviai ↔ **žybsniai akinių vaizde** (OpenCV) |

```
ginklo paketai ──(VM laikrodis)──┐
VM vaizdas ─────(VM laikrodis)───┼──► viena UTC laiko ašis
V4 tracking ──(žybsniai VM'e)────┤
akinių vaizdas ─(žybsniai)───────┘
```

Logika yra `analyze.py` (`build_session`), kadrų signalai `signals.py`. Šis notebook'as juos tik iškviečia ir parodo.

**Kaip naudoti:** pakeiskite `BANDYMAS` ir *Run → Run All Cells*. Pirmą kartą kadrų signalai skaičiuojami ~1–2 min."""))

C.append(code('BANDYMAS = "20261202-151919"     # aplankas data/gun/ viduje'))

C.append(md("## 1. Sujungimas"))
C.append(code(r'''import sys
from pathlib import Path
import numpy as np
import pandas as pd
import cv2
import matplotlib.pyplot as plt
from IPython.display import Markdown, display

sys.path.insert(0, str(Path(".").resolve()))
import analyze as A

S = A.build_session(BANDYMAS, verbose=False)
%matplotlib inline
sec =lambda utc_ms: (np.asarray(utc_ms) - S.cap0) / 1000      # s nuo ginklo įrašo pradžios

COL = {"v4": "#257de0", "pkt": "#f47230", "vm": "#00b894", "hmd": "#f2a600"}
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
def style(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)

display(Markdown(S.summary_md))'''))

C.append(md("""## 2. Ką „mato“ OpenCV: žybsnis kadre

Kiekvienas kadras sumažinamas iki 160 px pločio ir padalijamas į 4×4 langelius. Kiekviename langelyje skaičiuojamas **„šiltumas“** `max(0, (R+G)/2 − B)`: šūvio žybsnis geltonas, todėl šiltumas staigiai pakyla vienam kadrui.
Langeliai reikalingi todėl, kad VM vaizde didelę dalį dengia V4 Settings langas: žybsnis matomas tik kai kuriuose langeliuose.

Žemiau: kadrai prieš žybsnį, žybsnio kadras ir po jo, VM ir akiniuose, prie to paties V4 šūvio."""))
C.append(code(r'''# Pirmas V4 šūvis, kurio žybsnis matomas ir VM, ir akiniuose
def matched(fl, tol):
    d = A.nearest(fl.utc_ms.to_numpy(), S.fire_utc); return fl[np.abs(d) <= tol]
vmm, hmm = matched(S.vmf, 20), matched(S.hmf, 40)
pair = next((v, h) for v in vmm.itertuples() for h in hmm.itertuples() if abs(v.utc_ms - h.utc_ms) < 40)
v, h = pair
print(f"Šūvis {sec(v.utc_ms):.2f} s: VM kadras {v.frame}, akinių kadras {h.frame}")

def grab(path, frame):
    cap = cv2.VideoCapture(str(path)); cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ok, img = cap.read(); cap.release(); return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

def warm_map(img):
    f = img.astype(np.float32); return np.maximum(0, (f[..., 0] + f[..., 1]) / 2 - f[..., 2])

fig, ax = plt.subplots(2, 4, figsize=(16, 7))
for r, (path, fr, nm, step) in enumerate(((S.vm_video, v.frame, "VM", 2), (S.hmd_path, h.frame, "Akiniai", 1))):
    for c, k in enumerate((-step, 0, step)):
        img = grab(path, fr + k)
        ax[r, c].imshow(img); ax[r, c].set_title(f"{nm}: kadras {fr + k}" + ("  ← žybsnis" if k == 0 else ""), fontsize=9)
        H, W = img.shape[:2]
        for i in range(1, 4):
            ax[r, c].axhline(i * H / 4, color="w", lw=0.5, alpha=0.6); ax[r, c].axvline(i * W / 4, color="w", lw=0.5, alpha=0.6)
        ax[r, c].axis("off")
    diff = warm_map(grab(path, fr)) - warm_map(grab(path, fr - step))
    ax[r, 3].imshow(np.clip(diff, 0, None), cmap="magma"); ax[r, 3].set_title(f"{nm}: šiltumo prieaugis žybsnio kadre", fontsize=9); ax[r, 3].axis("off")
plt.tight_layout(); plt.show()'''))

C.append(md("""## 3. Signalai vienoje serijoje

Viršuje: įvykiai (V4 šūvis iš tracking, ginklo „shot“ paketas). Apačioje: didžiausias šiltumo šuolis tarp 16 langelių, VM ir akiniuose.
Matyti, kad **žybsnis sutampa su V4 šūviu, o ginklo paketas ateina vėliau** (pirmam serijos šūviui ~200 ms)."""))
C.append(code(r'''def jump(sig):
    c = sig[[f"warm_c{i:02d}" for i in range(16)]].to_numpy()
    fps = 1000 / np.median(np.diff(sig.t_ms)); win = max(3, int(fps * A.FLASH_WIN_S) | 1)
    return (c - pd.DataFrame(c).rolling(win, center=True, min_periods=1).median().to_numpy()).max(axis=1)

t_vm, j_vm = sec(S.vm0 + S.vm.t_ms), jump(S.vm)
t_h, j_h = sec(S.h0_aligned + S.hmd.t_ms), jump(S.hmd)
fire_s, shot_s = sec(S.fire_utc), sec(S.shots)

x0 = fire_s[np.searchsorted(fire_s, sec(v.utc_ms)) - 1] - 0.3; x1 = x0 + 1.2
fig, ax = plt.subplots(3, 1, figsize=(13, 6), sharex=True, gridspec_kw={"height_ratios": [1, 2, 2]})
ax[0].eventplot([fire_s, shot_s], lineoffsets=[2, 1], linelengths=0.7, colors=[COL["v4"], COL["pkt"]])
ax[0].set_yticks([2, 1], ["V4 šūvis", "Ginklo paketas"], fontsize=9)
for a, t, j, col, nm in ((ax[1], t_vm, j_vm, COL["vm"], "VM"), (ax[2], t_h, j_h, COL["hmd"], "Akiniai")):
    m = (t >= x0) & (t <= x1)
    a.plot(t[m], j[m], color=col, lw=1.2, marker="o", ms=3)
    a.axhline(A.FLASH_THR["vm" if nm == "VM" else "hmd"], color=MUTED, lw=0.8, ls=":")
    a.set_ylabel(f"{nm}\nšiltumo šuolis", fontsize=9)
    for f in fire_s[(fire_s >= x0) & (fire_s <= x1)]: a.axvline(f, color=COL["v4"], lw=0.8, alpha=0.5)
for a in ax: style(a)
ax[0].set_xlim(x0, x1); ax[2].set_xlabel("s nuo ginklo įrašo pradžios", fontsize=9, color=MUTED)
plt.tight_layout(); plt.show()'''))

C.append(md("## 4. Visa sesija viena laiko ašimi"))
C.append(code(r'''fig, ax = plt.subplots(3, 1, figsize=(14, 7), sharex=True, gridspec_kw={"height_ratios": [2, 1, 1]})
lanes = [("V4 šūvis (tracking)", fire_s, COL["v4"]), ("Ginklo „shot“ paketas", shot_s, COL["pkt"]),
         ("Žybsnis VM", sec(S.vmf.utc_ms), COL["vm"]), ("Žybsnis akiniuose", sec(S.hmf.utc_ms), COL["hmd"])]
for k, (lab, x, col) in enumerate(lanes):
    ax[0].eventplot(x, lineoffsets=len(lanes) - k, linelengths=0.7, colors=col, linewidths=1.2)
ax[0].set_yticks(range(len(lanes), 0, -1), [l[0] for l in lanes], fontsize=9)
ax[1].plot(t_vm, S.vm.motion, color=COL["vm"], lw=0.7); ax[1].set_ylabel("VM\njudesys", fontsize=9)
ax[2].plot(t_h, S.hmd.motion, color=COL["hmd"], lw=0.7); ax[2].set_ylabel("Akiniai\njudesys", fontsize=9)
for a in ax: style(a)
ax[2].set_xlabel("s nuo ginklo įrašo pradžios", fontsize=9, color=MUTED); plt.tight_layout(); plt.show()
print("Klaidingi žybsniai (be V4 šūvio) atsiranda greito judesio metu; vėlinimams naudojami tik sutampantys su V4 šūviais.")'''))

C.append(md("""## 5. Vėlinimai

- **Žybsnis VM vaizde po V4 šūvio**: patikrina sulygiavimą (turi būti ~0).
- **Ginklo paketas po V4 šūvio**: pirmas serijos šūvis vs kiti.
- Akinių absoliutaus vėlinimo **negalima** išmatuoti (akinių laikrodis nesinchronizuotas): matome tik sklaidą."""))
C.append(code(r'''poros = pd.read_csv(S.OUT / "suviu_poros.csv")
keys = [("paketas_po_v4_pirmas_serijoje", "Paketas po V4: pirmas serijos šūvis", COL["pkt"]),
        ("paketas_po_v4_kiti_serijoje", "Paketas po V4: kiti serijos šūviai", COL["pkt"]),
        ("zybsnis_vm_po_v4_ms", "Žybsnis VM po V4 šūvio", COL["vm"]),
        ("zybsnis_akiniai_po_v4_ms", "Žybsnis akiniuose po V4 šūvio (tik sklaida)", COL["hmd"])]
fig, ax = plt.subplots(len(keys), 1, figsize=(10, 9), sharex=True)
for a, (k, lab, col) in zip(ax, keys):
    x = S.lat[k]; a.hist(np.clip(x, -60, 295), bins=np.arange(-60, 300, 10), color=col, edgecolor="white", lw=1)
    a.axvline(np.median(x), color=INK, lw=1, ls="--"); a.set_title(f"{lab}: mediana {np.median(x):.0f} ms (n={len(x)})", fontsize=10, loc="left"); style(a)
ax[-1].set_xlabel("ms (teigiamas = vėliau už V4 šūvį)", fontsize=9, color=MUTED); plt.tight_layout(); plt.show()
poros.head(9)'''))

C.append(md("""## 6. V4 tracking toje pačioje laiko ašyje: pirmas žvilgsnis į atatranką

V4 tracking faile kiekvienam žaidimo kadrui yra ginklo poza keliuose apdorojimo etapuose:
- **Raw**: ką pateikia PICO Motion Tracker (akinių kameros + sekiklio IMU);
- **after Gyro Fire Hold**: po atatrankos slopinimo (laikoma poza šūvio metu);
- **Shown**: ką mato žaidėjas.

Taip pat analoginis **Trigger** (0–255) ir ginklo IMU (`HK_IMU_*`). Žemiau: kiek ginklo kampas ir padėtis pasikeičia per 0,5 s po kiekvieno V4 šūvio, Raw ir Shown etapuose (mediana per šūvius ir 10–90 % juosta)."""))
C.append(code(r'''trk = pd.read_csv(S.trk_path, sep=";")
trk["utc_ms"] = trk["time (s)"] * 1000 + S.trk_to_utc
tt = trk["utc_ms"].to_numpy()
onsets = np.where((trk.firing.to_numpy()[1:] > 0) & (trk.firing.to_numpy()[:-1] == 0))[0] + 1
grid = np.arange(-200, 601, 5)                     # ms nuo šūvio

def wrap(d): return (d + 180) % 360 - 180
def aligned(stage):
    rot = np.stack([trk[f"{stage} rot {a}"].to_numpy() for a in "xyz"], 1)
    pos = np.stack([trk[f"{stage} pos {a}"].to_numpy() for a in "xyz"], 1)
    R, P = [], []
    for i in onsets:
        b = np.searchsorted(tt, tt[i] - 30)                      # atskaita: 30 ms prieš šūvį
        dr = np.linalg.norm(wrap(rot - rot[b]), axis=1); dp = np.linalg.norm(pos - pos[b], axis=1) * 1000
        R.append(np.interp(tt[i] + grid, tt, dr)); P.append(np.interp(tt[i] + grid, tt, dp))
    return np.array(R), np.array(P)

stages = [("Raw", "#257de0"), ("after Gyro Fire Hold", "#f47230"), ("Shown", "#00b894")]
fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
for st, col in stages:
    R, P = aligned(st)
    for a, X in ((ax[0], R), (ax[1], P)):
        a.plot(grid, np.median(X, 0), color=col, lw=2, label=st)
        a.fill_between(grid, np.percentile(X, 10, 0), np.percentile(X, 90, 0), color=col, alpha=0.12, lw=0)
ax[0].set_title("Ginklo kampo pokytis po šūvio (°)", fontsize=10, loc="left")
ax[1].set_title("Ginklo padėties pokytis po šūvio (mm)", fontsize=10, loc="left")
for a in ax:
    a.axvline(0, color=INK, lw=0.8, ls="--"); a.set_xlabel("ms nuo V4 šūvio", fontsize=9, color=MUTED); style(a)
ax[0].legend(fontsize=8, frameon=False); plt.tight_layout(); plt.show()

rows = []
for st, _ in stages:
    R, P = aligned(st); m = (grid >= 0) & (grid <= 300)
    rows.append({"etapas": st, "kampas maks. ° (mediana)": np.median(R[:, m].max(1)).round(2),
                 "kampas maks. ° (p90)": np.percentile(R[:, m].max(1), 90).round(2),
                 "padėtis maks. mm (mediana)": np.median(P[:, m].max(1)).round(1),
                 "padėtis maks. mm (p90)": np.percentile(P[:, m].max(1), 90).round(1)})
pd.DataFrame(rows)'''))

C.append(md("""**Kaip skaityti:** jei Raw kampas po šūvio staigiai šoka, o Shown lieka lygus, tai Fire Hold atatranką sugeria. Jei padėties kreivės Raw ir Shown sutampa, padėties šuolis **nefiltruojamas** ir žaidėjas jį mato.
Detalesnė atatrankos analizė (kiekvienas šūvis, Fire Hold vidinės būsenos, ginklo IMU ir PICO sekiklio palyginimas) yra kitas žingsnis."""))

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).with_name("sesija.ipynb")
nbf.write(nb, out)
print("Įrašyta:", out)
subprocess.run([sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                "--ExecutePreprocessor.timeout=900", str(out)], check=True)
print("Įvykdyta:", out)
