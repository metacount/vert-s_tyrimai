"""Sugeneruoja computerVision/profiliu_palyginimas.ipynb ir jį įvykdo.
Paleisti iš computerVision aplanko:  ..\\.venv\\Scripts\\python.exe make_palyginimas_nb.py
Prieš tai (klipai ir kadrų juostos):  ..\\.venv\\Scripts\\python.exe atsistatymas_klipai.py"""
import subprocess
import sys
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# Shooting Range 1.7.0-beta3: tracking profiliai, atsistatymas ir aplinka

**Klausimas:** kuris HK416 sekiklio profilis ir kokios sąlygos duoda geriausią šaudymo patirtį UnitedXR parodai.

**Duomenys:** 2026-12-03, maia-2001, PICO 4 Ultra + PBS, tikras HK416. Kiekvienas profilis paleistas per `sr-session.ps1` su Record Tracking (90 kadrų/s). **Raw** = ką mato PICO sekiklis (tikra ginklo padėtis), **Shown** = ką žaidėjas mato akiniuose po filtro.

| Bandymas | Laikas | Aplinka (pagal akinių video) | Profiliai |
|---|---|---|---|
| 2 | 14:28–14:37 | Shooting Range | Raw, 1stTest, Static, B4, B5, LT1, LT2 |
| 3 | 15:05–15:17 | Hub | Raw ×2, LT2 ×2, LT3, LT5, LT1, Static |
| 4 (C etapas) | 16:01–16:15 | Hub | LT5 ×4, LT2 ×4, Raw |
| 5 | 16:39–17:02 | Hub ir Shooting Range | LT2 ×3, LT5 ×2, Raw ×6 (dalis be šūvių: aplinkų palyginimas) |"""))

C.append(md("""## Santrauka

1. **Svarbiausia: ar ginklas atsistato ten, kur yra ranka.** Raw ramybėje visada „vietoje“ (< 0,25° ir < 3 mm nuo tikrosios padėties). **Visi išbandyti filtruoti profiliai** pirmas 5 s po judesio vietoje būna tik 0–7 % laiko. Jie laiko ~0,5–2° ir ~8–10 mm nuokrypį (1 skyrius). Tai sutampa su šaudytojo pojūčiu, kad Raw atsistato greičiausiai.
2. **Pakibimą sukuria `Steady Aim`** (mirties zona), iš dalies ir `Gyro Rotation`. Atatranką daugiausia slopina **`Gyro Fire Hold`**, ir jis atsistatymo nekenkia: jo išvestis vietoje ~100 % laiko, o šuolis po šūvio ~0,6° (Raw ~5°). Tai įvertinta iš įrašytų tarpinių etapų, tikru profiliu dar neišbandyta (2 skyrius).
3. **Fire Hold turi trikdį:** „frozen hold“ kartais užšaldo rodomą padėtį iki ~1 s, kol ranka pasislenka 0,1–1,5 m (3 skyrius). Raw šito neturi.
4. **Shooting Range apkrauna labiau nei Hub:** žaidimo kadras Hub 11,1 ms (90 fps), Shooting Range 11,7–14,3 ms (70–85 fps). Kai žaidimas nespėja 90 Hz, akiniai rodo pakartotinius kadrus: vaizdas trūkčioja ir vėluoja (4 skyrius).
5. **UnitedXR:** žr. rekomendaciją pabaigoje."""))

C.append(code("""%matplotlib inline
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from IPython.display import Image, Markdown, display
import palyginimas as P
plt.rcParams.update({"figure.dpi": 110, "font.size": 10})
pd.set_option("display.precision", 2)
A = Path("out/atsistatymas")
df = P.irasai()
g = P.suvestine(df)
dp = P.pakibimas_irasai()
et = P.etapai()
tr = P.trikdziai()
ap = P.aplinka_kadrai()"""))

# ---------- 1. atsistatymas ----------
C.append(md("""## 1. Atsistatymas: ar rodomas ginklas grįžta ten, kur ranka?

