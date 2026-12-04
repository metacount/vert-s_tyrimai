# Tyrimas: HK416 sekimo profiliai (Shooting Range 1.7.0-beta3)

Pradėta 2026-12-03. Stotis maia-2001, PICO Business Streaming, PICO 4 Ultra, HK416 su PICO Motion Tracker.
VM komandos taip pat yra `vm2001-darbo-eiga.md` 9 skyriuje.

## 1. Tikslas ir klausimai

SR kūrėjas atsiuntė build'ą `1.7.0-beta3` su nauju sekimo algoritmu ir 9 profiliais. Kiekvienas profilis yra kompromisas tarp **stabilumo** (ginklas nedreba), **greičio** (ginklas neatsilieka taikantis) ir **atatrankos slopinimo** (šūvis nenumuša taikiklio).

Klausimai:
1. Kuris kūrėjo profilis geriausiai subalansuoja drebėjimą, vėlinimą ir atatranką?
2. Ar galima rasti geresnį variantą keičiant 1–2 parametrus?
3. Ar ginklo šuolis po šūvio yra tikras judesys, ar sekiklio klaida? (Raw vs ginklo IMU, žr. 8 skyrių)

## 2. Atskaita: ką žinome iš 2026-12-02 įrašo (profilis `HK416_1stTest`)

`computerVision/profiles.py`, įrašas `2026-12-02_15-18-59` (57 šūviai):

| Metrika | Raw (sekiklis) | Shown (ką mato žaidėjas) |
|---|---|---|
| Drebėjimas ramybėje (RMS tarp kadrų) | 0,010° | 0,025° |
| Vėlinimas taikantis | – | 0 ms |
| Kampo šuolis per 300 ms po šūvio (mediana) | 5,0° | 0,8° |
| Padėties šuolis per 300 ms po šūvio (mediana) | 15,6 mm | 15,6 mm (nefiltruojama) |

Išvada: kampo atatranką Gyro Fire Hold jau slopina; padėtis nefiltruojama; ramybėje Shown dreba daugiau nei Raw.

## 3. Parametrai ir ką jie keičia

Reikšmės yra profilyje `HK416 Static`. Paaiškinimai yra **mūsų interpretacija** pagal pavadinimus (kūrėjo dokumentacijos nėra); patvirtinsime matavimais ir klausimu kūrėjui.

| Etapas | Parametras | Static | Tikėtinas poveikis |
|---|---|---|---|
| Steady Aim | `deadZoneAngle` (°) | 3,0 | Kampo pokyčiai mažesni už ribą nerodomi. Daugiau = stabiliau, bet smulkus taikymas „prilimpa“ (25 m atstumu 1° ≈ 44 cm) |
| Steady Aim | `deadZoneDistance` | 10 | Tas pats padėčiai (vienetai nežinomi, tikėtina mm) |
| Steady Aim | `driftTime` (s) | 5,0 | Per kiek laiko „prilipęs“ ginklas lėtai pasiveja tikrą padėtį |
| Steady Aim | `followTime` (s) | 0,1 | Sekimo laiko konstanta už mirties zonos. Mažiau = greičiau, bet daugiau drebėjimo |
| Gyro Fire Hold | `kickHoldDuration` / `kickMaxDuration` (s) | 0,15 / 0,3 | Kiek laiko po šūvio laikoma poza. Per trumpai = atatranka matoma; per ilgai = ginklas „sustingsta“ |
| Gyro Fire Hold | `kickAngularJump` (°/s) | 100 | Šūvio smūgio aptikimo riba. Mažiau = jautriau (daugiau klaidingų aptikimų) |
| Gyro Fire Hold | `settleEaseTime` / `settleEaseDelay` (s) | 0,4 / 0,3 | Švelnus grįžimas po laikymo |
| Gyro Fire Hold | `rotationSlideSpeed`, `positionSlideSpeed` | 20 / 1,5 | Kaip greitai laikyta poza slenka link tikros |
| Gyro Rotation | `correctionTime`, `headingCorrectionTime` (s) | 0,8 / 10 | Giroskopo dreifo korekcija pagal sekiklį |

Kiti etapai (`Onboard IMU Fire Hold`, `One Euro`, `Moving Average`, `Freeze Fire Hold`) yra alternatyvos, pasirenkamos profilio `fireHold` / `smoothing` laukuose.

## 4. Metrikos ir tikslai

`computerVision/profiles.py` kiekvienam įrašui:

| Metrika | Reikšmė | Siūlomas tikslas |
|---|---|---|
| `drebejimas_ramybeje_deg` | Shown kampo pokytis tarp kadrų ramybėje (RMS) | ≤ Raw reikšmės |
| `velinimas_judant_ms` | kiek Shown atsilieka nuo Raw judant | ≤ 50 ms |
| `nuokrypis_judant_deg` | \|Shown − Raw\| judant | ≤ 0,5° |
| `stovi_judant_proc` | % judesio kadrų, kai Shown nejuda (mirties zona) | kuo mažiau |
| `atatranka_shown_deg` | Shown kampo šuolis per 300 ms po šūvio | ≤ 0,5° |
| `atatranka_shown_mm` | Shown padėties šuolis po šūvio | ≤ 5 mm |

Tikslai yra pradiniai pasiūlymai; tikslinsime kartu su pojūčių vertinimais (5.3).

## 5. Strategija: trys etapai

**A. Atranka (kūrėjo 9 profiliai + mūsų 2, 11 įrašų).** Kiekvienas profilis vieną kartą pagal tą patį protokolą (5.2). Rezultatas: lentelė ir 2–3 geriausi kandidatai.

Mūsų du profiliai pridėti pagal preliminarius duomenis (7.0): žmogaus drebėjimas ramybėje ~0,01–0,02°, o kūrėjo mirties zona 2–3°, t. y. ~100 kartų didesnė. Todėl Static judant „prilimpa“ (43 % laiko stovi). Kūrėjo B serija mažina zoną 3 → 2,5 → 2°; mūsų tęsinys iš B6 (visi jo pakeitimai), keičiant tik `deadZoneAngle`:

| Profilis | Iš | Pakeitimas | Hipotezė |
|---|---|---|---|
| `LT1 DZ 1.0` | `HK416 B6 Kick 90` | `Steady Aim.deadZoneAngle=1.0` | judant stovi gerokai mažiau nei B4–B6, ramybėje vis dar ramu |
| `LT2 DZ 0.5` | `LT1 DZ 1.0` | `Steady Aim.deadZoneAngle=0.5` | beveik neprilimpa; ar ramybėje jau matyti drebėjimas? |

Su B3–B6 gaunama kreivė: mirties zona 3 → 2,5 → 2 → 1 → 0,5° prieš „stovi judant %“ ir drebėjimą ramybėje.

**B. Mūsų variantai (keičiamas vienas parametras).** Imamas geriausias A etapo profilis ir keičiamas **vienas** parametras vienu metu, kad būtų aišku, kas ką lemia. Po bandymo 2 (7.1) pagrindas yra `LT2 DZ 0.5`; jo likęs trūkumas – ~30 ms vėlavimas greitai judant ir 1° nuokrypis lėtai judant:

| Profilis | Nr. | Iš | Pakeitimas | Hipotezė |
|---|---|---|---|---|
| `LT3 DZ 0.25` | 12 | LT2 | `Steady Aim.deadZoneAngle=0.25` | dar mažiau prilimpa; ar ramybėje jau matyti drebėjimas (riba)? |
| `LT4 Follow 0.015` | 13 | LT2 | `Steady Aim.followTime=0.015` | sekimas už mirties zonos 2 kartus greitesnis: mažesnis vėlavimas judant, galbūt daugiau drebėjimo |
| `LT5 Drift 1.5` | 14 | LT2 | `Steady Aim.driftTime=1.5` | „prilipęs“ ginklas greičiau pasiveja tikrą padėtį: mažesnis nuokrypis lėtai judant |

Vėliau, jei reikės: atatranka (`Gyro Fire Hold.kickHoldDuration`) ir padėties mirties zona (`Steady Aim.deadZoneDistance`).

**Bandymas 3 (tvarka):** Raw → LT2 → LT3 → LT4 → LT5 → LT1 → LT2 (pakartojimas) → Static. Kiekvienas pagal 5.2 protokolą, **≥ 20 s lėto vedimo** (~2 s per perėjimą tarp taikinių) ir visi ~23 šūviai. LT2 du kartus (ar rezultatas pasikartoja), Static pabaigoje kaip atskaita. ~8 × 2,5 min ≈ 20–25 min.

**C. Patvirtinimas.** 2 geriausi profiliai + `Raw`, kiekvienas 3 kartus, sumaišyta tvarka. Patikrina, ar skirtumai pasikartoja, o ne atsitiktiniai.

**Bandymas 4 = C etapas (po bandymo 3):** tik 2 geriausi, LT2 ir LT5, po 3 kartus (6 sesijos, ~15 min.). LT1 nebetikrinamas (lėtai judant prilimpa ~9 %), Raw nereikia (drebėjimo santykis Shown / Raw skaičiuojamas tame pačiame įraše, Raw atatranka žinoma iš bandymų 2–3):

| # | 1 | 2 | 3 | 4 | 5 | 6 | 7 (nebūtina) |
|---|---|---|---|---|---|---|---|
| Profilis | LT5 | LT2 | LT2 | LT5 | LT5 | LT2 | LT4 |
| `-P` | 14 | 11 | 11 | 14 | 14 | 11 | 13 |

- ABBA tvarka: abu profiliai vienodai pasiskirstę pradžioje ir pabaigoje (nuovargis, baterija). LT4 tik jei lieka laiko, kaip žvalgyba.
- **Aklas bandymas:** `start` paleidžia kitas žmogus, šaudantysis profilio nežino. Pojūčiai įrašomi prieš kitą `start`: `.\sr-session.ps1 mark -Note "C<nr> ramybe=4 velavimas=3 atatranka=4"`.
- Protokolas 5.2 be sutrumpinimų: **20 s ramybės** ir **20 s lėto vedimo** kiekvienoje sesijoje (bandymuose 2–3 ramybės kartais buvo tik ~5 s, todėl drebėjimas neįvertintas).
- Prieš pradedant: įkrauta ginklo baterija, PICO įrašymas (vienas įrašas visam bandymui).
- Sprendimas: profiliai skiriasi, jei 3 paleidimų ruožai (min–max) nepersidengia `computerVision/profiliu_palyginimas.ipynb` pakartojamumo grafike.

### 5.1 Kaip keisti parametrus

Žaidimas pats perrašo `QBTSavedData.json` paspaudus **Save**, todėl failą keičiame tik **sustabdžius žaidimą** ir visada pradedame nuo naujausios VM kopijos:

```powershell
# [PC] 1. Sustabdyti žaidimą
Invoke-Command -Session $s { Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force }
# [PC] 2. Parsisiųsti naujausią konfigūraciją
$cfg = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json"
Copy-Item $cfg -Destination C:\Code\Tyrimai\ShootingRange\data\game\qbt_170b3_vm.json -FromSession $s
# [PC] 3. Pridėti profilį (pvz.)
cd C:\Code\Tyrimai
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "HK416 B6 Kick 90" --name "LT1 DZ 1.0" --set "Steady Aim.deadZoneAngle=1.0"
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "LT1 DZ 1.0" --name "LT2 DZ 0.5" --set "Steady Aim.deadZoneAngle=0.5"
# po bandymo 2:
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "LT2 DZ 0.5" --name "LT3 DZ 0.25" --set "Steady Aim.deadZoneAngle=0.25"
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "LT2 DZ 0.5" --name "LT4 Follow 0.015" --set "Steady Aim.followTime=0.015"
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "LT2 DZ 0.5" --name "LT5 Drift 1.5" --set "Steady Aim.driftTime=1.5"
# po bandymo 5 (atsistatymas kaip Raw, atatranką slopina tik Fire Hold):
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "LT2 DZ 0.5" --name "LT6 FireHold" --mode rotation=None --mode smoothing=None
python tools\qbt_config.py add-profile ShootingRange\data\game\qbt_170b3_vm.json --from "LT6 FireHold" --name "LT7 FireHold 0.3" --set "Gyro Fire Hold.frozenHoldMaxDuration=0.3"
python tools\qbt_config.py profiles ShootingRange\data\game\qbt_170b3_vm.json
# [PC] 4. Įkelti atgal ir paleisti žaidimą
Copy-Item C:\Code\Tyrimai\ShootingRange\data\game\qbt_170b3_vm.json -Destination $cfg -ToSession $s
Invoke-Command -Session $s { Start-AsMaia "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange.exe" "RunV4b3" }
```

