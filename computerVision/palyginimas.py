"""Tracking profilių palyginimas (1.7.0-beta3): duomenys ir grafikai Jupyter ataskaitai `profiliu_palyginimas.ipynb`.

Įrašai: data/sr_tracking/v170b3_bandymas2..4 (sr-session.ps1 sesijos 2026-12-03).
Metrikos (profiles.analyze_file) + nuokrypis pagal judesio greitį (greicio_juostos)
+ „pakibimas“: Shown nuokrypis nuo Raw ramybėje pagal laiką nuo paskutinio judesio (pakibimas_irasai).
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from profiles import analyze_file, pos, profile_name, rot, wrap

HERE = Path(__file__).resolve().parent
TRK = HERE.parent / "ShootingRange" / "data" / "sr_tracking"
BANDYMAI = {2: TRK / "v170b3_bandymas2", 3: TRK / "v170b3_bandymas3", 4: TRK / "v170b3_bandymas4",
            5: TRK / "v170b3_bandymas5"}

# Pagrindiniai profiliai: spalva priklauso profiliui (fiksuota kategorinė tvarka, dataviz paletė), Raw - neutrali atskaita
PAGRINDINIAI = ["HK416 Static", "LT1 DZ 1.0", "LT2 DZ 0.5", "LT3 DZ 0.25", "LT5 Drift 1.5"]
SPALVA = dict(zip(PAGRINDINIAI, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]))
SPALVA["Raw"] = "#666666"
TRUMPAS = {"HK416 Static": "Static", "LT1 DZ 1.0": "LT1", "LT2 DZ 0.5": "LT2", "LT3 DZ 0.25": "LT3",
           "LT5 Drift 1.5": "LT5", "Raw": "Raw", "HK416_1stTest": "1stTest", "HK416 B4 DZ 2": "B4", "HK416 B5 Drift 3": "B5"}
MIRTIES_ZONA = {"HK416 Static": 3.0, "HK416 B4 DZ 2": 2.0, "HK416 B5 Drift 3": 2.0, "LT1 DZ 1.0": 1.0,
                "LT2 DZ 0.5": 0.5, "LT3 DZ 0.25": 0.25, "LT5 Drift 1.5": 0.5}
GREICIAI = [(15, 40), (40, 80), (80, 200)]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
MIN_RAMYBE_S = 8          # drebėjimo santykis tik įrašuose su tiek ramybės


def greicio_juostos(csv: Path) -> dict:
    """Shown-Raw nuokrypis (mediana, °) ir „stovi“ % kiekvienoje judesio greičio juostoje (be ±0,6 s aplink šūvius)."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    raw, sh = rot(df, "Raw"), rot(df, "Shown")
    dt = np.diff(t, prepend=t[0] - 1 / 90)
    dt[dt <= 0] = 1 / 90
    dr = np.linalg.norm(wrap(np.diff(raw, axis=0, prepend=raw[:1])), axis=1)
    ds = np.linalg.norm(wrap(np.diff(sh, axis=0, prepend=sh[:1])), axis=1)
    sp = pd.Series(dr / dt).rolling(5, center=True, min_periods=1).median().to_numpy()
    fr = df["firing"].to_numpy()
    on = np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1
    ns = np.zeros(len(df), bool)
    for i in on:
        ns |= (t >= t[i] - 0.6) & (t <= t[i] + 0.6)
    dev = np.linalg.norm(wrap(sh - raw), axis=1)
    out = {}
    for a, b in GREICIAI:
        m = (sp >= a) & (sp < b) & ~ns
        out[f"s_{a}_{b}"] = m.sum() / 90
        out[f"nuokr_{a}_{b}"] = float(np.median(dev[m])) if m.sum() > 30 else np.nan
        out[f"stovi_{a}_{b}"] = 100 * float(np.mean(ds[m] < 0.01)) if m.sum() > 30 else np.nan
    return out