Imami visi ramybės kadrai (Raw lėčiau nei 8 °/s, ne arčiau kaip 1 s po šūvio), suskirstyti pagal laiką nuo paskutinio judesio (> 20 °/s). Raw išlyginamas 5 kadrų mediana, kad sekiklio šuoliai nebūtų laikomi nuokrypiu. Kampas tarp Raw ir Shown skaičiuojamas per kvaternionus. Sekimo trikdžiai (> 10°) neįskaičiuojami."""))
C.append(code("""P.vietoje_grafikas(dp); plt.show()
t = P.pakibimas_lentele(dp, "vietoje") * 100
display(t.round(0).style.format("{:.0f} %", na_rep="–").set_caption("Kadrų, kai ginklas vietoje, %"))"""))
C.append(md("""**Kaip skaityti:** Raw linija visada ties 100 %. Filtruoti profiliai pirmas kelias sekundes beveik niekada nebūna vietoje. Tik po 5–10 s ramybės LT1 pasiekia ~50 %, LT2/LT5 ~20 %, Static ~7 %. Šaudant tiek ramiai nestovima, todėl praktiškai **rodomas ginklas beveik visada šiek tiek ne ten, kur ranka**."""))
C.append(code("""P.pakibimas(dp); plt.show()
print("Kampas, °"); display(P.pakibimas_lentele(dp, "deg").round(2))
print("Padėtis, mm"); display(P.pakibimas_lentele(dp, "mm").round(1))"""))
C.append(md("""- **Kampas:** Static sustojus 3,5°, po 1–2 s dar ~2° (≈ 87 cm 25 m atstumu). LT2/LT5 ~0,7°, ir po kelių sekundžių lieka ~0,4–0,5°, kurie nebeišnyksta (telpa į 0,5° mirties zoną).
- **Padėtis:** visi filtruoti profiliai sustojus atsilieka ~10 mm (`deadZoneDistance` = 10 mm) ir pasiveja per 3–10 s (LT5 greičiausiai, `driftTime` 1,5 s).

### Pavyzdžiai iš bandymo 4 (Hub)

Kiekvienam profiliui ryškiausias sustojimas įraše, kurį dengia akinių video. Kairėje posūkis (Raw pilka, Shown mėlyna), dešinėje Shown nuokrypis nuo Raw. Kadrų juostoje matosi akinių vaizdas aplink sustojimą. Akinių vaizdas rodo tik Shown, todėl pakibimą įrodo grafikas, o vaizdas parodo, ką žaidėjas tuo metu matė."""))
C.append(code("""kl = pd.read_csv(A / "klipai.csv")
for nm in ["Raw", "LT2", "LT5"]:
    f = A / f"sustojimas_{nm}.png"
    if f.exists():
        display(Image(filename=str(f), width=900)); display(Image(filename=str(A / f"sustojimas_{nm}_kadrai.png"), width=900))
display(kl[kl.klipas.str.startswith("sustojimas")][["klipas", "profilis", "failas", "video", "video_s", "nuokrypis_sustojus_deg", "laikas_iki_vietos_s"]])"""))
C.append(md("Klipai (6 s, ±2,5 s aplink sustojimą): [sustojimas_Raw.mp4](out/atsistatymas/klipai/sustojimas_Raw.mp4), [sustojimas_LT2.mp4](out/atsistatymas/klipai/sustojimas_LT2.mp4), [sustojimas_LT5.mp4](out/atsistatymas/klipai/sustojimas_LT5.mp4)."))

# ---------- 2. etapai ----------
C.append(md("""## 2. Kuris filtro etapas sukelia pakibimą?