Galima ir žaidimo Settings lange (Tracking Profiles → Duplicate, reikšmės, Save), bet per failą pakeitimai užrašyti ir pakartojami.

### 5.1a Sesijos skriptas `Admin/sr-session.ps1`

Vienas paleidimas = vienas profilis = vienas aplankas `C:\Temp\sr\<data-laikas>_<profilis>\` su visais duomenimis. Paleidus `start` kitą kartą (kitas profilis ar nustatymai), ankstesnė sesija automatiškai užbaigiama ir išsaugoma.

**start:**
1. jei vyksta sesija, ji užbaigiama (žr. stop); jei žaidimas veikia be sesijos, uždaromas;
2. JSON: HK416 sekiklio profilis, `recordTracking` (įjungtas, `-NoRecord` išjungia), `-Set` laukai;
3. `gun-capture.ps1 start` (ginklo paketai, GPU, tinklas) ir žymė `profilis <vardas>` (`-NoGun` be jo);
4. žaidimas paleidžiamas Maia sesijoje.

**stop** (arba kitas `start`):
1. žaidimas uždaromas **švelniai** (`taskkill` be `/F` Maia sesijoje per užduotį `CloseSR`, kad tracking įrašas užsibaigtų su `_summary.txt`); priverstinai tik po 20 s;
2. į sesijos aplanką: `tracking\` (sesijos metu sukurti TrackingRecordings), `Player.log` (perrašomas kiekvieną paleidimą), `QBTSavedData_start.json` ir `_stop.json`, `gun\` (gun-capture aplankas);
3. `info.json`: profilis, nustatymai ir jų pakeitimai, pastaba, pradžios ir pabaigos UTC, ar užsidarė švelniai, tracking failai ir ar jie su summary.

```powershell
# [PC] vieną kartą (ir po kiekvieno skripto pakeitimo)
Copy-Item C:\Code\Tyrimai\Admin\sr-session.ps1, C:\Code\Tyrimai\Admin\gun-capture.ps1 -Destination C:\Temp\admin\ -ToSession $s