def atatranka_stovint(csv: Path) -> dict:
    """Atatranka atskirai šūviams, prieš kuriuos ginklas stovėjo (Raw < 10 °/s per 0,25 s prieš šūvį), ir šūviams judant.
    Judant 0,3 s lange įsiskaičiuoja ir pats judesys, todėl profilius lyginti tik pagal šūvius stovint."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    raw, sh = rot(df, "Raw"), rot(df, "Shown")
    ps = pos(df, "Shown")
    fr = df["firing"].to_numpy()
    on = np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1
    st, mv = {"deg": [], "mm": [], "raw": []}, {"deg": []}
    for i in on:
        a, b = np.searchsorted(t, t[i] - 0.25), np.searchsorted(t, t[i] - 0.03)
        pre = np.linalg.norm(wrap(raw[b] - raw[a])) / max(t[b] - t[a], 1e-3)
        w = (t >= t[i]) & (t <= t[i] + 0.3)
        j = np.linalg.norm(wrap(sh[w] - sh[b]), axis=1).max()
        if pre < 10:
            st["deg"].append(j)
            st["mm"].append(np.linalg.norm(ps[w] - ps[b], axis=1).max() * 1000)
            st["raw"].append(np.linalg.norm(wrap(raw[w] - raw[b]), axis=1).max())
        else:
            mv["deg"].append(j)
    med = lambda v: float(np.median(v)) if v else np.nan
    return {"suviai_stovint": len(st["deg"]), "suviai_judant": len(mv["deg"]),
            "atatranka_stovint_deg": med(st["deg"]), "atatranka_stovint_mm": med(st["mm"]),
            "atatranka_stovint_raw_deg": med(st["raw"]), "atatranka_judant_deg": med(mv["deg"])}


def irasai() -> pd.DataFrame:
    """Visi įrašai (vienas eilutė = vienas profilio paleidimas)."""
    rows = []
    for nr, d in BANDYMAI.items():
        for csv in sorted(d.glob("*_HK416.csv")):
            r = analyze_file(csv)
            r.update(greicio_juostos(csv))
            r.update(atatranka_stovint(csv))
            r["bandymas"] = nr
            rows.append(r)
    df = pd.DataFrame(rows)
    df = df[~((df.profilis == "Raw") & (df.shuviai == 0))]        # Raw be šūvių (ne sesijos įrašas)
    df["trumpas"] = df.profilis.map(TRUMPAS).fillna(df.profilis)
    ok = df.ramybe_s >= MIN_RAMYBE_S
    df["drebejimo_santykis"] = np.where(ok, df.drebejimas_ramybeje_deg / df.raw_drebejimas_deg, np.nan)
    return df.reset_index(drop=True)


def suvestine(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("profilis").agg(
        irasu=("failas", "size"), suviai=("shuviai", "sum"), ramybe_s=("ramybe_s", "sum"), letas_judesys_s=("s_15_40", "sum"),
        drebejimo_santykis=("drebejimo_santykis", "median"), nuokrypis_letai_deg=("nuokr_15_40", "median"),
        stovi_letai_proc=("stovi_15_40", "median"), nuokrypis_greitai_deg=("nuokr_80_200", "median"),
        atatranka_deg=("atatranka_stovint_deg", "median"), atatranka_mm=("atatranka_stovint_mm", "median"),
        atatranka_raw_deg=("atatranka_stovint_raw_deg", "median"), atatranka_judant_deg=("atatranka_judant_deg", "median"),
        suviai_judant=("suviai_judant", "sum"))
    order = ["Raw"] + PAGRINDINIAI + [p for p in g.index if p not in PAGRINDINIAI and p != "Raw"]
    g = g.loc[[p for p in order if p in g.index]]
    g.insert(0, "mirties_zona_deg", [MIRTIES_ZONA.get(p, np.nan) for p in g.index])
    return g


# ---------- grafikai ----------
def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=10)
    ax.set_xlabel(xlabel, color=TEXT2)
    ax.set_ylabel(ylabel, color=TEXT2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=TEXT2)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def kompromisas(df, g):
    """Pagrindinis grafikas: drebėjimas ramybėje prieš nuokrypį lėtai judant (geriausia - kairėje apačioje)."""
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    for p in ["Raw"] + PAGRINDINIAI:
        if p not in g.index:
            continue
        c = SPALVA[p]
        one = df[df.profilis == p]
        ax.scatter(one.nuokr_15_40, one.drebejimo_santykis, s=36, color=c, alpha=0.45, edgecolor="white", linewidth=1.5, zorder=2)
        x, y = g.loc[p, "nuokrypis_letai_deg"], g.loc[p, "drebejimo_santykis"]
        if np.isnan(y):
            continue
        ax.scatter([x], [y], s=150, color=c, edgecolor="white", linewidth=2, zorder=3)
        ax.annotate(f"{TRUMPAS[p]}  ({int(g.loc[p, 'irasu'])} įr.)", (x, y), xytext=(10, 6), textcoords="offset points", color=TEXT, fontsize=10)
    ax.annotate("geriausia: ramu ir neatsilieka", (0.02, 0.04), xycoords="axes fraction", color=TEXT2, fontsize=9)
    ax.set_xlim(-0.2, max(5.2, df.nuokr_15_40.max() + 0.3))
    ax.set_ylim(0, 1.15)
    _style(ax, "Kompromisas: ramybė prieš sekimą", "Nuokrypis lėtai judant (15–40 °/s), °  ← geriau",
           "Drebėjimas ramybėje, Shown / Raw  ← geriau")
    ax.text(1.0, -0.16, "Dideli taškai - profilio mediana, maži - atskiri įrašai. LT3 ramybė neišmatuota (<8 s).",
            transform=ax.transAxes, ha="right", color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig


def mirties_zona(df):
    """Mirties zonos kreivė: nuokrypis ir „stovi“ lėtai judant (du atskiri grafikai, viena ašis kiekviename)."""
    d = df[df.profilis.isin(MIRTIES_ZONA) & (df.profilis != "LT5 Drift 1.5")].copy()
    d["zona"] = d.profilis.map(MIRTIES_ZONA)
    m = d.groupby("zona").agg(nuokr=("nuokr_15_40", "median"), stovi=("stovi_15_40", "median"),
                              vardai=("trumpas", lambda s: "/".join(sorted(set(s))))).sort_index()
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, col, lab, ttl in ((axs[0], "nuokr", "°", "Nuokrypis lėtai judant"), (axs[1], "stovi", "%", "Ginklas „prilimpa“ lėtai judant")):
        ax.plot(m.index, m[col], color="#257de0", linewidth=2, zorder=2)
        ax.scatter(m.index, m[col], s=64, color="#257de0", edgecolor="white", linewidth=2, zorder=3)
        for z, r in m.iterrows():
            ax.annotate(f"{r.vardai}\n{r[col]:.1f}{lab}", (z, r[col]), xytext=(6, 6), textcoords="offset points", fontsize=9, color=TEXT)
        ax.set_xlim(3.4, 0)                                      # nuo didelės zonos į mažą
        ax.set_ylim(0, m[col].max() * 1.3)
        _style(ax, ttl, "Mirties zona (deadZoneAngle), °", lab)
    fig.tight_layout()
    return fig


def greitis(df):
    """Nuokrypis pagal judesio greitį: kuo statesnė linija, tuo didesnis vėlavimas."""
    cent = [np.sqrt(a * b) for a, b in GREICIAI]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    last = {}
    for p in PAGRINDINIAI:
        one = df[df.profilis == p]
        if one.empty:
            continue
        y = [one[f"nuokr_{a}_{b}"].median() for a, b in GREICIAI]
        ax.plot(cent, y, color=SPALVA[p], linewidth=2, zorder=2)
        ax.scatter(cent, y, s=64, color=SPALVA[p], edgecolor="white", linewidth=2, zorder=3)
        last[p] = y[-1]
    # tiesioginės etiketės dešinėje, išskirstytos, kad nepersidengtų
    ys = sorted(last.items(), key=lambda kv: kv[1])
    pos, prev = {}, -1e9
    for p, y in ys:
        prev = max(y, prev + 0.55)
        pos[p] = prev
    for p, y in pos.items():
        ax.annotate(TRUMPAS[p], (cent[-1], last[p]), xytext=(cent[-1] * 1.08, y), textcoords="data", color=TEXT, fontsize=10, va="center")
    ax.set_xscale("log")
    ax.set_xticks(cent, [f"{a}–{b}" for a, b in GREICIAI])
    ax.minorticks_off()
    ax.set_xlim(cent[0] * 0.8, cent[-1] * 1.45)
    ax.set_ylim(0, None)
    _style(ax, "Nuokrypis pagal judesio greitį", "Judesio greitis, °/s", "Nuokrypis Shown nuo Raw, °")
    ax.text(0, -0.2, "Nuokrypis, augantis su greičiu, = vėlavimas (Static ~100 ms, LT2 ~30 ms greitai judant).",
            transform=ax.transAxes, color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig


def atatranka(g):
    """Atatranka po šūvio: kampas ir padėtis (du atskiri grafikai). Raw - atskaita tekstu, kad neužgožtų skalės."""
    p = [x for x in PAGRINDINIAI if x in g.index]
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.6))
    for ax, col, unit, ttl in ((axs[0], "atatranka_deg", "°", "Ginklo šuolis po šūvio stovint (kampas)"),
                               (axs[1], "atatranka_mm", "mm", "Ginklo šuolis po šūvio stovint (padėtis)")):
        v = g.loc[p, col]
        y = np.arange(len(p))[::-1]
        ax.barh(y, v, height=0.6, color=[SPALVA[x] for x in p], edgecolor="white", linewidth=2)
        for yi, val in zip(y, v):
            ax.text(val, yi, f"  {val:.2f}{unit}" if unit == "°" else f"  {val:.1f} {unit}", va="center", color=TEXT, fontsize=9)
        ax.set_yticks(y, [TRUMPAS[x] for x in p])
        ax.set_xlim(0, v.max() * 1.35)
        raw = g.loc["Raw", col] if "Raw" in g.index else np.nan   # Raw įrašo šūviai stovint
        _style(ax, ttl, unit, "")
        ax.grid(axis="y", visible=False)
        ax.text(1.0, -0.28, f"Raw (be filtro): {raw:.1f} {unit}", transform=ax.transAxes, ha="right", color=TEXT2, fontsize=9)
    fig.tight_layout()
    return fig


def pakartojamumas(df):
    """Kiekvieno įrašo taškai: ar profilio rezultatas pasikartoja tarp paleidimų."""
    p = [x for x in ["Raw"] + PAGRINDINIAI if x in set(df.profilis)]
    cols = [("nuokr_15_40", "Nuokrypis lėtai judant, °"), ("stovi_15_40", "Prilimpa lėtai judant, %"),
            ("atatranka_stovint_deg", "Atatranka stovint, °")]
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, (col, ttl) in zip(axs, cols):
        for i, pr in enumerate(p):
            one = df[df.profilis == pr][col].dropna()
            yy = np.full(len(one), len(p) - 1 - i) + np.linspace(-0.12, 0.12, len(one)) if len(one) > 1 else [len(p) - 1 - i]
            ax.scatter(one, yy, s=60, color=SPALVA[pr], edgecolor="white", linewidth=1.5, zorder=3)
        ax.set_yticks(range(len(p))[::-1], [TRUMPAS[x] for x in p])
        _style(ax, ttl, "", "")
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


# ---------- „pakibimas“ po judesio ----------
LAIKO_RIBOS = [0, 0.25, 0.5, 1, 2, 3, 5, 10]   # s nuo paskutinio judesio
JUDESYS_DPS, RAMYBE_DPS = 20, 8
PAKIBIMO_PROFILIAI = ["HK416 Static", "LT1 DZ 1.0", "LT2 DZ 0.5", "LT5 Drift 1.5"]


def _pakibimas_failas(csv: Path) -> list:
    """Ramybės kadrai (Raw < 8 °/s, ne 0,3 s prieš – 1 s po šūvio), suskirstyti pagal laiką nuo paskutinio judesio (> 20 °/s).
    Raw išlyginamas 5 kadrų mediana (be sekiklio šuolių) – tai „tikra“ ginklo padėtis. Grąžina medianas kiekvienam laiko intervalui."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    if len(df) < 500:
        return []
    raw = np.degrees(pd.DataFrame(np.unwrap(np.radians(rot(df, "Raw")), axis=0)).rolling(5, center=True, min_periods=1).median().to_numpy())
    sh = rot(df, "Shown")
    pr = pd.DataFrame(pos(df, "Raw")).rolling(5, center=True, min_periods=1).median().to_numpy()
    ps = pos(df, "Shown")
    rs = pd.DataFrame(raw).rolling(9, center=True, min_periods=1).mean().to_numpy()
    sp = np.r_[0, np.linalg.norm(np.diff(rs, axis=0), axis=1) / np.clip(np.diff(t), 1e-3, None)]
    fr = df["firing"].to_numpy()
    on = t[np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1]
    e_deg = _kampas(raw, sh)
    e_mm = np.linalg.norm(ps - pr, axis=1) * 1000
    glitch = e_deg > 10                                   # sekimo trikdžiai (Raw šuolis), ne filtro savybė
    judesys_t = np.where(sp > JUDESYS_DPS, t, -np.inf)
    since = t - np.maximum.accumulate(judesys_t)
    salia = np.zeros(len(t), bool)
    for s in on:
        salia |= (t >= s - 0.3) & (t <= s + 1.0)
    ramu = (sp < RAMYBE_DPS) & ~salia
    out = []
    for lo, hi in zip(LAIKO_RIBOS[:-1], LAIKO_RIBOS[1:]):
        m = ramu & (since >= lo) & (since < hi)
        m &= ~glitch
        if m.sum() > 5:
            out.append({"nuo_s": lo, "iki_s": hi, "kadrai": int(m.sum()),
                        "deg": float(np.median(e_deg[m])), "mm": float(np.median(e_mm[m])),
                        "vietoje_deg": float(np.mean(e_deg[m] < SLENKSTIS_DEG)),
                        "vietoje": float(np.mean((e_deg[m] < SLENKSTIS_DEG) & (e_mm[m] < SLENKSTIS_MM)))})
    return out