Profilis yra trijų etapų grandinė: **Gyro Fire Hold** (atatranka) → **Gyro Rotation** (giroskopo korekcija) → **Steady Aim** (mirties zona, lyginimas). Tracking įrašuose yra kiekvieno etapo išvestis. Jei vėlesnis etapas išjungiamas (`None`), žaidėjas mato ankstesnio etapo išvestį, todėl iš jau surinktų duomenų galima įvertinti profilį **be Steady Aim** ar **tik su Fire Hold**."""))
C.append(code("""P.etapai_grafikas(et, g.loc["Raw", "atatranka_deg"]); plt.show()
t = et.pivot_table(index="trumpas", columns="etapas", values=["vietoje_proc", "atatranka_deg"], aggfunc="median")
display(t.round(2))"""))
C.append(md("""- **Tik Fire Hold:** vietoje ~100 % laiko (kaip Raw), o šuolis po šūvio ~0,6° (Raw ~5°, 8 kartus mažiau).
- **Pridėjus Gyro Rotation:** vietoje lieka 53–81 % laiko (`correctionTime` 0,8 s palieka ~0,1° likutį).
- **Pridėjus Steady Aim:** vietoje 0 %, bet šuolis po šūvio dar mažesnis (0,2–0,5°) ir mažiau drebėjimo ramybėje.

Taigi **„Raw + Fire Hold“ profilis** (`rotation=None`, `smoothing=None`) turėtų atsistatyti kaip Raw ir neturėti didžiojo Raw šuolio po šūvio. Tai kol kas prognozė iš įrašų, ją reikia patikrinti tikru profiliu."""))

# ---------- 3. trikdžiai ----------
C.append(md("""## 3. Trikdžiai: Fire Hold „frozen hold“

Kai `Gyro Fire Hold` mano, kad sekiklis „šoktelėjo“, jis užšaldo rodomą padėtį (iki `frozenHoldMaxDuration` = 1,5 s). Skaičiuojamos atkarpos, kai rodoma padėtis nutolsta nuo Raw > 100 mm (be pirmų 3 s, kai sekiklis „pagauna“ ginklą):
- **po šuolio:** Raw tuo metu peršoko > 20 m/s (aplinkos įkėlimas ar sekiklio šuolis), užšaldymas suprantamas;
- **judant:** Raw judėjo įprastai, o filtras užšaldė tikrą rankos judesį. **Tai klaida**, kurią žaidėjas mato kaip „užstrigusį“ ginklą."""))
C.append(code("""t = tr[tr.trumpas != "Raw"].groupby("bandymas").agg(irasu=("failas", "size"), trikdziai_judant=("trikdziai_judant", "sum"),
     trikdziai_po_suolio=("trikdziai_po_suolio", "sum"), max_mm=("trikdzio_max_mm", "max"))
t["aplinka"] = t.index.map(lambda b: P.APLINKA_BANDYMO.get(b, "Hub ir Shooting Range"))
display(t.round(0))
display(tr[tr.trikdziai > 0][["bandymas", "trumpas", "failas", "trikdziai_judant", "trikdziai_po_suolio", "trikdzio_max_mm"]].round(0))
display(Image(filename=str(A / "trikdis.png"), width=650)); display(Image(filename=str(A / "trikdis_kadrai.png"), width=900))"""))
C.append(md("""Trikdžių judant daugiausia bandymuose 2 ir 5, Hub bandymuose 3–4 tik vienas. Bandyme 5 sekiklis apskritai buvo neramesnis: daugiau Raw šuolių ir Raw įrašuose. Video pavyzdys (bandymas 3, LT2, Hub): [trikdis_frozen_hold_LT2.mp4](out/atsistatymas/klipai/trikdis_frozen_hold_LT2.mp4). Kadruose užšaldymas sunkiai matyti, nes jis trunka ~0,3 s ir pasislinkimas mažas (~19 cm). Bandymo 5 didžiųjų trikdžių (iki 1,5 m) video nedengia.

„Raw + Fire Hold“ profilis šį trikdį paveldėtų. Galima jį sušvelninti mažesniu `frozenHoldMaxDuration` (pvz., 0,3 s) arba paklausti kūrėjo."""))

# ---------- 4. aplinka ----------
C.append(md("""## 4. Aplinka: Hub prieš Shooting Range

