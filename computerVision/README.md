# computerVision: vaizdo ir įvykių sujungimas

Sujungia vieno bandymo duomenis į vieną UTC laiko ašį ir matuoja vėlinimus:

| Šaltinis | Failas | Laikas |
|---|---|---|
| Ginklo paketai | `data/gun/<bandymas>/gun_events.csv` (`tools/pcap_tool.py gunevents`) | VM laikrodis (pktmon) |
| VM vaizdas | `data/gun/<bandymas>/video_vm.mp4` | VM laikrodis: pirmas kadras = gdigrab `start:` iš `ffmpeg_vm.log` |
| V4 tracking | `data/sr_tracking/*_HK416.csv` (`firing` stulpelis) | Unity laikas; į UTC sulygiuojamas pagal VM žybsnius |
| Akinių vaizdas | `data/video/akiniai/*.mp4` | akinių laikrodis; sulygiuojamas pagal žybsnius |

## Naudojimas

```
pip install opencv-python numpy pandas matplotlib
cd computerVision
python analyze.py 20261202-151919
```

Akinių įrašas ir V4 tracking failas randami automatiškai pagal laiką (arba `--hmd`, `--tracking`).
Kadrų signalai skaičiuojami vieną kartą (`signals.py`, ~1–2 min. vienam video) ir saugomi `out/<bandymas>/*_signals.csv`.

Rezultatai `out/<bandymas>/` (ne git'e):
- `summary.md`: pagrindiniai skaičiai;
- `timeline.csv`: visi įvykiai su `utc_ms` ir `t_s` (nuo ginklo įrašo pradžios);
- `suviu_poros.csv`: kiekvienas ginklo „shot“ paketas su jį atitinkančiu V4 šūviu;
- `timeline.png`, `latency.png`.

## Tracking profilių palyginimas (`profiles.py`)

```
python profiles.py ../ShootingRange/data/sr_tracking/v170b3 out/profiliai_170b3
```
Kiekvienam V4 TrackingRecordings įrašui (profilis iš `_summary.txt`): drebėjimas ramybėje, vėlinimas ir nuokrypis judant, „prilipimas“ (mirties zona), atatrankos šuolis po šūvio (kampas ir padėtis). Fazės (ramybė, judesys, šūviai) nustatomos automatiškai pagal Raw kampinį greitį. Testo tvarka: `ShootingRange/docs/vm2001-darbo-eiga.md` 9 skyrius.

## Sesijų rinkinys su akinių video (`sesijos.py`)

```
python sesijos.py 20261203-14 ../ShootingRange/data/video/akiniai/ScreenRecording_2026.12.03-13.28.51.mp4 out/sesijos_20261203
```
`sr-session.ps1` sesijoms (`data/sr_sessions/<prefiksas>*`): akinių žybsniai sulygiuojami su V4 šūviais (bendras poslinkis, tada patikslinama kiekvienai sesijai), akinių srauto kokybė sesijos metu, kadrai aplink pavienį šūvį kiekvienam profiliui (`kadrai_po_suvio.png`), klipas kiekvienai sesijai (`klipai/NN_<profilis>_<sesija>.mp4`, ffmpeg be perkodavimo). Prieš tai: `python tools/pcap_tool.py gunevents <sesija>/gun`.

## Ar šuolis po šūvio tikras (`imu_vs_raw.py`)

```
python imu_vs_raw.py ../ShootingRange/data/sr_tracking/v170b3_bandymas2 out/profiliai_170b3_b2/imu_vs_raw.csv
```
Lygina PICO sekiklio (`Raw`) ir ginklo IMU (`HK_IMU_RX/RY/RZ` kvaternionas) pasisukimo dydį po pavienių šūvių (0–800 ms). Pirmiausia patikrina, ar IMU ir Raw sutampa toli nuo šūvių. Rezultatas: `ShootingRange/docs/tyrimas-tracking-profiliai.md` 8 skyrius.

## Notebook su grafikais (`profiliai_imu.ipynb`)

Generuojamas `python make_profiliai_nb.py`, paleidžiamas `jupyter nbconvert --to notebook --execute --inplace profiliai_imu.ipynb`
(kitiems duomenims pakeisti `SRC` pirmame kodo langelyje). Skyriai: A „prilipimas“, B atsilikimas pagal greitį,
C mirties zonos kompromisas, D atatranka, E ginklo IMU prieš sekiklį.

## Profilių apžvalga (`profiliu_palyginimas.ipynb`)

```
python make_palyginimas_nb.py
```
Sugeneruoja ir įvykdo apžvalgą: bandymai 2+3 kartu (`palyginimas.py`: duomenys ir grafikai). Suvestinės lentelė, kompromisas
ramybė prieš sekimą, mirties zonos dydis, nuokrypis pagal greitį, atatranka, pakartojamumas, akinių kadrai po šūvio, išvados.

Papildomai prieš generuojant: `python atsistatymas_klipai.py` (klipai, kadrų juostos ir sustojimų grafikai į `out/atsistatymas/`).
Notebook'e: atsistatymas po judesio (ar Shown grįžta ten, kur Raw), filtro etapų palyginimas (profilis be Steady Aim iš įrašytų
tarpinių etapų), Fire Hold „frozen hold“ trikdžiai, žaidimo kadro laikas Hub prieš Shooting Range.

