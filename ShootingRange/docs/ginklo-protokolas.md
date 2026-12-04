# HK416 ginklo tinklo protokolas (iššifruota dalis)

Šaltinis: pasyvus pktmon įrašas maia-2001, bandymas `data/gun/20261202-130415` (2026-12-02), V4 + PICO Business Streaming.
Dekoderis: `Tyrimai/tools/pcap_tool.py` (`gunevents`).

## Dalyviai

| Kas | IP | MAC | Pastaba |
|---|---|---|---|
| Ginklo tinklo modulis (tiltas) | `172.16.43.139` | `3A-0F-02-D7-EA-75` (atsitiktinis) | Siunčia ginklo duomenis UDP. Pačio ginklo MAC yra paketų viduje |
| HK416 | (nėra IP) | `44:B1:76:A8:E9:7C` | MAC paketų baituose `[2:8]`, sutampa su `QBTSavedData.json` |
| V4 žaidimas | `172.16.43.175` (maia-2001) | `BC-24-11-4C-F4-B0` | |

## Srautai

| Srautas | Dydis | Dažnis | Turinys |
|---|---|---|---|
| `.139:5005` → `.175:5005` | 81 B | ~17 Hz | **Būsena** (šoviniai, šūvių skaitiklis) |
| `.139:5005` → `.175:5005` | 105 B | po vieną kiekvienam šūviui | **Šūvio įvykis** (būsena + šūvio požymis) |
| `.139:5005` → `.175:5005` | 162–238 B | ~120 Hz | **Judesio jutiklių telemetrija** (float32, keli mėginiai pakete) |
| `.139:5005` → `.175:5005` | 17 B | retai | Trumpas valdymo pranešimas |
| `.139:5005` → `.175:5006` | 72 B | 1 Hz | Būsenos širdies plakimas, prasideda ASCII `HKRF`, viduje ginklo MAC |
| `.175:5005` → `239.0.0.222:5005` | 39 B (16, 20 B retai) | 2–17 Hz | V4 švyturys ir komandos ginklui |

Jei ginklas išjungtas arba neprisijungęs, iš `.139` srauto **nėra** (bandyme iki žymės `ginklas on`).

## Paketo antraštė (`.139` → `:5005`)

| Baitai | Reikšmė |
|---|---|
| `[0]` | Paketo ilgis (B), visada lygus UDP turinio ilgiui |
| `[1]` | Sekos numeris (būsenos paketuose 0) |
| `[2:8]` | Siuntėjo (ginklo) MAC `44:B1:76:A8:E9:7C` |
| `[8:14]` | Gavėjo MAC: `FF..FF` telemetrijai, VM MAC `BC:24:11:4C:F4:B0` būsenai |
| `[14]` | `01` (versija?) |
| `[15]` | Pranešimo tipas: `00` būsena; `08`, `0a`–`0f` telemetrija ir įvykių variantai |

## Būsenos paketas (81 B / 105 B, tipas `00`) - patvirtinti laukai

| Baitai | Tipas | Reikšmė | Patvirtinimas |
|---|---|---|---|
| `[51]` | u8 | Bendras šūvių skaitiklis (0 → 18) | 18 šūvių = 18 padidėjimų |
| `[65:67]` | u16 LE | **Šoviniai dėtuvėje** (30 → 12) | Mažėja po 1 su kiekvienu šūviu, pradžia 30 (= `bulletsPerMag`) |
| `[71:73]` | u16 LE | `1` = šis paketas yra šūvio įvykis (tik 105 B) | Sutampa su kiekvienu šūviu |
| `[67:69]`, `[69:71]` | u16 LE | 35/41 ir 0/9: keičiasi kiekvieno šūvio cikle | **Ne** patikimas gaiduko rodiklis, nenaudojama |
| `[27..63]` kas 4 B | u8 | Keli skaitikliai, didėjantys kartu su šūviais | Prasmė neaiški |

## Telemetrijos paketai (162–238 B)

Po antraštės (kai kuriuose tipuose po trumpos įvykio dalies) eina įrašai `<id> 38 <float32>` ir raktai su float32 (LE) reikšmėmis:
`0e 0f 10` (3 reikšmės, tikėtina giroskopas), `11 12 13` (akselerometras?), `32 33 34 35` (kvaternionas?), `36 37`, `38` (laikas sekundėmis, žingsnis ~4 ms), paketo gale `39 3a 3b`.
Įrašų grupės ID: `2a`, `1d`, `10` (tikėtina skirtingi jutikliai: ginklas, dėtuvės?).
**Neiššifruota iki galo**, bet tai potencialus taikymo stabilumo ir atatrankos šaltinis (~250 Hz).

