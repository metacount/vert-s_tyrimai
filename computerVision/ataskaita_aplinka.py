"""Ataskaita: Hub prieš Shooting Range (žaidimo kadro laikas, trikdžiai, akinių video).

  python ataskaita_aplinka.py

Rezultatas out/ataskaita_aplinka/ (index.html + grafikai + klipai). Aplanką galima persiųsti visą.
Klipai perkoduojami iš akinių video (960 px, h264, be garso), kad būtų nedideli ir rodomi naršyklėje.
"""
import html
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import palyginimas as P
from profiles import pos

HERE = Path(__file__).resolve().parent
VID = HERE.parent / "ShootingRange" / "data" / "video" / "akiniai"
OUT = HERE / "out" / "ataskaita_aplinka"
HUB, RANGE = "Hub", "Shooting Range"
C = P.SPALVA_APLINKA
VIDEO = "ScreenRecording_2026.12.03-15.56.19.mp4"   # 16:56:18–16:59:56, Raw profilis
PEREJIMAS_IRASAS = "2026-12-03_16-57-40_HK416.csv"  # pradžia 16:57:40, video 16:56:18 → video t = tracking t + 82 s
POSLINKIS = 82
PEREJIMAS_VIDEO = (145, 40)                          # video 145–185 s
# Aplinka klipe pagal akinių vaizdą (video s): dangus iki ~163 s, nuo ~164 s Shooting Range takai
PEREJIMAS_APLINKA = [(145, 163, HUB), (164, 185, RANGE)]


def encode(src_t, dur, out, vf="crop=iw/2:ih/2,scale=960:-2"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{src_t}", "-i", str(VID / VIDEO), "-t", f"{dur}",
                    "-vf", vf, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(out)], check=True)