## Akinių video aplinka ir stingimai (`video_aplinka.py`)

```
python video_aplinka.py ../ShootingRange/data/video/akiniai/<video>.mp4 out/aplinka/<video>.csv
```
Kiekvienam kadrui: tikras laikas (pts), „dangaus“ dalis viršuje (Hub arena), šviesumas, skirtumas nuo ankstesnio kadro, identiškas kadras.
Pastaba: akiniai seną kadrą perpiešia pagal galvos judesį, todėl srauto strigimai identiškais kadrais matosi tik iš dalies.

## Kaip veikia

1. **Kadrų signalai** (`signals.py`): kadras sumažinamas iki 160 px; skaičiuojamas šviesumas, „šiltumas“ `max(0, (R+G)/2 − B)` (žybsnis geltonas), judesys (|kadras − ankstesnis|) ir šiltumas 4×4 langeliuose (atsparu uždengtoms vietoms, pvz., V4 Settings langui VM vaizde).
2. **Žybsniai**: vieno kadro šiltumo šuolis virš 0,5 s slenkančios medianos bent viename langelyje (VM ≥ 8, akiniai ≥ 12).
3. **Sulygiavimas**:
   - VM ↔ ginklo paketai: tas pats VM laikrodis, poslinkio nereikia;
   - V4 tracking ↔ VM: ieškomas poslinkis (±2 s), kuriam daugiausia V4 šūvių pradžių sutampa su VM žybsniais (±20 ms);
   - akiniai ↔ V4: tas pats su akinių žybsniais (±3 s).
4. **Poros**: ginklo paketai ir V4 šūviai suskirstomi į serijas (tarpas > 400 ms) ir poruojami pagal eilės numerį serijoje.

## Apribojimai

- **Akinių vėlinimo absoliučiai išmatuoti negalima.** Akinių laikrodis nesinchronizuotas su VM (MP4 laikas sekundžių tikslumu), todėl rastas poslinkis = laikrodžio paklaida + transliacijos ir įrašymo vėlinimas. Matuojama tik sklaida (jitter). Absoliučiam vėlinimui reikia išorinės atskaitos (pvz., 240 fps kamera, filmuojanti ekraną ir akinių lęšį) arba PBS statistikos.
- **Žybsnis matomas ne kiekviename šūvyje**: žybsnis trunka ~1 žaidimo kadrą, o VM įrašas 60 fps, akinių 30 fps, todėl dalis žybsnių nepatenka į įrašą (VM ~2/3, akiniai ~1/3).
- **Klaidingi žybsniai** atsiranda greito judesio metu (staigus vaizdo pokytis). Vėlinimams naudojami tik žybsniai, sutampantys su V4 šūviais.
- VM vaizdo didžiąją dalį dengė V4 Settings langas (2026-12-02 bandymas). Kitą kartą jį uždaryti.

## Ataskaita: Hub prieš Shooting Range (`ataskaita_aplinka.py`)

```
python ataskaita_aplinka.py
```
Sukuria `out/ataskaita_aplinka/` (persiunčiamas aplankas): `index.html`, grafikai, perkoduoti klipai be garso (Shooting Range | Hub greta,
perėjimas Hub → Shooting Range su kadro laiko grafiku), `irasai.csv`. Pagrindinis matas: žaidimo kadro laikas („dt (ms)“) pagal aplinką.