def pakibimas_irasai() -> pd.DataFrame:
    """Viena eilutė = vienas įrašas × laiko intervalas po sustojimo."""
    rows = []
    for nr, d in BANDYMAI.items():
        for csv in sorted(d.glob("*_HK416.csv")):
            p = profile_name(csv.with_name(csv.stem + "_summary.txt"))
            for r in _pakibimas_failas(csv):
                rows.append({"bandymas": nr, "failas": csv.name, "profilis": p, **r})
    d = pd.DataFrame(rows)
    d["trumpas"] = d.profilis.map(TRUMPAS).fillna(d.profilis)
    return d


def pakibimas_lentele(dp: pd.DataFrame, col: str) -> pd.DataFrame:
    """Profilis × laiko intervalas: įrašų medianų mediana."""
    t = dp[dp.profilis.isin(["Raw"] + PAGRINDINIAI)].pivot_table(index="profilis", columns="nuo_s", values=col, aggfunc="median")
    t = t.loc[[p for p in ["Raw"] + PAGRINDINIAI if p in t.index]]
    t.index = [TRUMPAS[p] for p in t.index]
    t.columns = [f"{a:g}–{b:g} s" for a, b in zip(LAIKO_RIBOS[:-1], LAIKO_RIBOS[1:]) if a in t.columns]
    return t