def side_by_side(t_range, t_hub, dur, out):
    """Shooting Range kairėje, Hub dešinėje, tas pats ilgis."""
    subprocess.run(["ffmpeg", "-v", "error", "-y",
                    "-ss", f"{t_range}", "-t", f"{dur}", "-i", str(VID / VIDEO),
                    "-ss", f"{t_hub}", "-t", f"{dur}", "-i", str(VID / VIDEO),
                    "-filter_complex", "[0:v]crop=iw/2:ih/2,scale=640:-2[a];[1:v]crop=iw/2:ih/2,scale=640:-2[b];"
                                       "[a][b]hstack=inputs=2[v]",
                    "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(out)], check=True)


def irasai_aplinkoje() -> pd.DataFrame:
    """Kiekvienas įrašas (arba bandymo 5 atkarpa) su žinoma aplinka: kadro laikas ir efektyvūs fps (be pirmų 3 s)."""
    rows = []
    for nr, a in P.APLINKA_BANDYMO.items():
        for csv in sorted(P.BANDYMAI[nr].glob("*_HK416.csv")):
            df = pd.read_csv(csv, sep=";", usecols=["time (s)", "dt (ms)"])
            t = df["time (s)"].to_numpy(float) - df["time (s)"].iloc[0]
            rows.append({"aplinka": a, "bandymas": nr, "irasas": csv.name[11:19], "dt": df["dt (ms)"].to_numpy(float)[t > 3]})
    for f, seg in P.APLINKA_ATKARPOS.items():
        df = pd.read_csv(P.BANDYMAI[5] / f, sep=";", usecols=["time (s)", "dt (ms)"])
        t = df["time (s)"].to_numpy(float) - df["time (s)"].iloc[0]
        for a0, a1, a, _ in seg:
            m = (t >= a0) & (t < a1)
            rows.append({"aplinka": a, "bandymas": 5, "irasas": f"{f[11:19]} ({a0}–{a1} s)", "dt": df["dt (ms)"].to_numpy(float)[m]})
    for r in rows:
        d = r.pop("dt")
        r.update({"trukme_s": d.sum() / 1000, "kadras_med_ms": np.median(d), "fps": 1000 / d.mean(),
                  "virs_12ms_proc": 100 * np.mean(d > 12), "virs_20ms_proc": 100 * np.mean(d > 20), "_dt": d})
    return pd.DataFrame(rows)


def suvestine(ir: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for a in (HUB, RANGE):
        d = np.concatenate(ir.loc[ir.aplinka == a, "_dt"].to_list())
        fps = 1000 / d.mean()
        rows.append({"Aplinka": a, "Įrašų / atkarpų": int((ir.aplinka == a).sum()), "Trukmė, min": d.sum() / 60000,
                     "Kadro laikas (mediana), ms": np.median(d), "Vidutiniai fps": fps,
                     "Negautų naujų kadrų per s (iš 90)": 90 - fps, "Kadrų > 12 ms, %": 100 * np.mean(d > 12),
                     "Kadrų > 20 ms, %": 100 * np.mean(d > 20)})
    return pd.DataFrame(rows)


def grafikas_fps(ir: pd.DataFrame, out):
    """Kiekvieno įrašo vidutiniai fps, sugrupuota pagal aplinką."""
    fig, ax = plt.subplots(figsize=(9, 3.6))
    rng = np.random.default_rng(1)
    for k, a in enumerate((RANGE, HUB)):
        s = ir[ir.aplinka == a]
        y = k + rng.uniform(-0.15, 0.15, len(s))
        ax.scatter(s.fps, y, s=60, color=C[a], edgecolor="white", linewidth=1.5, zorder=3)
        med = float(np.median(s.fps))
        ax.plot([med, med], [k - 0.3, k + 0.3], color=P.TEXT, linewidth=2, zorder=4)
        ax.text(med, k + 0.36, f"mediana {med:.1f} fps", ha="center", va="bottom", color=P.TEXT, fontsize=9)
    ax.axvline(90, color=P.TEXT2, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(90, 1.75, " 90 fps = akinių ekrano dažnis", color=P.TEXT2, fontsize=8, va="center")
    ax.set_yticks([0, 1], [f"{RANGE}\n({(ir.aplinka == RANGE).sum()})", f"{HUB}\n({(ir.aplinka == HUB).sum()})"])
    ax.set_ylim(-0.5, 1.9)
    ax.set_xlim(min(70, ir.fps.min() - 1), 92)
    P._style(ax, "Žaidimo fps kiekviename įraše", "vidutiniai fps (iš „dt (ms)“ tracking įraše)", "")
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    plt.close(fig)


def grafikas_perejimas(out):
    """Kadro laikas tame pačiame Raw įraše, kai iš Hub pereinama į Shooting Range. X ašis = klipo laikas."""
    df = pd.read_csv(P.BANDYMAI[5] / PEREJIMAS_IRASAS, sep=";", usecols=["time (s)", "dt (ms)"])
    t = df["time (s)"].to_numpy(float) - df["time (s)"].iloc[0]
    v0, dur = PEREJIMAS_VIDEO
    tk = t + POSLINKIS - v0                 # klipo laikas
    m = (tk >= 0) & (tk <= dur)
    dt = df["dt (ms)"].to_numpy(float)
    s = pd.Series(dt[m]).groupby((tk[m] // 0.5).astype(int)).median()
    fig, ax = plt.subplots(figsize=(9, 3.4))
    for a0, a1, a in PEREJIMAS_APLINKA:
        ax.axvspan(a0 - v0, min(a1 - v0, dur), color=C[a], alpha=0.14, linewidth=0)
        ax.text((a0 + min(a1, v0 + tk[m].max())) / 2 - v0, 15.6, a, ha="center", color=P.TEXT, fontsize=10)
    ax.plot(s.index * 0.5 + 0.25, s.values, color=P.TEXT, linewidth=2)
    ax.axhline(1000 / 90, color=P.TEXT2, linewidth=1)
    ax.text(dur, 1000 / 90, "11,1 ms = 90 fps ", ha="right", va="top", color=P.TEXT2, fontsize=8)
    ax.set_xlim(0, dur)
    ax.set_ylim(10.5, 16.2)
    P._style(ax, "Kadro laikas klipe „perėjimas“: Hub → Shooting Range (0,5 s mediana)", "s nuo klipo pradžios", "kadras, ms")
    ax.text(0, -0.3, "Aplinka pagal akinių vaizdą. Tracking įrašas baigiasi ~38 s. Video ir tracking laikas sulygintas pagal failų vardus (±1 s).",
            transform=ax.transAxes, color=P.TEXT2, fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    plt.close(fig)


def trikdziai_aplinkoje() -> pd.DataFrame:
    """Fire Hold „frozen hold“ trikdžiai filtruotuose profiliuose pagal aplinką (Raw jų neturi, todėl neįtraukiamas)."""
    tr = P.trikdziai()
    tr = tr[tr.trumpas != "Raw"].copy()
    tr["aplinka"] = tr.bandymas.map({**P.APLINKA_BANDYMO, 5: "nenustatyta (bandymas 5)"})
    tr["min"] = [len(pd.read_csv(P.BANDYMAI[b] / f, sep=";", usecols=["dt (ms)"])) / 90 / 60 for b, f in zip(tr.bandymas, tr.failas)]
    g = tr.groupby("aplinka", sort=False).agg(irasu=("failas", "size"), min=("min", "sum"), judant=("trikdziai_judant", "sum"),
                                               po_ikelimo=("trikdziai_po_suolio", "sum"), max_mm=("trikdzio_max_mm", "max"))
    g["judant_per_min"] = g.judant / g["min"]
    return g.reset_index()


def lentele(df: pd.DataFrame, fmt: dict) -> str:
    h = "".join(f"<th>{html.escape(c)}</th>" for c in df.columns)
    body = ""
    for _, r in df.iterrows():
        cells = ""
        for c in df.columns:
            v = r[c]
            s = fmt[c].format(v) if c in fmt else str(v)
            cells += f'<td class="{"num" if isinstance(v, (int, float, np.number)) else ""}">{html.escape(s).replace(".", ",") if isinstance(v, (float, np.floating)) else html.escape(s)}</td>'
        body += f"<tr>{cells}</tr>"
    return f"<table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("klipai...")
    side_by_side(4, 124, 15, OUT / "palyginimas_range_hub.mp4")
    encode(2, 18, OUT / "shooting_range.mp4")
    encode(120, 20, OUT / "hub.mp4")
    encode(*PEREJIMAS_VIDEO, OUT / "perejimas_hub_i_range.mp4")
    shutil.copy(HERE / "out" / "atsistatymas" / "aplinka_kadrai.png", OUT / "kadrai.png")

    print("duomenys...")
    ir = irasai_aplinkoje()
    sv = suvestine(ir)
    grafikas_fps(ir, OUT / "fps_irasai.png")
    grafikas_perejimas(OUT / "perejimas.png")
    tg = trikdziai_aplinkoje()
    ir.drop(columns="_dt").to_csv(OUT / "irasai.csv", index=False)
    print(sv.round(2).to_string())
    print(tg.round(2).to_string())

    hub, rng = sv.set_index("Aplinka").loc[HUB], sv.set_index("Aplinka").loc[RANGE]
    t_sv = lentele(sv, {"Trukmė, min": "{:.1f}", "Kadro laikas (mediana), ms": "{:.1f}", "Vidutiniai fps": "{:.1f}",
                        "Negautų naujų kadrų per s (iš 90)": "{:.1f}", "Kadrų > 12 ms, %": "{:.0f}", "Kadrų > 20 ms, %": "{:.2f}"})
    tg2 = tg.rename(columns={"aplinka": "Aplinka", "irasu": "Įrašų", "min": "Trukmė, min", "judant": "Užšalimai judant",
                             "po_ikelimo": "Po aplinkos įkėlimo", "max_mm": "Didžiausias, mm", "judant_per_min": "Užšalimų judant per min"})
    t_tr = lentele(tg2, {"Trukmė, min": "{:.1f}", "Didžiausias, mm": "{:.0f}", "Užšalimų judant per min": "{:.2f}"})
    ir2 = ir.drop(columns="_dt").rename(columns={"aplinka": "Aplinka", "bandymas": "Bandymas", "irasas": "Įrašas",
                                                 "trukme_s": "Trukmė, s", "kadras_med_ms": "Kadras (med.), ms", "fps": "fps",
                                                 "virs_12ms_proc": "> 12 ms, %", "virs_20ms_proc": "> 20 ms, %"})
    t_ir = lentele(ir2, {"Trukmė, s": "{:.0f}", "Kadras (med.), ms": "{:.2f}", "fps": "{:.1f}", "> 12 ms, %": "{:.0f}",
                         "> 20 ms, %": "{:.2f}"})

    page = TEMPLATE.format(
        hub_fps=f"{hub['Vidutiniai fps']:.1f}".replace(".", ","), rng_fps=f"{rng['Vidutiniai fps']:.1f}".replace(".", ","),
        hub_miss=f"{hub['Negautų naujų kadrų per s (iš 90)']:.1f}".replace(".", ","),
        rng_miss=f"{rng['Negautų naujų kadrų per s (iš 90)']:.1f}".replace(".", ","),
        hub_12=f"{hub['Kadrų > 12 ms, %']:.0f}", rng_12=f"{rng['Kadrų > 12 ms, %']:.0f}",
        hub_min=f"{hub['Trukmė, min']:.0f}", rng_min=f"{rng['Trukmė, min']:.0f}",
        t_sv=t_sv, t_tr=t_tr, t_ir=t_ir)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print("->", OUT / "index.html")


TEMPLATE = """<!DOCTYPE html>
<html lang="lt"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Shooting Range 1.7.0-beta3: Hub prieš Shooting Range</title>
<style>
body{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#1f2328;max-width:980px;margin:2rem auto;padding:0 1rem;line-height:1.5}}
h1{{font-size:1.6rem;margin-bottom:.2rem}} h2{{font-size:1.2rem;margin-top:2.2rem;border-bottom:1px solid #e5e7eb;padding-bottom:.3rem}}
.sub{{color:#59636e;margin-top:0}} .note{{color:#59636e;font-size:.9rem}}
.kpi{{display:flex;gap:1rem;flex-wrap:wrap;margin:1rem 0}} .kpi div{{flex:1;min-width:200px;border:1px solid #e5e7eb;border-radius:8px;padding:.8rem 1rem}}
.kpi b{{display:block;font-size:1.6rem}} .kpi span{{color:#59636e;font-size:.9rem}}
.hub{{border-left:4px solid #257de0!important}} .rng{{border-left:4px solid #f47230!important}}
table{{border-collapse:collapse;font-size:.88rem;margin:.6rem 0;width:100%}} th,td{{border-bottom:1px solid #e5e7eb;padding:.3rem .5rem;text-align:left}}
th{{color:#59636e;font-weight:600}} td.num{{text-align:right;font-variant-numeric:tabular-nums}}
video,img{{max-width:100%;border-radius:6px}} figure{{margin:1rem 0}} figcaption{{color:#59636e;font-size:.88rem}}
details{{margin:1rem 0}}
</style></head><body>
<h1>Hub ir Shooting Range aplinkų palyginimas</h1>
<p class="sub">Shooting Range 1.7.0-beta3 · HK416 · PICO 4 Ultra per PICO Business Streaming · bandymai 2026-12-03</p>

<h2>Išvada</h2>
<p><b>Hub aplinkoje žaidimas laikosi 90 fps, Shooting Range aplinkoje ne.</b> Akinių ekranas atsinaujina 90 kartų per sekundę.
Shooting Range aplinkoje žaidimas kas sekundę nespėja pateikti apie {rng_miss} naujų kadrų. Tada akiniai rodo pakartotinį kadrą,
todėl judesys trūkčioja, o ginklas ir aplinka vėluoja. Hub aplinkoje tokių kadrų tik apie {hub_miss} per sekundę.</p>
<div class="kpi">
<div class="hub"><span>Hub ({hub_min} min įrašų)</span><b>{hub_fps} fps</b><span>{hub_12} % kadrų ilgesni nei 12 ms</span></div>
<div class="rng"><span>Shooting Range ({rng_min} min įrašų)</span><b>{rng_fps} fps</b><span>{rng_12} % kadrų ilgesni nei 12 ms</span></div>
</div>
<p>Skirtumas pastovus: <b>visuose</b> Shooting Range įrašuose fps mažesni nei <b>bet kuriame</b> Hub įraše (žr. grafiką žemiau).
Tame pačiame įraše perėjus iš Hub į Shooting Range kadro laikas pailgėja iškart, todėl tai lemia aplinka, o ne profilis ar sesija.</p>

<h2>1. Vaizdas: Shooting Range ir Hub greta</h2>
<figure><video src="palyginimas_range_hub.mp4" controls muted loop playsinline></video>
<figcaption>Kairėje Shooting Range, dešinėje Hub. Abu iš to paties akinių įrašo (16:56–17:00, Raw profilis), po 15 s.</figcaption></figure>
<figure><img src="kadrai.png" alt="Akinių video kadrai: Shooting Range ir Hub"><figcaption>Kadrai iš to paties video: aplinka nustatyta pagal vaizdą.</figcaption></figure>

<h2>2. Perėjimas iš Hub į Shooting Range</h2>
<figure><video src="perejimas_hub_i_range.mp4" controls muted playsinline></video><figcaption>Raw profilis, 40 s: ~18 s Hub, tada Shooting Range.</figcaption></figure>
<figure><img src="perejimas.png" alt="Kadro laikas perėjimo metu"><figcaption>Kadro laikas iš to paties įrašo tracking failo („dt (ms)“), sulygintas su klipu.
Hub aplinkoje kreivė guli ant 90 fps linijos; vos pasikeitus vaizdui į Shooting Range kadras pailgėja iki 12–14 ms (70–85 fps).</figcaption></figure>

<h2>3. Visi įrašai</h2>
<figure><img src="fps_irasai.png" alt="fps kiekviename įraše pagal aplinką"><figcaption>Vienas taškas = vienas įrašas (arba įrašo atkarpa su žinoma aplinka).</figcaption></figure>
{t_sv}
<p class="note">„Negautų naujų kadrų per s“ = 90 − vidutiniai fps: kiek kartų per sekundę akiniai neturi naujo žaidimo kadro.
Labai ilgi kadrai (&gt; 20 ms) abiejose aplinkose reti, todėl Shooting Range problema yra ne pavieniai strigimai, o nuolat per lėtas kadras.</p>

<h2>4. Ginklo užšalimai (Fire Hold „frozen hold“)</h2>
<p>Filtruotuose profiliuose rodomas ginklas kartais iki ~1 s užšąla, nors ranka juda (iki 1,5 m nuo tikros padėties).
Bandyme 2 (Shooting Range) jų buvo daugiau nei bandymuose 3–4 (Hub), bet bandyme 5 daug užšalimų buvo ir įrašuose, kurių kadro laikas
atitinka Hub. Todėl <b>šių užšalimų aplinka nepaaiškina</b>: tai atskira Fire Hold klaida. Raw profilis užšalimų neturi.</p>
{t_tr}
<p class="note">„Po aplinkos įkėlimo“ = užšalimas prasidėjo kartu su Raw šuoliu (&gt; 20 m/s), kai įkeliama aplinka. Bandymo 5 įrašų aplinka
video nepatvirtinta (vienas akinių įrašas sugadintas), todėl jie atskirai.</p>

<h2>Ką siūlome</h2>
<ul>
<li>Parodai naudoti <b>Hub</b> aplinką arba pasiekti, kad Shooting Range laikytųsi 90 fps (mažesnė grafikos kokybė, lengvesnė scena).</li>
<li>Kūrėjui: kas Shooting Range scenoje apkrauna kadrą (apšvietimas, šešėliai, objektų kiekis) ir ar yra kokybės nustatymas, kuris jį sumažina.</li>
<li>Tikrinti dar kartą su tuo pačiu profiliu ir Shooting Range / Hub pakaitomis (pvz., po 1 min), kad abi aplinkos būtų tomis pačiomis sąlygomis.</li>
</ul>

<h2>Kaip matuota ir ribos</h2>
<ul>
<li>Kadro laikas: stulpelis „dt (ms)“ Shooting Range tracking įrašuose (kiekvienas žaidimo kadras); pirmos 3 s praleidžiamos.</li>
<li>Aplinka: bandymas 2 Shooting Range, bandymai 3–4 Hub (patikrinta akinių video), bandyme 5 tik video ar aplinkos įkėlimo patvirtintos atkarpos.</li>
<li>Akinių įrašas yra 30 fps, o akiniai pakartotinius kadrus perpiešia pagal galvos judesį, todėl video trūkčiojimą parodo tik iš dalies.
Pagrindinis įrodymas yra kadro laikas, video jį iliustruoja.</li>
<li>Galutinio vėlinimo (nuo judesio iki vaizdo akiniuose) išmatuoti negalime: tam reikia išorinės kameros. Matuojamas žaidimo kadro laikas,
prie kurio dar prisideda transliacija.</li>
<li>Vienas žaidėjas, viena VM (maia-2001), viena diena. Shooting Range įrašų mažiau (~{rng_min} min) nei Hub (~{hub_min} min).</li>
</ul>

<details><summary>Visų įrašų lentelė</summary>{t_ir}</details>
<p class="note">Atskiri klipai: <a href="shooting_range.mp4">shooting_range.mp4</a> · <a href="hub.mp4">hub.mp4</a> ·
<a href="perejimas_hub_i_range.mp4">perejimas_hub_i_range.mp4</a> · duomenys <a href="irasai.csv">irasai.csv</a></p>
</body></html>
"""

if __name__ == "__main__":
    main()
