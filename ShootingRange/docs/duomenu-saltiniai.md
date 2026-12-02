# Shooting Range V4: duomenų šaltiniai

Konfigūracija: **Shooting Range V4 + PICO Business Streaming (PBS) + tikras HK416 ginklas**, testinė stotis `maia-2001` (172.16.43.175), akiniai PICO 4 Ultra.

## Grandinė

```
Ginklas (gaidukas, dėtuvė) ──UDP multicast 239.0.0.222:5005──► V4 žaidimas (maia-2001)
PICO sekikliai + akiniai ──────────────PBS───────────────────► V4 žaidimas
V4 atvaizduoja kadrą ──► PBS koduoja ──► Wi-Fi ──► PICO 4 Ultra rodo kadrą ──► akis
```

## Šaltiniai

| # | Šaltinis | Ką duoda | Kaip renkame | Dažnis | Būsena |
|---|---|---|---|---|---|
| 1 | Ginklo tinklo paketai | Šūviai, dėtuvių keitimas ir kt. su tiksliu laiku | `pktmon` (Windows įrankis, pasyvus) → pcapng | Pagal įvykį | Pradedama: reikia iššifruoti protokolą |
| 2 | `Player.log` | Žaidimo pranešimai, įrenginiai, klaidos | Žurnalo sekimas su UTC laiko žyme kiekvienai eilutei | Pagal įvykį | Planuojama |
| 3 | PICO Business Streaming | Transliavimo nustatymai, galbūt statistika ir žurnalai | Išnagrinėti po įdiegimo (`pbs-inspect.ps1`) | ? | Neištirta |
| 4 | maia-2001 GPU | GPU ir NVENC apkrova, atmintis, temperatūra | `nvidia-smi --query-gpu=... -lms 1000` → CSV | 1 s | Planuojama |
| 5 | maia-2001 tinklas | Išsiunčiamas srautas (faktinis bitų srautas) | `typeperf` tinklo plokštės skaitikliai | 1 s | Planuojama |
| 6 | PICO akiniai | Wi-Fi RSSI ir ryšio greitis, gaunamas srautas, temperatūros, baterija | vr-metrics-exporter → Mimir | 15 s (tyrimams 1 s) | Veikia |
| 7 | Vaizdas akiniuose | Ką mato žmogus, su srauto artefaktais | PICO ekrano įrašymas arba `scrcpy` per USB | 72–90 fps | Instrukcija paruošta, testuoti |
| 8 | Vaizdas PC | Originalus kadras (prieš kodavimą) | `Admin/video-capture.ps1` (ffmpeg gdigrab, NVENC, MKV) | 60 fps | Skriptas paruoštas, testuoti (NVENC dalijasi su PBS) |
| 9 | Sesija | Dalyvis, laikas, PBS nustatymų ir `QBTSavedData.json` kopija | Sesijos pradžios ir pabaigos skriptas | Kartą | Planuojama |

## Sinchronizacija

- Visi įrašai saugomi su UTC laiko žymomis (ms). Laikrodžiai sinchronizuojami per NTP.
- **Šūvis yra laiko žymė:** jis matomas ginklo pakete (1) ir kaip žybsnis akinių vaizde (7). Taip sulygiuojami įrašai ir išmatuojamas šūvio iki vaizdo vėlinimas.
- Kalibravimas: telefonas 240 fps filmuoja gaiduką ir akinių lęšį viename kadre.

## Pirmos metrikos

1. Šūvio iki vaizdo vėlinimas (ms)
2. Faktinis bitų srautas (PC siunčia ir akiniai gauna)
3. NVENC ir GPU apkrova
4. Wi-Fi RSSI ir ryšio greitis
5. Užstrigę ir pasikartojantys kadrai akinių įraše
6. Vaizdo kokybė (VMAF, jei pavyks sulygiuoti 7 ir 8; kitaip kokybė be originalo)
7. Akinių temperatūra ir šiluminis ribojimas per sesiją
8. Šūvių skaičius ir tempas (iš ginklo paketų)

## Žinomi ginklo parametrai (V4 `QBTSavedData.json`)

| Parametras | Reikšmė |
|---|---|
| Tinklo režimas | `mode: 0` (multicast) |
| Multicast adresas ir prievadas | `239.0.0.222:5005` |
| HK416 MAC | `44:B1:76:A8:E9:7C` |
| Šovinių dėtuvėje | 30 |
| Sekikliai | HK416 + 4 dėtuvės (PICO Motion Tracker) |

## Stebėtas srautas (2026-12-02, pktmon)

| Kryptis | Iš → į | Dydis | Dažnis | Hipotezė |
|---|---|---|---|---|
| maia-2001 → multicast | `:5005` → `239.0.0.222:5005` | 39 B | ~2 Hz | V4 paieškos švyturys |
| maia-2001 → multicast | `:5005` → `239.0.0.222:5005` | 16 B | retai | Komanda arba būsenos pokytis |
| `172.16.43.139` → maia-2001 | `:5005` → `:5006` | 72 B | 1 Hz (4 paketai) | Įrenginio atsakymas. MAC `3A-0F-02-D7-EA-75` (atsitiktinis, ne ginklo) |

Atviri klausimai: kas yra `.139`; ar šūviai ir dėtuvės matomi šiame sraute; paketų turinys (reikia hex įrašo).

**Atnaujinta 2026-12-02 (2 bandymas):** `.139` yra ginklo tinklo modulis. Šūviai ir šoviniai iššifruoti, telemetrija ~120 Hz. Išsami informacija `ginklo-protokolas.md`. 1 šaltinio būsena: **veikia šūviams** (`tools/pcap_tool.py gunevents`), dėtuvės keitimas dar nepatvirtintas.