def pakibimas(dp: pd.DataFrame):
    """Kiek Shown lieka nutolęs nuo Raw sustojus: kampas ir padėtis (du grafikai). x - laikas nuo paskutinio judesio."""
    mid = {a: (a + b) / 2 for a, b in zip(LAIKO_RIBOS[:-1], LAIKO_RIBOS[1:])}
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
    for ax, col, unit, ttl in ((axs[0], "deg", "°", "Kampo nuokrypis sustojus"), (axs[1], "mm", "mm", "Padėties nuokrypis sustojus")):
        last = {}
        for p in PAKIBIMO_PROFILIAI:
            one = dp[dp.profilis == p]
            if one.empty:
                continue
            m = one.groupby("nuo_s")[col].median()
            x = [mid[a] for a in m.index]
            ax.plot(x, m.values, color=SPALVA[p], linewidth=2, zorder=2)
            ax.scatter(x, m.values, s=40, color=SPALVA[p], edgecolor="white", linewidth=1.5, zorder=3)
            last[p] = (x[-1], m.values[-1])
        ymax = max(dp[dp.profilis.isin(PAKIBIMO_PROFILIAI)].groupby(["profilis", "nuo_s"])[col].median().max(), 10.5 if col == "mm" else 0)
        ys = sorted(last.items(), key=lambda kv: kv[1][1])
        prev, gap = -1e9, 0.065 * ymax
        for p, (x, y) in ys:
            prev = max(y, prev + gap)
            ax.annotate(TRUMPAS[p], (x, y), xytext=(x + 0.35, prev), textcoords="data", color=TEXT, fontsize=10, va="center")
        if col == "mm":
            ax.axhline(10, color=TEXT2, linewidth=1, linestyle=(0, (4, 3)))
            ax.text(9.1, 10.2, "deadZoneDistance = 10", color=TEXT2, fontsize=8, ha="right", va="bottom")
        ax.axhline(0, color=SPALVA["Raw"], linewidth=1.5)
        ax.text(0.05, 0, " Raw = 0 (atskaita)", color=TEXT2, fontsize=8, va="bottom")
        ax.set_xlim(0, 9.2)
        ax.set_ylim(0, None)
        _style(ax, ttl, "Laikas nuo paskutinio judesio, s", f"Shown nuo Raw, {unit}")
    axs[1].text(1.0, -0.2, "Ramybės kadrai (< 8 °/s), be 1 s po šūvio. Taškas - intervalo vidurys, įrašų medianų mediana. LT3 (1 įrašas) nerodomas.",
                transform=axs[1].transAxes, ha="right", color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig


def pakibimas_irasu(dp: pd.DataFrame, nuo=(1, 2, 3)):
    """Pakibimas 1–5 s po sustojimo kiekviename įraše: ar skirtumas tarp profilių pasikartoja."""
    d = dp[dp.nuo_s.isin(nuo)].groupby(["profilis", "failas"])[["deg", "mm"]].median().reset_index()
    p = [x for x in PAKIBIMO_PROFILIAI if x in set(d.profilis)]
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.2), sharey=True)
    for ax, (col, ttl) in zip(axs, (("deg", "Kampo nuokrypis 1–5 s po sustojimo, °"), ("mm", "Padėties nuokrypis 1–5 s po sustojimo, mm"))):
        for i, pr in enumerate(p):
            one = d[d.profilis == pr][col]
            yy = len(p) - 1 - i + (np.linspace(-0.15, 0.15, len(one)) if len(one) > 1 else np.zeros(1))
            ax.scatter(one, yy, s=55, color=SPALVA[pr], edgecolor="white", linewidth=1.5, zorder=3)
        ax.set_yticks(range(len(p))[::-1], [TRUMPAS[x] for x in p])
        ax.set_xlim(0, None)
        _style(ax, ttl, "", "")
        ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