Žaidimo kadro laikas (`dt`) iš tracking įrašų. 90 Hz akiniams reikia ≤ 11,1 ms. Jei kadras ilgesnis, žaidimas nespėja: akiniai rodo seną kadrą (pakartotinį, pasuktą pagal galvą), todėl vaizdas trūkčioja ir vėluoja. Aplinka nustatyta pagal akinių video kadrus ir pagal Raw „teleportą“ aplinkos įkėlimo metu."""))
C.append(code("""t = ap.groupby(["aplinka", "saltinis"]).agg(irasu=("failas", "size"), sekundziu=("s", "sum"), kadras_ms=("kadras_ms", "median"),
     virs_12ms_proc=("virs_12ms_proc", "median"))
display(t.round(1))
P.aplinka_laiko_juosta(); plt.show()
display(Image(filename=str(A / "aplinka_kadrai.png"), width=900))"""))
C.append(md("""- **Hub:** kadras 11,1 ms, t. y. pastovūs 90 fps visuose bandymuose.
- **Shooting Range:** 11,7–14,3 ms (70–85 fps). Tame pačiame įraše perėjus iš Hub į Shooting Range kadras iškart pailgėja (16:57:40 ir 17:00:45 įrašai). Taip pat sutampa su šaudytojo pojūčiu, kad Shooting Range labiau vėluoja ir trūkčioja.
- Įraše 16:49:52 (LT5, aplinka nežinoma) paskutines 30 s kadras buvo **~25 ms (40 fps)**: tai rimtas strigimas.
- Akinių video stingimų (identiškų kadrų) patikimai išmatuoti negalima, nes akiniai seną kadrą perpiešia pagal galvos judesį.

Klipai: [aplinka_range_A.mp4](out/atsistatymas/klipai/aplinka_range_A.mp4) (Shooting Range), [aplinka_hub.mp4](out/atsistatymas/klipai/aplinka_hub.mp4) (Hub), [aplinka_perejimas_i_range.mp4](out/atsistatymas/klipai/aplinka_perejimas_i_range.mp4) (Hub → Shooting Range).

**Svarbu profilių palyginimui:** bandymas 2 vyko Shooting Range, bandymai 3–4 Hub. Static ir LT1 matuoti abiejose aplinkose, LT2/LT5 daugiausia Hub."""))

# ---------- 5. ankstesni profilių palyginimai ----------
C.append(md("""## 5. Filtruotų profilių palyginimas tarpusavyje

Šie rodikliai lygina profilius su Steady Aim tarpusavyje (kai kurie jų, pvz., drebėjimas ramybėje, yra Steady Aim privalumai). Atsistatymo (1 skyrius) jie neatspindi."""))
C.append(code("""cols = {"mirties_zona_deg": "Mirties zona °", "irasu": "Įrašų", "suviai": "Šūvių", "ramybe_s": "Ramybė s",
        "drebejimo_santykis": "Drebėjimas Shown/Raw", "nuokrypis_letai_deg": "Nuokrypis lėtai °", "stovi_letai_proc": "Prilimpa lėtai %",
        "nuokrypis_greitai_deg": "Nuokrypis greitai °", "atatranka_deg": "Atatranka stovint °", "atatranka_mm": "Atatranka stovint mm",
        "atatranka_judant_deg": "Atatranka judant °"}