# [VM] (Enter-PSSession $s; cd C:\Temp\admin)
.\sr-session.ps1                                    # būsena ir profilių sąrašas su numeriais
.\sr-session.ps1 start -P 2                         # profilis nr. 2 (arba -P "HK416 Static")
.\sr-session.ps1 start -P 3 -Note "25 m, stovint"   # kitas profilis: ankstesnis išsaugomas
.\sr-session.ps1 mark -Note "serija"                # žymė ginklo įraše
.\sr-session.ps1 stop                               # užbaigti paskutinę
```

Iš PC be `Enter-PSSession`: `Invoke-Command -Session $s { & C:\Temp\admin\sr-session.ps1 start -P 3 }`.

**Parametrai:**

| Parametras | Ką daro |
|---|---|
| `-P <vardas arba nr.>` | sekiklio profilis (numeriai iš `.\sr-session.ps1` sąrašo) |
| `-NoRecord` | be V4 Record Tracking |
| `-NoGun` | be ginklo paketų įrašo |
| `-Note "..."` | laisva pastaba į `info.json` (atstumas, poza, kas šaudė) |
| `-Set "kelias=reikšmė", ...` | bet kuris JSON laukas; neegzistuojantis laukas sustabdo prieš ką nors keičiant |

**`-Set` pakeitimai lieka JSON faile ir kitoms sesijoms**, kol jų nepakeisi atgal (abu JSON išsaugomi sesijos aplanke, todėl matyti, kas buvo).

Tyrimui naudingi JSON laukai (reikšmių prasmė spėjama, patikrinti Settings lange):

| Laukas | Dabar | Kam |
|---|---|---|
| `shared.logLevel` | 0 | didesnė reikšmė, tikėtina, daugiau informacijos `Player.log` |
| `shared.hk416.sightingDevice` | 2 | taikiklis (0/1/2: tikėtina nėra / red dot / ACOG); taikymosi tikslumas priklauso nuo jo |
| `shared.optics.acog.magnification` | 4.0 | ACOG didinimas: didesnis padidina matomą drebėjimą |
| `shared.hk416.showLaserModule`, `shared.hk416.laserModule.laserOn` | false, true | lazerio taškas taikinyje: drebėjimas matomas akiniuose ir video, CV gali sekti tašką |
| `shared.quality.generalQuality` | 1 | grafikos kokybė: GPU apkrova ir kadrų laikas |
| `project.shootingRange.isLeft` | false | šaudyklos pusė / kairė ranka |
| `project.general.mode` | 0 | `EWorkingMode`: 0 = PRODUCTION, 1 = DEBUG (iš `Assembly-CSharp.dll`); scenos nepasirenka |

Pavyzdys: `.\sr-session.ps1 start -P 5 -Set "shared.logLevel=2","shared.hk416.showLaserModule=true"`.

Neišbandyta VM'e: ar žaidimas užsidaro švelniai per `taskkill` Maia sesijoje (`info.json` → `closed`). Jei visada `priverstinai` ir tracking `BE summary`, prieš kitą `start` įrašą užbaigti žaidimo Settings lange („Record Tracking“ išjungti → Save).

### 5.1b Duomenų rinkimas A etape

| Šaltinis | Kaip | Kam |
|---|---|---|
| V4 TrackingRecordings | `sr-session.ps1 start` (Record Tracking nuo paleidimo), sesijos aplanke `tracking\` | pagrindinės metrikos |
| Ginklo paketai | `sr-session.ps1` pats paleidžia ir stabdo kiekvienai sesijai, aplanke `gun\` | tikslūs šūvių laikai, ginklo IMU (tikras judesys ar sekiklio klaida) |
| Akinių įrašas | PICO įrašymas visai sesijai (~1,2–1,5 GB / 15–20 min.) | ką matė žaidėjas, CV patikrinimas |
| PBS | `pbs-inspect.ps1` vieną kartą, kol PBS veikia | transliacijos nustatymai |
| VM video | nereikia | |

Kiekviename profilyje pirmas pavienis šūvis po 5 s ramybės: pagal jį sulygiuojamas akinių video.

**Prieš sesiją patikrinti baterijas** (akiniuose): PICO sekiklio ant ginklo, ginklo, akinių. Visa 9 profilių sesija ~20–25 min. Išsikrovus sekikliui ginklas iššauna kelis kartus ir nustoja reaguoti (2026-12-03), o tos sesijos analizei netinka.

Tinklas: `sr-session.ps1` kiekvieną `start` kopijuoja `shared.network` ir MAC iš V4 failo (2026-12-03 V4 naudojo dongle: `mode 1`, `QB-Dongle-D7EA75.local`). `-NetFrom ""` palieka naujojo build'o tinklą nepakeistą.

### 5.2 Vieno profilio protokolas (~2 min., ~23 šūviai, telpa į vieną 30 šovinių dėtuvę)

Profilis ir Record Tracking nustatomi `sr-session.ps1 start -P <nr>` (Settings lango neliesti). Pasirinkus Shooting Range Hub'e:

| Laikas | Veiksmas | Šūviai | Kam |
|---|---|---|---|
| 0:00–0:10 | stovėti ramiai nusitaikius, tada **1 pavienis šūvis** | 1 | sinchronizacija su akinių video |
| 0:10–0:30 | **20 s ramiai** nusitaikius į centrinį taikinį (ginklas prie peties, per taikiklį) | – | drebėjimas ramybėje |
| 0:30–0:50 | **lėtai** vesti taikiklį tarp 3 taikinių kairė–dešinė ir atgal (~2 s vienas perėjimas) | – | vėlinimas, „prilipimas“ |
| 0:50–1:10 | **greitai** perkelti taikiklį iš taikinio į taikinį ir sustoti ant kiekvieno ~1 s | – | vėlinimas greitai judant, nusistovėjimas |
| 1:10–1:40 | **10 pavienių šūvių**, tarp jų ~3 s; po šūvio 2 s laikyti taikiklį ant taikinio | 10 | atatranka, nusistovėjimas po šūvio |
| 1:40–1:55 | **3 serijos** po 3–4 šūvius, tarp serijų ~3 s | ~12 | atatranka serijoje |
| 1:55–2:00 | ramiai | – | |
| po to | pojūčių eilutė (5.3), tada kitas `start` | | |

Tas pats šaudantysis, ta pati vieta ir taikiniai visiems profiliams. Jei žaidimas rodo pataikymus, užsirašyti. Neįprastus dalykus žymėti `.\sr-session.ps1 mark -Note "..."`.

### 5.3 Pojūčių lentelė (1 = blogai, 5 = gerai)

| Etapas | Profilis | Stabilumas ramybėje | Vėlavimas taikantis | Atatranka | Pastabos |
|---|---|---|---|---|---|
| A | Raw | | | | |
| A | HK416_1stTest | | | | |
| A | HK416 Static | | | | |
| A | HK416 B1 Follow 0.03 | | | | |
| A | HK416 B2 No Ease | | | | |
| A | HK416 B3 DZ 2.5 | | | | |
| A | HK416 B4 DZ 2 | | | | |
| A | HK416 B5 Drift 3 | | | | |
| A | HK416 B6 Kick 90 | | | | |
| A | LT1 DZ 1.0 | | | | |
| A | LT2 DZ 0.5 | | | | |
| B | LT3 DZ 0.25 | | | | |
| B | LT4 Follow 0.015 | | | | |
| B | LT5 Drift 1.5 | | | | |

## 6. Žingsniai

### 6.1 Paruošimas (vieną kartą)

0. **[GUI]** Proxmox snapshot maia-2001.

1. **[PC]** Laisva vieta ir dabartinio V4 konfigūracija:
```powershell
Invoke-Command -Session $s { Get-PSDrive C | Select-Object Used, Free }
Copy-Item C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\QBTSavedData.json -Destination C:\Code\Tyrimai\ShootingRange\data\game\qbt_v4_stotis.json -FromSession $s
```

2. **[PC]** Sujungti konfigūraciją (išvestyje network turi būti mūsų `239.0.0.222`, HK416 sekiklis su profiliu `HK416 Static`):
```powershell
cd C:\Code\Tyrimai
python tools\qbt_config.py diff ShootingRange\data\game\qbt_v4_stotis.json ShootingRange\data\game\QBTSavedData.json
python tools\qbt_config.py merge ShootingRange\data\game\qbt_v4_stotis.json ShootingRange\data\game\QBTSavedData.json ShootingRange\data\game\QBTSavedData_170b3_2001.json
```

3. **[PC]** Build'as į VM. **2026-12-03 atlikta rankiniu būdu:** išpakuota į `C:\experiences\QB_ShootingRange_1.7.0-beta3\` (šalia exe aplanko gulintis `QBTSavedData.json` yra kūrėjų originalas su jų tinklu, nenaudojamas). Toliau tik jei reikėtų diegti iš naujo:
```powershell
tar -a -cf C:\Temp\sr170b3.zip -C "C:\Code\Tyrimai\ShootingRange\data\game\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3" .
(Get-FileHash C:\Temp\sr170b3.zip).Hash
Copy-Item C:\Temp\sr170b3.zip -Destination C:\Temp\ -ToSession $s
Invoke-Command -Session $s { (Get-FileHash C:\Temp\sr170b3.zip).Hash }     # turi sutapti
Invoke-Command -Session $s {
  $d = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3"
  New-Item -ItemType Directory -Force $d | Out-Null
  tar -xf C:\Temp\sr170b3.zip -C $d
}
```

4. **[PC]** Patikrinti diegimą ir įdėti sujungtą konfigūraciją:
```powershell
Invoke-Command -Session $s { Get-ChildItem C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3 | Select-Object Name }
#   turi būti: QBTechnologies-ShootingRange.exe, QBTechnologies-ShootingRange_Data, UnityPlayer.dll ...
Invoke-Command -Session $s { New-Item -ItemType Directory -Force C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies | Out-Null }
Copy-Item C:\Code\Tyrimai\ShootingRange\data\game\QBTSavedData_170b3_2001.json -Destination C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json -ToSession $s
```

**Kaip padaryta 2026-12-03 (veikia, vietoj 1–2 žingsnių):** kūrėjų JSON nukopijuotas į `$exeDir\QBTechnologies\`, tada VM'e su PowerShell perkeltas V4 `network` blokas ir ginklo MAC (pakeitimas per Settings → Network į failą nepateko). Ginklas prisijungė.

```powershell
# [VM]
$exeDir = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3"
$v4cfg  = "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\QBTSavedData.json"
$newcfg = "$exeDir\QBTechnologies\QBTSavedData.json"
New-Item -ItemType Directory -Force "$exeDir\QBTechnologies" | Out-Null
if (-not (Test-Path $newcfg)) { Copy-Item "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTSavedData.json" $newcfg }
Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force
$a = Get-Content $v4cfg -Raw | ConvertFrom-Json
$b = Get-Content $newcfg -Raw | ConvertFrom-Json
$aNet = if ($a.shared) { $a.shared.network } else { $a.network }
$aHk  = if ($a.shared) { $a.shared.hk416 } else { $a.hk416 }
Copy-Item $newcfg "$newcfg.bak" -Force
$b.shared.network = $aNet
if ($aHk.macAddress) { $b.shared.hk416.macAddress = $aHk.macAddress }
[IO.File]::WriteAllText($newcfg, ($b | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding $false))
# V4 tinklas: {"mode":0,"ipMulticastAddress":"239.0.0.222","dongleAddressType":0,"dongleIPAddress":"","dongleHostName":"","port":5005}
```

Stabdymas ir paleidimas:
```powershell
# [VM]
Stop-ScheduledTask -TaskName "RunV4b3" -EA SilentlyContinue
Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force
Start-AsMaia "$exeDir\QBTechnologies-ShootingRange.exe" "RunV4b3"
```

### 6.2 Paleidimas ir patikrinimas

5. **[PC]** PBS veikia, akiniai prijungti, senas V4 sustabdytas:
```powershell
Invoke-Command -Session $s { Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force }
Invoke-Command -Session $s { Start-AsMaia "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange.exe" "RunV4b3" }
Invoke-Command -Session $s { Get-Process "QBTechnologies-ShootingRange" | Select-Object Id, Path }
```
(`Start-AsMaia` apibrėžimas: `vm2001-darbo-eiga.md` 4 skyrius; atidarius naują `$s` įklijuoti iš naujo.)

6. **[PC]** Ar žaidimas skaito mūsų konfigūraciją ir ar ginklas prisijungė:
```powershell
Invoke-Command -Session $s { Get-Content C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json | Select-String "ipMulticastAddress|recordTracking" }
Invoke-Command -Session $s { Get-ChildItem C:\experiences\QB_ShootingRange_1.7.0-beta3, C:\Users\Maia\AppData\LocalLow -Recurse -Filter QBTSavedData.json -EA SilentlyContinue | Select-Object FullName, LastWriteTime }
```
Akiniuose šautuvas turi judėti ir šaudyti; Settings → PICO turi rodyti 9 profilius.

### 6.3 A etapas

7. 9 profiliai pagal 5.2 protokolą, tvarka: `Raw` → `HK416_1stTest` → `HK416 Static` → `B1` → `B2` → `B3` → `B4` → `B5` → `B6`.
   Pasirinktinai visam etapui viena ginklo paketų sesija (`gun-capture.ps1 -Action start` prieš, `stop` po).

8. **[PC]** Parsisiųsti ir analizuoti:
```powershell
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -V4 "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3" -TrackingSub v170b3 -List
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -V4 "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3" -TrackingSub v170b3
cd C:\Code\Tyrimai\computerVision
python profiles.py ..\ShootingRange\data\sr_tracking\v170b3 out\profiliai_170b3
```

### 6.4 B ir C etapai

9. Pagal A rezultatus sudaryti B profilių sąrašą (5 skyrius), pridėti juos pagal 5.1, pakartoti 7–8 žingsnius.
10. C etapas: 2 geriausi + `Raw`, po 3 kartus, sumaišyta tvarka.

### 6.5 Grąžinimas

```powershell
# [PC] Sustabdyti naują build'ą; senas V4 nepakeistas
Invoke-Command -Session $s { Stop-ScheduledTask -TaskName "RunV4b3"; Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force; Unregister-ScheduledTask -TaskName "RunV4b3" -Confirm:$false }
```

## 7. Rezultatai

*(pildoma po kiekvieno etapo: `profiliai_suvestine.csv` ištrauka ir išvados)*

### 7.2 Bandymas 3 (2026-12-03 15:08–15:17) ir suvestinė su bandymu 2

Sesijos `data/sr_sessions/20261203-15*`: Raw, LT2, LT3, LT5, LT1, LT2, Static (LT4 neįrašytas). Ginklas be užsiblokavimų. Analizė `computerVision/out/profiliai_170b3_b3/`, suvestinė su bandymu 2: `suvestine_b2_b3.csv`. Drebėjimas lyginamas kaip **santykis Shown / Raw** tame pačiame įraše (žmogaus drebėjimas tarp įrašų skiriasi), tik įrašuose su ≥ 8 s ramybės.

| Profilis | Įrašų | Šūvių | Drebėjimas ramybėje (Shown/Raw) | Nuokrypis lėtai judant (15–40 °/s) ° | Stovi lėtai judant % | Atatranka ° | Atatranka mm |
|---|---|---|---|---|---|---|---|
| Raw | 2 | 38 | 1,00 | 0 | 1,1 | 4,78 | 20,6 |
| Static | 2 | 38 | **0,22** | 4,65 | 17,5 | 0,21 | 5,0 |
| LT1 DZ 1.0 | 2 | 26 | 0,38 | 1,65 | 8,6 | **0,22** | 6,8 |
| **LT2 DZ 0.5** | 3 | 28 | 0,31 | 1,23 | **1,5** | 0,36 | 7,6 |
| LT3 DZ 0.25 | 1 | 20 | – (4,8 s ramybės) | **0,99** | **1,0** | 0,74 | 9,7 |
| LT5 Drift 1.5 | 1 | 11 | 0,55 | 1,03 | 2,7 | **0,22** | **5,4** |

Išvados:
- **LT2 rezultatas pasikartoja** visuose 3 įrašuose: nuokrypis lėtai judant 1,00–1,26°, stovi 1,1–2,0 %, drebėjimas ramybėje 2,4–5 kartus mažesnis nei Raw.
- **LT3 (0,25°) judant beveik nepagerina** (0,99° prieš 1,23°), bet atatranka blogesnė (0,74°, 20 šūvių). Mažinti zoną žemiau 0,5° neverta.
- **LT5 (driftTime 1,5)** judant kaip LT3, atatranka geriausia tarp LT (0,22°, 5,4 mm), bet ramybėje mažiau ramus (0,55). Vienas įrašas.
- **LT1 (1,0°)** atatranką slopina geriausiai, bet lėtai judant dar prilimpa (8,6 %).
- Likęs ~1° nuokrypis lėtai judant (≈ 35–40 ms prie ~27 °/s) greičiausiai yra `followTime` vėlavimas: patikrintų LT4 (neįrašytas).
- Skirtumai tarp LT1, LT2, LT5 maži ir pojūčiais sunkiai atskiriami (sutampa su šaudytojo įspūdžiu). Kai kuriuose įrašuose ramybės tik ~5 s, todėl drebėjimas ten neįvertintas.

**Trys kandidatai patvirtinimui (C etapas): LT2, LT5, LT1** + LT4 vieną kartą (dar neišbandytas).

Akinių video (`computerVision/out/sesijos_20261203_b3/`): visos 7 sesijos sulygiuotos pagal žybsnius (5–18 kiekvienoje), kadrų lape žybsnis ties 0 ms visiems profiliams; Raw ginklas po šūvio aiškiai šokteli (+100 ms), Steady Aim profiliuose lieka vietoje. ~1 s identiškų kadrų kiekvienoje sesijoje yra **+1 s ir +5 s nuo paleidimo** (žaidimo įkėlimas), šaudant srautas nestringa. Žybsnio sklaida 9–17 ms (bandyme 2 buvo 3–5 ms).

Pataisyta `sesijos.py`: kadrai ištraukiami per ffmpeg tiksliu laiku (OpenCV `CAP_PROP_POS_FRAMES` šiuose failuose prašauna sekundėmis) ir pridedamas vaizdo srauto `start_time` (PICO įraše 0,215 s). Bandymo 2 kadrų lapas ir klipai perdaryti.

### 7.1 Bandymas 2 (2026-12-03 14:28–14:37, 7 profiliai, akinių video)

Sesijos `data/sr_sessions/20261203-14*`, ginklas veikė be užsiblokavimų (ginklo „shot“ paketų tiek pat, kiek V4 šūvių). Analizė: `computerVision/out/profiliai_170b3_b2/` (`profiles.py`) ir `computerVision/out/sesijos_20261203/` (`sesijos.py`: akinių sulygiavimas, kadrai po šūvio, klipai kiekvienam profiliui).

| Profilis | Mirties zona ° | Šūviai | Drebėjimas ramybėje ° (Shown / Raw) | Vėlinimas judant ms | Nuokrypis judant ° | Stovi judant % | Atatranka Shown ° | Atatranka mm |
|---|---|---|---|---|---|---|---|---|
| Raw | – | 23 | 0,018 / 0,018 | 0 | 0 | 2,3 | 5,23 | 19,2 |
| HK416_1stTest | 1,5 (be Steady Aim) | 17 | 0,015 / 0,006 | 0 | 0,44 | 4,8 | 0,72 | 16,8 |
| HK416 Static | 3,0 | 21 | **0,003** / 0,014 | **85** | **6,25** | 12,8 | **0,16** | 4,9 |
| HK416 B4 DZ 2 | 2,0 | 4 | 0,003 / 0,008 | 0 | 3,39 | 9,8 | 0,28 | 11,1 |
| HK416 B5 Drift 3 | 2,0 | 5 | 0,021 / 0,169* | 30 | 3,00 | 9,1 | 0,15 | 2,5 |
| LT1 DZ 1.0 | 1,0 | 16 | **0,002** / 0,007 | 20 | 2,09 | 10,8 | 0,24 | 6,6 |
| **LT2 DZ 0.5** | 0,5 | 9 | 0,004 / 0,019 | 25 | **1,31** | **1,8** | 0,34 | **3,4** |

\* B5 ramybės fazė užteršta (Raw 0,169° neįtikėtinai didelis); B4 tik 25 s ir 4 šūviai.

Išvados:
- **Mirties zonos kreivė patvirtina hipotezę:** mažinant zoną 3 → 2 → 1 → 0,5°, nuokrypis judant krenta 6,3 → 3,4 → 2,1 → 1,3°, o drebėjimas ramybėje lieka ~5 kartus mažesnis nei Raw (0,002–0,004°).
- **LT2 DZ 0.5 kol kas geriausias kompromisas:** ramus ramybėje, judant „prilimpa“ tik 1,8 % laiko (Static 12,8 %), vėlinimas 25 ms (Static 85 ms), atatranka 0,34° ir 3,4 mm (Raw 5,2° ir 19 mm).
- **Steady Aim profiliai filtruoja ir padėties šuolį po šūvio** (2,5–11 mm), 1stTest ir Raw – ne (17–19 mm).
- LT2 judant vis dar atsilieka 1,3° – likęs sekimo vėlinimas (`followTime`, `driftTime`), kitas tyrimo žingsnis.
- Akiniai: 5 sesijose žybsniai sutapo su V4 šūviais (5–9 kiekvienoje), sklaida 3–5 ms – transliacija laiko atžvilgiu stabili. B4 ir B5 žybsnių nerasta, jų klipų ir kadrų laikas apytikslis (±1 s). Identiškų kadrų 2–5 %, ilgiausias sustingimas ~1 s kiekvienoje sesijoje (išskyrus Raw); tikėtina, žaidimo įkėlimas ar Hub, patikrinti klipuose.
- Visi skaičiai iš **vieno įrašo** profiliui ir nevienodos trukmės: kryptis aiški, bet reikia pakartojimų (C etapas).

**Pataisa: LT2 įrašas per trumpas.** Judesio tik 6,2 s (Raw 30,6 s, Static 19,1 s), lėčiausias judesys (mediana 29 °/s, Static 42 °/s), 9 šūviai. Steady Aim nuokrypis auga su greičiu, todėl bendras „nuokrypis judant“ LT2 pagražina. Palyginus tik lėtą vedimą (15–40 °/s, `profiles.py` stulpeliai `nuokrypis_15_40_deg`, `stovi_15_40_proc`) tvarka išlieka:

| Profilis | Mirties zona ° | Lėto judesio s | Nuokrypis 15–40 °/s, ° | Stovi 15–40 °/s, % |
|---|---|---|---|---|
| Static | 3,0 | 9,8 | 3,88 | 24,4 |
| B4 DZ 2 | 2,0 | 1,6 | 2,44 | 22,1 |
| B5 Drift 3 | 2,0 | 6,6 | 2,43 | 18,3 |
| LT1 DZ 1.0 | 1,0 | 6,1 | 1,60 | 11,9 |
| LT2 DZ 0.5 | 0,5 | 4,0 | 1,00 | 1,5 |
| 1stTest | – | 5,1 | 0,44 | 1,2 |

Greitame judesyje (80–200 °/s) Static nuokrypis 11,7° (~100 ms vėlavimas), LT1 4,1°, LT2 3,5° (~30 ms). LT2 pranašumas tikėtinas, bet nepatvirtintas: kitame bandyme kiekvienam profiliui ≥ 20 s judesio panašiu greičiu (lėtas vedimas ~2 s per perėjimą) ir visi ~23 šūviai, LT2 ir Static po 2–3 kartus.

### 7.0 Preliminarus žvilgsnis (2026-12-03, ne pagal protokolą)

7 įrašai, 3 profiliai, iš viso 11 šūvių. Įrašyta derinant ginklą: sekiklis išsikrovė (13:06–13:08), ginklo baterija buvo bloga (13:21–13:36). B1–B6 dar neišbandyti. `computerVision/out/profiliai_170b3/`.

| Profilis | Įrašų | Drebėjimas ramybėje, ° (Shown / Raw) | Nuokrypis judant, ° | Stovi judant, % | Atatranka Raw → Shown, ° | Atatranka, mm |
|---|---|---|---|---|---|---|
| Raw | 1 | 0,009 / 0,009 | 0 | 0,3 | 4,3 → 4,3 | 7,7 |
| HK416_1stTest | 5 | 0,020 / 0,021 | 0,17 | 1,1 | 9,0 → 1,7 (2 įrašai) | 18 |
| HK416 Static | 1 | **0,007** / 0,019 | **3,5** | **43** | – (0 šūvių) | – |

Išvados (kryptis, ne galutinis vertinimas):
- **Static** ramybėje ~3 kartus sumažina drebėjimą, bet judant ginklas 43 % laiko stovi vietoje ir vidutiniškai atsilieka 3,5°. Tai matuojamas kūrėjo minėtas „ton of delay“: mirties zona laiko ginklą, kol judesys ją peržengia. Vėlinimo metrika (20 ms) čia netinka, nes atsilikimas yra „prilipimas“, ne pastovus vėlavimas.
- **1stTest** ramybėje drebėjimo nemažina (Shown ≈ Raw), judant beveik neatsilieka (0,17°). Atatranką slopina (9° → 0,8–2,6°), bet padėties šuolio (16–20 mm) nefiltruoja. Sutampa su 2026-12-02.
- Raw drebėjimas skirtinguose įrašuose skiriasi 0,009–0,024°, t. y. daugiau nei skirtumai tarp kai kurių profilių. Todėl palyginimui reikia vienodo protokolo (5.2): to paties ramybės laiko, laikysenos, taikinio.
- Atsakymas greičiausiai yra B serijoje (Static variantai su mažesne mirties zona ir greitesniu sekimu): ieškoti profilio, kuris išlaiko Static ramybę, bet judant stovi < 5 %.

## 8. Tikras judesys ar sekiklio klaida

Tracking CSV yra ginklo IMU (`HK_IMU_*`) ir PICO sekiklio (`Raw`) duomenys tame pačiame kadre. Jei po šūvio IMU rodo tą patį pasisukimą kaip Raw, judesys tikras (replikos atatranka); jei ne, tai sekiklio artefaktas ir jį reikia slopinti stipriau (taip pat padėtį).

### 8.1 Rezultatas (bandymas 2, 34 pavieniai šūviai, `computerVision/imu_vs_raw.py`)

IMU stulpelių prasmė (mūsų interpretacija, patikrinta): `HK_IMU_RX/RY/RZ` = orientacijos kvaternionas be `w` (`HK_IMU_RW` visada 0, w atkuriamas), `HK_IMU_ACC_*` = pagreitis m/s². Toli nuo šūvių IMU ir Raw pasisukimai sutampa (koreliacija 0,96–0,99, mastelis 0,99–1,00), taigi interpretacija teisinga. `PX/PY/PZ`, `VEL_*` su pasisukimu nesusiję, prasmė nežinoma. Lyginamas tik pasisukimo dydis (ašys skiriasi).

| ms po V4 šūvio pradžios | 0 | 50 | 75 | **100** | 125 | 200 | 300 | 500 |
|---|---|---|---|---|---|---|---|---|
| Raw (sekiklis), ° | 0,1 | 0,4 | 0,6 | **3,3** | 4,3 | 4,3 | 4,0 | 4,4 |
| IMU (ginklas), ° | 0,2 | 0,8 | 1,0 | **3,6** | 7,5 | 7,9 | 8,2 | 8,1 |

Išvados:
- **Šuolis tikras.** Replikos smūgis (|pagreitis| > 20 m/s², iki ~5 g) ateina ~100 ms po V4 šūvio pradžios, ir tą pačią akimirką abu nepriklausomi jutikliai rodo tą patį pasisukimą (3,3° ir 3,6°). Tai ne sekiklio artefaktas: ginklas tikrai pasisuka, todėl atatranką žaidime reikia slopinti filtru (Fire Hold), o ne laikyti sekiklio klaida.
- **Po smūgio IMU orientacija nebepatikima:** per kitus 25 ms ji „užšoka“ iki ~7,5° ir lieka, kol sekiklis rodo ~4°. Tikėtina, smūgis sutrikdo IMU orientacijos skaičiavimą (pvz., giroskopo matavimo ribos viršijimas arba akselerometro korekcija smūgio metu). Todėl vėlesnės fazės (po ~110 ms) IMU patvirtinti negali.
- V4 `firing` prasideda ~100 ms **prieš** mechaninį smūgį (gaidukas → replikos mechanizmas). Gyro Fire Hold laikymas (`kickHoldDuration` 0,15 s, `kickMaxDuration` 0,3 s) šį langą apima.
- Padėties (mm) šiuo metodu patikrinti negalima: IMU padėties nematuoja.
- Kūrėjui: kokie yra `HK_IMU_*` laukai (kodėl `RW` = 0, kas yra `PX..PZ`, `VEL`), koks giroskopo matavimo diapazonas ir ar orientacija po smūgio koreguojama. Jei CSV būtų neapdorotas giroskopo kampinis greitis, palyginimą būtų galima tęsti ir po smūgio.

## 9. Klausimai kūrėjui

1. Ar pataikymas skaičiuojamas pagal Shown ar Raw pozą? Sustojus po judesio Shown lieka nutolęs nuo Raw: Static ~2° 1–2 s, LT2/LT5 ~0,4° ir nebeišnyksta (mirties zonoje). Jei kulka eina iš Raw, ji nukrypsta nuo taikiklio iki ~17 cm (LT2/LT5) ar ~0,9 m (Static) 25 m atstumu (`computerVision/profiliu_palyginimas.ipynb` 7 skyrius).
2. Ar naujas algoritmas filtruoja padėtį (`deadZoneDistance` vienetai)? Duomenys rodo, kad taip ir kad vienetai yra mm: sustojus visi Steady Aim profiliai atsilieka ~10 mm ir pasiveja per `driftTime`.
3. Ar galima įrašą perleisti (replay) su kitu profiliu? Tada B etapą galėtume daryti be naujų šaudymų.
4. Ar `QBTSavedData.json` pakeitimai įsigalioja paspaudus Settings → Refresh, ar reikia paleisti žaidimą iš naujo?
5. Ar galite pridėti būdą paleisti iškart Shooting Range aplinką, be Hub? Pvz., komandinės eilutės parametrą (`-environment ShootingRange`) arba JSON lauką (`project.general.startEnvironment`). Build'e 1.7.0-beta3 tokio nėra: aplinka pasirenkama tik Hub meniu (`HubMenu.Choose`), komandinė eilutė neskaitoma, o `project.general.mode` yra `EWorkingMode` (PRODUCTION/DEBUG).
6. Kas yra tracking CSV `HK_IMU_*` laukai? `RX/RY/RZ` atrodo kaip orientacijos kvaternionas, bet `RW` visada 0; kas yra `PX/PY/PZ` ir `VEL_*`? Koks ginklo giroskopo matavimo diapazonas? Po replikos smūgio IMU orientacija „užšoka“ ~4° daugiau nei sekiklis (8.1). Ar galėtumėte į CSV įrašyti `RW` ir neapdorotą giroskopo kampinį greitį?
7. `Gyro Fire Hold` „frozen hold“ suveikia ir įprastai judant (sekiklio greitis 1,5–2 m/s): rodoma padėtis užšąla iki ~1 s, kol ranka pasislenka 0,1–1,5 m (bandymai 2 ir 5, `computerVision/profiliu_palyginimas.ipynb` 3 skyrius). Ar tai numatyta? Kokia suveikimo sąlyga?
8. `Steady Aim` sustojus palieka ~0,4–0,5° ir ~10 mm nuokrypį, kuris neišnyksta per `driftTime`. Ar drift turėtų pritraukti iki 0?
9. Shooting Range aplinkoje žaidimo kadras 11,7–14,3 ms (70–85 fps), Hub 11,1 ms (90 fps), ta pati VM ir GPU. Kas aplinkoje apkrauna? Ar yra lengvesnis režimas?

## 10. Žurnalas

| Data | Kas padaryta |
|---|---|
| 2026-12-03 | Gautas `1.7.0-beta3`, paruoštas planas, įrankiai `tools/qbt_config.py` (merge, profiles, add-profile), `computerVision/profiles.py` |
| 2026-12-03 | Build'as išpakuotas VM'e `C:\experiences\QB_ShootingRange_1.7.0-beta3\`. Kūrėjų JSON su jų tinklu (`mode 1`, `225.0.0.222`) ginklo nerado; perkėlus V4 `network` bloką (6.1) ginklas prisijungė. Žaidimas skaito `<exe aplankas>\QBTechnologies\QBTSavedData.json` (kito failo nesukūrė). Settings ginklo nerodo, bet šaudymas veikia. `HK416 Static`: stabilus, bet juntamai vėluoja (sutampa su kūrėjo aprašymu) |