# ---------- atsistatymas po sustojimo ----------
SLENKSTIS_DEG, SLENKSTIS_MM = 0.25, 3.0      # „ginklas ten, kur ranka“: 0,25° ≈ 11 cm 25 m atstumu
LAIKYTI_S = 0.2                              # tiek laiko iš eilės po slenksčiu


def _kampas(a, b):
    """Tikras kampas tarp dviejų Unity Euler rotacijų (°), per kvaternionus."""
    from scipy.spatial.transform import Rotation as R
    q = lambda e: R.from_euler("zxy", e[:, [2, 0, 1]], degrees=True)
    return np.degrees((q(a).inv() * q(b)).magnitude())


def sustojimai_failas(csv: Path) -> list:
    """Sustojimai: Raw greitis (išlygintas) > 20 °/s per 0,4 s prieš ir < 8 °/s bent 0,7 s po; be šūvių ramybės metu.
    Kiekvienam: nuokrypis sustojus ir laikas, per kurį Shown priartėja prie Raw (< 0,25° ir < 3 mm, 0,2 s iš eilės)."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    if len(df) < 500:
        return []
    raw_e = np.degrees(pd.DataFrame(np.unwrap(np.radians(rot(df, "Raw")), axis=0)).rolling(5, center=True, min_periods=1).median().to_numpy())
    e_deg = _kampas(raw_e, rot(df, "Shown"))
    pr = pd.DataFrame(pos(df, "Raw")).rolling(5, center=True, min_periods=1).median().to_numpy()
    e_mm = np.linalg.norm(pos(df, "Shown") - pr, axis=1) * 1000
    rs = pd.DataFrame(raw_e).rolling(9, center=True, min_periods=1).mean().to_numpy()
    sp = np.r_[0, np.linalg.norm(np.diff(rs, axis=0), axis=1) / np.clip(np.diff(t), 1e-3, None)]
    fr = df["firing"].to_numpy()
    on = t[np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1]
    hold = max(1, int(round(LAIKYTI_S * 90)))
    out, i, n = [], 1, len(t)
    while i < n:
        if sp[i] < RAMYBE_DPS <= sp[i - 1]:
            j = i
            while j < n and sp[j] < RAMYBE_DPS:
                j += 1
            dur = t[j - 1] - t[i]
            pre = (t >= t[i] - 0.4) & (t < t[i])
            if dur >= 0.7 and sp[pre].max() > JUDESYS_DPS and not np.any((on > t[i] - 0.5) & (on < t[j - 1])) and e_deg[i] < 10:
                tt = t[i:j] - t[i]
                rec = {"t0": float(t[i]), "ramybe_s": float(dur), "greitis_pries": float(sp[pre].max()),
                       "deg_0": float(e_deg[i]), "mm_0": float(e_mm[i])}
                for nm, ok in (("deg", e_deg[i:j] < SLENKSTIS_DEG), ("mm", e_mm[i:j] < SLENKSTIS_MM),
                               ("abu", (e_deg[i:j] < SLENKSTIS_DEG) & (e_mm[i:j] < SLENKSTIS_MM))):
                    run = np.convolve(ok.astype(int), np.ones(hold, int), "valid") == hold
                    k = int(np.argmax(run)) if run.any() else None
                    rec[f"laikas_{nm}_s"] = float(tt[k]) if k is not None else np.nan
                out.append(rec)
            i = j
        else:
            i += 1
    return out


def sustojimai() -> pd.DataFrame:
    rows = []
    for nr, d in BANDYMAI.items():
        for csv in sorted(d.glob("*_HK416.csv")):
            p = profile_name(csv.with_name(csv.stem + "_summary.txt"))
            for r in sustojimai_failas(csv):
                rows.append({"bandymas": nr, "failas": csv.name, "profilis": p, **r})
    s = pd.DataFrame(rows)
    s["trumpas"] = s.profilis.map(TRUMPAS).fillna(s.profilis)
    return s


def atsistatymo_dalis(s: pd.DataFrame, col: str, x: np.ndarray) -> pd.DataFrame:
    """Kiek sustojimų (dalis) jau atsistatė iki laiko x. Vardiklyje tik sustojimai, kurių ramybė truko bent x
    (trumpesnių nežinome – jie neįskaičiuojami, ne laikomi neatsistačiusiais)."""
    rows = []
    for p, g in s.groupby("profilis"):
        for xi in x:
            m = g.ramybe_s >= xi
            if m.sum() >= 3:
                rows.append({"profilis": p, "x": xi, "dalis": float((g.loc[m, col] <= xi).mean()), "n": int(m.sum())})
    return pd.DataFrame(rows)


def atsistatymas(s: pd.DataFrame, col="laikas_abu_s"):
    """Pagrindinis grafikas: kokia dalis sustojimų jau „atsistatė“ (Shown ten, kur Raw) per x sekundžių."""
    x = np.round(np.arange(0, 3.01, 0.05), 2)
    a = atsistatymo_dalis(s, col, x)
    fig, ax = plt.subplots(figsize=(9, 5))
    last = {}
    for p in ["Raw"] + PAKIBIMO_PROFILIAI:
        one = a[a.profilis == p]
        if one.empty:
            continue
        ax.plot(one.x, 100 * one.dalis, color=SPALVA[p], linewidth=2.5 if p == "Raw" else 2, zorder=3 if p == "Raw" else 2,
                drawstyle="steps-post")
        last[p] = (one.x.iloc[-1], 100 * one.dalis.iloc[-1])
    ys = sorted(last.items(), key=lambda kv: kv[1][1])
    prev = -1e9
    for p, (xx, yy) in ys:
        prev = max(yy, prev + 6)
        n = int((s.profilis == p).sum())
        ax.annotate(f"{TRUMPAS[p]} ({n} sust.)", (xx, yy), xytext=(xx + 0.06, prev), textcoords="data", color=TEXT, fontsize=10, va="center")
    ax.set_xlim(0, 3.75)
    ax.set_ylim(0, 105)
    _style(ax, "Per kiek laiko ginklas atsistato sustojus", "Laikas nuo sustojimo, s",
           "Sustojimų, kai ginklas jau vietoje, %")
    ax.text(0, -0.17, f"„Vietoje“ = Shown nuo Raw < {SLENKSTIS_DEG}° ir < {SLENKSTIS_MM:g} mm bent {LAIKYTI_S} s. "
            "Vardiklyje tik sustojimai, kurių ramybė truko bent iki to laiko.", transform=ax.transAxes, color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig


def sustojimo_pavyzdys(csv: Path, t0: float, title: str, pries=0.6, po=3.0):
    """Vieno sustojimo pavyzdys: Raw ir Shown posūkis (yaw) bei jų skirtumas laike."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    m = (t >= t0 - pries) & (t <= t0 + po)
    raw, sh = rot(df, "Raw"), rot(df, "Shown")
    yr, ys = np.degrees(np.unwrap(np.radians(raw[:, 1]))), np.degrees(np.unwrap(np.radians(sh[:, 1])))
    off = yr[m][0]
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    ax.plot(t[m] - t0, yr[m] - off, color=SPALVA["Raw"], linewidth=2, label="Raw (tikras)")
    ax.plot(t[m] - t0, ys[m] - off, color="#257de0", linewidth=2, label="Shown (rodomas)")
    ax.axvline(0, color=TEXT2, linewidth=1, linestyle=(0, (3, 3)))
    _style(ax, title, "s nuo sustojimo", "posūkis, °")
    ax.legend(frameon=False, fontsize=8, loc="best")
    fig.tight_layout()
    return fig