t = g[list(cols)].rename(columns=cols).rename(index=P.TRUMPAS)
best = ["Drebėjimas Shown/Raw", "Nuokrypis lėtai °", "Prilimpa lėtai %", "Atatranka stovint °", "Atatranka stovint mm"]
filt = [i for i in t.index if i != "Raw"]
(t.style.format(precision=2, na_rep="–").format({"Įrašų": "{:.0f}", "Šūvių": "{:.0f}", "Ramybė s": "{:.0f}", "Mirties zona °": "{:.2g}"}, na_rep="–")
   .highlight_min(subset=pd.IndexSlice[filt, best], color="#cce3fd"))"""))
C.append(code("""P.kompromisas(df, g); plt.show()
P.mirties_zona(df); plt.show()
P.greitis(df); plt.show()
P.atatranka(g); plt.show()
P.pakartojamumas(df); plt.show()"""))
C.append(md("""- **Kompromisas:** Static ramiausias, bet lėtai judant atsilieka ~4,6°. LT2/LT5 atsilieka ~1,2–1,3°.
- **Mirties zona:** mažinant iki 0,5° nuokrypis ir „prilipimas“ mažėja; žemiau (LT3) nebegerėja.
- **Vėlavimas:** Static ~100 ms, LT ~30 ms.
- **Atatranka:** lyginami tik šūviai stovint, nes šaunant judant įsiskaičiuoja ir judesys (bandyme 4 judant iššauta ~46 % šūvių).
- **LT2 ir LT5 tarpusavyje matavimais nesiskiria** (ruožai persidengia)."""))

C.append(md("## 6. Visi įrašai"))
C.append(code("""cols_i = ["failas", "bandymas", "trumpas", "trukme_s", "shuviai", "suviai_judant", "ramybe_s", "drebejimo_santykis",
          "nuokr_15_40", "stovi_15_40", "atatranka_stovint_raw_deg", "atatranka_stovint_deg", "atatranka_judant_deg"]
x = df[cols_i].merge(tr[["failas", "trikdziai_judant", "kadras_ms"]], on="failas", how="left")
x["aplinka"] = x.bandymas.map(P.APLINKA_BANDYMO).fillna("Hub / Range")
x.rename(columns={"trumpas": "profilis"}).sort_values(["profilis", "bandymas"]).style.format(precision=2, na_rep="–").hide(axis="index")"""))

C.append(md("""## Rekomendacija UnitedXR

**1. Profilis: prioritetas atsistatymui, kaip Raw.** Duomenys ir pojūtis sutampa: Raw vienintelis visada rodo ginklą ten, kur ranka. Visi Steady Aim profiliai laiko 0,5–2° ir ~1 cm nuokrypį.

| Variantas | Atsistatymas | Šuolis po šūvio | Rizika |
|---|---|---|---|
| **Raw** (išbandytas) | 100 % | ~5°, ~21 mm | atatranka ir sekiklio drebėjimas matomi |
| **Raw + Fire Hold** (naujas, siūlomas) | ~100 % (prognozė) | ~0,6° (prognozė) | „frozen hold“ trikdžiai; reikia išbandyti |
| LT2 / LT5 | 0–7 % | 0,3–0,5° | pakimba ~0,5°, ~1 cm |

**Siūlau:** dar prieš parodą išbandyti **Raw + Fire Hold** (2–3 sesijos Hub, 2–3 Shooting Range). Jei atsistatymas ir pojūtis bus kaip Raw, o šuolis mažas, rinktis jį. Jei trikdys pasirodys, išbandyti su `frozenHoldMaxDuration` 0,3 s. Jei laiko nebus, **Raw** yra saugus pasirinkimas, kurį jau patvirtino ir pojūčiai, ir duomenys.

**2. Aplinka: užtikrinti 90 fps.** Shooting Range dabar dirba ~70–85 fps, todėl vaizdas trūkčioja ir vėluoja nepriklausomai nuo profilio. Reikia pabandyti mažesnę grafikos kokybę (`shared.quality.generalQuality`) ir pamatuoti `dt`, arba paklausti kūrėjo, kas Shooting Range aplinkoje apkrauna GPU. Jei 90 fps pasiekti nepavyks, parodai verta rinktis lengvesnę aplinką.

**3. Klausimai kūrėjui:** „frozen hold“ suveikia įprasto judesio metu; Steady Aim likutis neišnyksta per `driftTime`; iš ko skaičiuojama kulka (Shown ar Raw); Shooting Range kadro laikas.

**Apribojimai:** vienas šaudytojas; „Raw + Fire Hold“ tik prognozė iš tarpinių etapų; aplinkos nustatytos pagal video tik dalyje įrašų; beta build'as."""))

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).with_name("profiliu_palyginimas.ipynb")
nbf.write(nb, out)
print("Įrašyta:", out)
subprocess.run([sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                "--ExecutePreprocessor.timeout=1800", str(out)], check=True)
print("Įvykdyta:", out)