## Bandymo rezultatas (20261202-130415)

- Antros `5 suviai` žymės metu: **18 šūvių, 6 serijos po 3 šūvius** (~110–180 ms tarp šūvių serijoje). Ginklas veikė 3 šūvių serijos režimu, gaidukas paspaustas 6 kartus.
- Pirmos `5 suviai` ir `detuve` žymių metu ginklas buvo neprisijungęs, todėl duomenų nėra.
- **Dėtuvės keitimas dar neužfiksuotas** (reikia pakartoti, kai ginklas prisijungęs).

## Šūvio paketo laikas vs V4 šūvis (bandymas 20261202-151919)

Palyginta su V4 `TrackingRecordings` `firing` stulpeliu (sulygiuotu pagal žybsnius VM vaizde, ±8 ms), `computerVision/analyze.py`:

| Šūvis serijoje | 105 B „shot“ paketas ateina po V4 šūvio |
|---|---|
| Pirmas | **~200 ms** (mediana 202, p10–p90 176–219, n=19) |
| Kiti | ~40 ms (mediana 42, p10–p90 17–69, n=37) |

Išvada: V4 iššauna **anksčiau**, nei ateina 105 B paketas, vadinasi, žaidimas reaguoja į ankstesnį ginklo pranešimą (tikėtina gaiduko paspaudimas tarp telemetrijos ar įvykių paketų). 105 B paketas yra ginklo ataskaita apie šūvį, ne gaiduko momentas. Tiksliam laikui naudoti V4 `firing` arba surasti gaiduko paketą (žr. 3 klausimą).

## Ginklo serial žurnalas (2026-12-03)

Ginklas: ESP32-S3, programinė įranga `ESPPOUM` 1.0.3 (sukompiliuota 2026-12-01), žurnalas per USB (native USB console). Radiniai:

- **Ryšys:** ESP-NOW į QB dongle (`Mode=4`, kanalas 1, prievadas 5005), WiFi paslaugos išjungtos. Žaidime reikia dongle tinklo (`mode 1`, `QB-Dongle-D7EA75.local`), todėl `sr-session.ps1` tinklą kopijuoja iš V4.
- **Baterija ir užsiblokavimas:** veikiant motorui, įtampa krito 10,2 → 9,6 → 8,9 → 6,0 V. `SecurityManager` keitė būseną 1 → 2 → 4 → 3, o `MotorController` perėjo į `HARD FAULT ... locked` ir liko užrakintas iki perkrovimo, nors įtampa grįžo į 10,1 V. Dėl to ginklas „kartais veikia, kartais ne“. Po paleidimo įtampa ramybėje buvo 10,24 V (jei baterija 3S LiPo, tai beveik tuščia). Prieš sesiją ginklą pilnai įkrauti ir žurnale tikrinti `INIT: Resting Voltage`.
- **18:20 tas pats su pakeista baterija:** apkrovoje 6,61 V → `HARD FAULT Reason: 2`; po perkrovimo ramybėje tik 9,40 V, `SecurityManager` iškart 0 → 2, ir `HARD FAULT` kartojasi kas 2 s dar prieš šūvį. Kartu kas 100 ms `Selector: Physical mode change -> 1` ir `Mode change ... deferred` (tikėtina, kad dėl užrakinto motoro). ESP-NOW tvarkoje (`receiver locked ... channel 6`). Išvada: baterija išsikrovusi; ~9,4 V ramybėje jau per mažai.
- **Hall jutiklis #5 (`REARMING_B`, adresas 0x35) neatsako:** užtaiso rankenos jutiklis išjungtas, šaudmenų režimas iki perkrovimo Realistic → Arcade. Aparatinė problema, pranešti gamintojui.

## Atviri klausimai

1. Dėtuvės keitimas: kaip atrodo šoviniai ir kiti laukai (`reload` įvykis dekoderyje aptinka šovinių padidėjimą).
2. Pavienio šūvio režimas: ar 1 paspaudimas = 1 šūvis.
3. Gaiduko būsena: kuris laukas tikrai rodo paspaudimą ir atleidimą. Ieškoti paketų ~0–30 ms prieš V4 `firing` pradžias (`computerVision/out/<bandymas>/suviu_poros.csv`).
4. Telemetrijos raktų prasmė ir vienetai.
5. Multicast 39 B pranešimų iš V4 turinys.