# ---------- trikdžiai: Gyro Fire Hold „frozen hold“ ----------
def trikdziai_failas(csv: Path, praleisti_s=3.0, riba_mm=100) -> dict:
    """Atkarpos, kai rodoma padėtis nutolsta nuo Raw > 100 mm (be pirmų 3 s, kai sekiklis „pagauna“ ginklą).
    Taip pat žaidimo kadro laikas (dt): mediana ir dalis kadrų > 20 ms (žaidimas nespėja 90 fps)."""
    df = pd.read_csv(csv, sep=";")
    t = df["time (s)"].to_numpy(float)
    dt = df["dt (ms)"].to_numpy(float)
    e = np.linalg.norm(pos(df, "Shown") - pos(df, "Raw"), axis=1) * 1000
    m = (t - t[0]) >= praleisti_s
    bad = (e > riba_mm) & m
    starts = np.flatnonzero(bad[1:] & ~bad[:-1]) + 1
    trukme = (t[-1] - t[0] - praleisti_s) / 60
    # Raw „teleportas“ (> 20 m/s) aplink trikdžio pradžią = aplinkos įkėlimas / sekiklio šuolis; kiti - filtras užšaldė tikrą judesį
    pr = pos(df, "Raw")
    v = np.r_[0, np.linalg.norm(np.diff(pr, axis=0), axis=1) / np.clip(np.diff(t), 1e-3, None)]
    tele = [bool(v[(t >= t[i] - 0.3) & (t <= t[i] + 0.3)].max() > 20) for i in starts]
    return {"trikdziai": int(len(starts)), "trikdziai_po_suolio": int(sum(tele)), "trikdziai_judant": int(len(tele) - sum(tele)),
            "trikdziai_per_min": len(starts) / trukme if trukme > 0 else np.nan,
            "trikdzio_kadru_proc": 100 * float(bad[m].mean()), "trikdzio_max_mm": float(e[bad].max()) if bad.any() else 0.0,
            "kadras_ms": float(np.median(dt)), "leti_kadrai_proc": 100 * float(np.mean(dt > 20)),
            "kadras_virs_12ms_proc": 100 * float(np.mean(dt > 12))}


def trikdziai() -> pd.DataFrame:
    rows = []
    for nr, d in BANDYMAI.items():
        for csv in sorted(d.glob("*_HK416.csv")):
            p = profile_name(csv.with_name(csv.stem + "_summary.txt"))
            rows.append({"bandymas": nr, "failas": csv.name, "profilis": p, "trumpas": TRUMPAS.get(p, p), **trikdziai_failas(csv)})
    return pd.DataFrame(rows)


# ---------- aplinka: Hub prieš Shooting Range ----------
# Aplinka nustatyta pagal akinių video kadrus (tikrinta akimis) ir Raw „teleportą“ aplinkos įkėlimo metu.
# Bandymas 2 - Shooting Range (video 13.28.51), bandymai 3-4 - Hub arena (video 14.09.06, 15.01.59, 15.11.49).
APLINKA_BANDYMO = {2: "Shooting Range", 3: "Hub", 4: "Hub"}
# Bandymas 5: atkarpos įraše (s nuo įrašo pradžios); šaltinis - video 15.56.19 arba įkėlimo šuolis
APLINKA_ATKARPOS = {
    "2026-12-03_16-55-47_HK416.csv": [(32, 58, "Shooting Range", "video 0–27 s")],
    "2026-12-03_16-57-40_HK416.csv": [(20, 88, "Hub", "video 100–169 s"), (98, 101, "Shooting Range", "video 178–184 s")],
    "2026-12-03_17-00-45_HK416.csv": [(6, 86, "Hub", "po įkėlimo šuolio 3–5 s"), (89, 95, "Shooting Range", "po įkėlimo šuolio 87,6 s")],
}
SPALVA_APLINKA = {"Hub": "#257de0", "Shooting Range": "#f47230"}


