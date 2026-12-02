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