def aplinka_kadrai() -> pd.DataFrame:
    """Žaidimo kadro laikas pagal aplinką: visi bandymų 2-4 įrašai + bandymo 5 atkarpos su žinoma aplinka."""
    rows = []
    for nr, a in APLINKA_BANDYMO.items():
        for csv in sorted(BANDYMAI[nr].glob("*_HK416.csv")):
            dt = pd.read_csv(csv, sep=";", usecols=["dt (ms)"])["dt (ms)"].to_numpy(float)
            rows.append({"aplinka": a, "saltinis": f"bandymas {nr}", "failas": csv.name, "s": len(dt) / 90,
                         "kadras_ms": float(np.median(dt)), "virs_12ms_proc": 100 * float(np.mean(dt > 12)),
                         "virs_20ms_proc": 100 * float(np.mean(dt > 20))})
    for f, seg in APLINKA_ATKARPOS.items():
        df = pd.read_csv(BANDYMAI[5] / f, sep=";", usecols=["time (s)", "dt (ms)"])
        t = df["time (s)"].to_numpy(float) - df["time (s)"].iloc[0]
        dt = df["dt (ms)"].to_numpy(float)
        for a0, a1, a, src in seg:
            m = (t >= a0) & (t < a1)
            rows.append({"aplinka": a, "saltinis": f"bandymas 5 ({src})", "failas": f, "s": a1 - a0,
                         "kadras_ms": float(np.median(dt[m])), "virs_12ms_proc": 100 * float(np.mean(dt[m] > 12)),
                         "virs_20ms_proc": 100 * float(np.mean(dt[m] > 20))})
    return pd.DataFrame(rows)


def aplinka_laiko_juosta():
    """Kadro laikas per įrašą (1 s mediana) su žinomomis aplinkos atkarpomis ir aplinkos įkėlimo šuoliais."""
    files = list(APLINKA_ATKARPOS)
    fig, axs = plt.subplots(len(files), 1, figsize=(11, 2.3 * len(files)), sharex=True)
    for ax, f in zip(axs, files):
        df = pd.read_csv(BANDYMAI[5] / f, sep=";")
        t = df["time (s)"].to_numpy(float) - df["time (s)"].iloc[0]
        s = pd.Series(df["dt (ms)"].to_numpy(float)).groupby((t // 1).astype(int)).median()
        for a0, a1, a, _ in APLINKA_ATKARPOS[f]:
            ax.axvspan(a0, a1, color=SPALVA_APLINKA[a], alpha=0.12, linewidth=0)
            ax.text((a0 + a1) / 2, 15.2, a, ha="center", color=TEXT, fontsize=9)
        pr = pos(df, "Raw")
        v = np.r_[0, np.linalg.norm(np.diff(pr, axis=0), axis=1)] * 1000
        for i in np.flatnonzero(v > 500):
            ax.axvline(t[i], color=TEXT2, linewidth=1, linestyle=(0, (2, 2)))
        ax.plot(s.index + 0.5, s.values, color=TEXT, linewidth=1.8)
        ax.axhline(1000 / 90, color=TEXT2, linewidth=1)
        ax.set_ylim(10.5, 16)
        _style(ax, f"Raw įrašas {f[11:19]}", "", "kadras, ms")
    axs[-1].set_xlabel("s nuo įrašo pradžios", color=TEXT2)
    axs[-1].text(0, -0.55, "Plona linija 11,1 ms = 90 fps. Brūkšninės linijos - Raw „teleportas“ > 0,5 m (aplinkos įkėlimas). "
                 "Spalvota sritis - aplinka pagal akinių video arba po įkėlimo.", transform=axs[-1].transAxes, color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig


# ---------- kuris filtro etapas sukelia pakibimą ----------
ETAPAI = [("after Gyro Fire Hold", "Tik Fire Hold"), ("after Gyro Rotation", "Fire Hold + Rotation"), ("Shown", "Pilnas (+ Steady Aim)")]


def etapai() -> pd.DataFrame:
    """Įrašuose yra tarpinių filtro etapų išvestys. Jei vėlesni etapai išjungiami (None), rodomas ginklas = tarpinė išvestis,
    todėl galima įvertinti profilį „be Steady Aim“ iš jau surinktų duomenų. Kiekvienam įrašui ir etapui:
    vietoje_proc - ramybės kadrų (0,5–5 s po judesio) dalis, kai nuokrypis nuo Raw < 0,25° ir < 3 mm;
    pakibimas_deg - nuokrypio mediana ramybėje; atatranka_deg - šuolis po šūvio stovint."""
    rows = []
    for nr, d in BANDYMAI.items():
        for csv in sorted(d.glob("*_HK416.csv")):
            p = profile_name(csv.with_name(csv.stem + "_summary.txt"))
            if p not in PAKIBIMO_PROFILIAI:
                continue
            df = pd.read_csv(csv, sep=";")
            t = df["time (s)"].to_numpy(float)
            raw = np.degrees(pd.DataFrame(np.unwrap(np.radians(rot(df, "Raw")), axis=0)).rolling(5, center=True, min_periods=1).median().to_numpy())
            pr = pd.DataFrame(pos(df, "Raw")).rolling(5, center=True, min_periods=1).median().to_numpy()
            rs = pd.DataFrame(raw).rolling(9, center=True, min_periods=1).mean().to_numpy()
            sp = np.r_[0, np.linalg.norm(np.diff(rs, axis=0), axis=1) / np.clip(np.diff(t), 1e-3, None)]
            fr = df["firing"].to_numpy()
            oni = np.where((fr[1:] > 0) & (fr[:-1] == 0))[0] + 1
            since = t - np.maximum.accumulate(np.where(sp > JUDESYS_DPS, t, -np.inf))
            near = np.zeros(len(t), bool)
            for s in t[oni]:
                near |= (t >= s - 0.3) & (t <= s + 1.0)
            rest = (sp < RAMYBE_DPS) & ~near & (since > 0.5) & (since < 5)
            rawr = rot(df, "Raw")
            for st, nm in ETAPAI:
                s_r, s_p = rot(df, st), pos(df, st)
                e = _kampas(raw, s_r)
                em = np.linalg.norm(s_p - pr, axis=1) * 1000
                m = rest & (e < 10)
                rec = []
                for i in oni:
                    a, b = np.searchsorted(t, t[i] - 0.25), np.searchsorted(t, t[i] - 0.03)
                    if np.linalg.norm(wrap(rawr[b] - rawr[a])) / 0.22 < 10:
                        w = (t >= t[i]) & (t <= t[i] + 0.3)
                        rec.append(np.linalg.norm(wrap(s_r[w] - s_r[b]), axis=1).max())
                rows.append({"bandymas": nr, "failas": csv.name, "profilis": p, "trumpas": TRUMPAS[p], "etapas": nm,
                             "vietoje_proc": 100 * float(np.mean((e[m] < SLENKSTIS_DEG) & (em[m] < SLENKSTIS_MM))) if m.sum() > 20 else np.nan,
                             "pakibimas_deg": float(np.median(e[m])) if m.sum() > 20 else np.nan,
                             "pakibimas_mm": float(np.median(em[m])) if m.sum() > 20 else np.nan,
                             "atatranka_deg": float(np.median(rec)) if rec else np.nan})
    return pd.DataFrame(rows)


def etapai_grafikas(e: pd.DataFrame, raw_atatranka: float):
    """Du grafikai: „vietoje“ % ramybėje ir atatranka stovint, pagal filtro etapą (Raw - atskaita)."""
    order = [nm for _, nm in ETAPAI]
    g = e.groupby("etapas")[["vietoje_proc", "atatranka_deg"]].median().reindex(order)
    labels = ["Raw (be filtro)"] + order
    viet = [100.0] + list(g.vietoje_proc)
    ata = [raw_atatranka] + list(g.atatranka_deg)
    cols = [SPALVA["Raw"], "#00b894", "#f2a600", "#257de0"]
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.4), sharey=True)
    y = np.arange(len(labels))[::-1]
    for ax, v, unit, ttl, fmt in ((axs[0], viet, "%", "Ginklas vietoje ramybėje (0,5–5 s po judesio)", "{:.0f} %"),
                                  (axs[1], ata, "°", "Šuolis po šūvio stovint", "{:.2f}°")):
        ax.barh(y, v, height=0.6, color=cols, edgecolor="white", linewidth=2)
        for yi, val in zip(y, v):
            ax.text(val, yi, "  " + fmt.format(val), va="center", color=TEXT, fontsize=9)
        ax.set_yticks(y, labels)
        ax.set_xlim(0, max(v) * 1.25)
        _style(ax, ttl, unit, "")
        ax.grid(axis="y", visible=False)
    axs[1].text(1.0, -0.3, "LT1, LT2, LT5, Static įrašų medianos; „Tik Fire Hold“ = profilis su rotation=None, smoothing=None (dar neišbandytas).",
                transform=axs[1].transAxes, ha="right", color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig


def vietoje_grafikas(dp: pd.DataFrame):
    """Pagrindinis atsistatymo grafikas: kiek ramybės kadrų rodomas ginklas yra vietoje (< 0,25° ir < 3 mm nuo Raw),
    pagal laiką nuo paskutinio judesio. Raw = 100 % (atskaita)."""
    mid = {a: (a + b) / 2 for a, b in zip(LAIKO_RIBOS[:-1], LAIKO_RIBOS[1:])}
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    last = {}
    for p in ["Raw"] + PAKIBIMO_PROFILIAI:
        one = dp[dp.profilis == p]
        if one.empty:
            continue
        m = one.groupby("nuo_s")["vietoje"].mean() * 100
        x = [mid[a] for a in m.index]
        ax.plot(x, m.values, color=SPALVA[p], linewidth=2.5 if p == "Raw" else 2, zorder=3 if p == "Raw" else 2)
        ax.scatter(x, m.values, s=40, color=SPALVA[p], edgecolor="white", linewidth=1.5, zorder=4)
        last[p] = (x[-1], m.values[-1])
    ys = sorted(last.items(), key=lambda kv: kv[1][1])
    prev = -1e9
    for p, (xx, yy) in ys:
        prev = max(yy, prev + 6)
        ax.annotate(TRUMPAS[p], (xx, yy), xytext=(xx + 0.3, prev), textcoords="data", color=TEXT, fontsize=10, va="center")
    ax.set_xlim(0, 8.8)
    ax.set_ylim(-3, 105)
    _style(ax, "Ar rodomas ginklas ten, kur tikrasis? (ramybėje po judesio)", "Laikas nuo paskutinio judesio, s",
           "Kadrų, kai ginklas vietoje, %")
    ax.text(0, -0.2, f"„Vietoje“ = Shown nuo Raw < {SLENKSTIS_DEG}° (≈ 11 cm 25 m atstumu) ir < {SLENKSTIS_MM:g} mm. "
            "Ramybė: Raw < 8 °/s, be 1 s po šūvio. Visų bandymų įrašų vidurkis.", transform=ax.transAxes, color=TEXT2, fontsize=8)
    fig.tight_layout()
    return fig
