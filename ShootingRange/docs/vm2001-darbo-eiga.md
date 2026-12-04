# maia-2001: darbo eiga ir komandos

Testinė stotis **maia-2001** (`172.16.43.175`) Shooting Range V4 + PICO Business Streaming tyrimams.
Komandos paleidžiamos **savo kompiuteryje** PowerShell lange, nebent nurodyta „VM'e“.

> Pastaba: cloud-atlas repo (`maia-station-ansible/group_vars/proxmox.yml`, `maia-infrastructure/inventory.yml`) 2001 vis dar įrašyta kaip darbinė stotis. Reikia atnaujinti, kad deployment playbook'ai jos netyčia neperrašytų.

## Būsena

| Data | Kas padaryta |
|---|---|
| 2026-12-02 | Surinktas VM inventorius (`Admin/vm-inventory.txt`): VDS 1.34.18, aktyvus OpenXR runtime VDXR, RTX 4070 Ti SUPER, ugniasienė išjungta |
| 2026-12-02 | Išnagrinėtas Shooting Range (`data/sr_inspect.txt`): V4 skirta PICO Business Streaming, ginklas siunčia UDP multicast `239.0.0.222:5005` |
| 2026-12-02 | Paruoštas ginklo paketų įrašymas (`Admin/gun-capture.ps1`), dar nepaleistas |
| 2026-12-02 | Pradėtas PICO Business Streaming diegimas per wizard (`BusinessStreaming-v2.2.0-win32-x64.exe` yra diegimo failas, ne nešiojama programa) |
| 2026-12-02 | PBS įdiegtas: `C:\Program Files\Business Streaming`, `C:\Program Files\Streaming Service`, atnaujinimų programa `C:\Users\Maia\AppData\Local\streamingassistant-updater`. Paruoštas `Admin/pbs-inspect.ps1` |
| 2026-12-02 | Rastas pagrindinis PBS failas `C:\Program Files\Business Streaming\Business Streaming.exe`. Kartu yra `adb.exe`, `capture_server.exe`, `body_tracking.exe`, `log_collector.exe` |
| 2026-12-02 | Akiniai prijungti prie PBS. `gun-capture.ps1` papildytas GPU (`gpu.csv`) ir tinklo (`net.csv`) įrašu. Pirmas bandomasis įrašas: laukiama |
| 2026-12-02 | pktmon realiu laiku: V4 siunčia multicast švyturį `239.0.0.222:5005` (39 B, ~2 Hz); `172.16.43.139` (MAC `3A-0F-02-D7-EA-75`, ne ginklo MAC) atsakė į `:5006` 4 kartus (72 B, 1 Hz). Toliau: nustatyti `.139`, pilnas įrašas su hex ir žymėmis |
| 2026-12-02 | Pirmas pilnas įrašas `C:\Temp\gun\20261202-124021`: 37 496 paketai, 0 prarasta, `gpu.csv` ir `net.csv` įrašyti. Žymių beveik nėra. Laukiama kopijos ir antro bandymo su žymėmis |
| 2026-12-02 | Atliktas 2 bandymas su pilna žymių seka: ramybe → 5 suviai → detuve → ginklas off → ginklas on → stop. Laukiama kopijos į `data\gun\` ir analizės |
| 2026-12-02 | **Ginklo protokolas iš dalies iššifruotas** (`docs/ginklo-protokolas.md`): `.139` = ginklo tinklo modulis; būsenos paketuose šoviniai ir šūvių skaitiklis, 105 B paketas = šūvis, ~120 Hz judesio telemetrija. `tools/pcap_tool.py gunevents` → `gun_events.csv` (2 bandymas: 18 šūvių) |
| 2026-12-02 | Paruoštas VM vaizdo įrašymas `Admin/video-capture.ps1` (ffmpeg iš VDS aplanko, MKV) ir akinių įrašymo instrukcija (7 skyrius). Dar neišbandyta |
| 2026-12-02 | PICO ekrano įrašymas per greituosius nustatymus nepavyko (failas neatsirado). **Veikia palaikius dešiniojo valdiklio fotoaparato mygtuką** (raudonas taškas). Toliau: patikrinti, ar įrašomas PBS transliuojamas V4 vaizdas |
| 2026-12-02 | Bandymas su vaizdu: ginklas + VM video `C:\Temp\gun\20261202-151919` (15:19:19–15:22:10 VM laiku), V4 `TrackingRecordings\2026-12-02_15-18-59_HK416.csv`, akinių įrašas `ScreenRecording_2026.12.02-14.19.44.mp4` (H.264 1920×1920, **30 fps**, 123,1 s, 13:19:44–13:21:47 UTC). Akinių failo pavadinimas = įrašo pradžia akinių laiku (UTC+1), MP4 `creation_time` = pabaiga (UTC). TrackingRecordings nukopijuoti į `data\sr_tracking\` |
| 2026-12-02 | **VM vaizdo įrašymas veikia:** `gun\20261202-151919\video_vm.mkv` 1920×1080, 59 fps, 1 išmestas kadras, ~23 Mbit/s, 13:19:29,6–13:22:03 UTC (dengia akinių įrašą). 2 pora be ginklo: VM `C:\Temp\video\20261202-154500` + akiniai `ScreenRecording_2026.12.02-14.45.31.mp4` (13:45:31–13:48:15 UTC). `video-capture.ps1` pataisytas: `ffmpeg_vm.log` dabar paprastas tekstas (buvo UTF-16), skriptą įkelti iš naujo |
| 2026-12-02 | `video_vm.mkv` negalima prasukti: priverstinai nutrauktas ffmpeg neįrašo indekso (Cues) ir trukmės. `video-capture.ps1 -Action stop` dabar perpakuoja į `video_vm.mp4` (`-c copy`, be perkodavimo). Esami įrašai perpakuojami lokaliai |
| 2026-12-02 | Pirma CV analizė (`computerVision/analyze.py`, 20261202-151919): V4 šūvis ↔ žybsnis VM vaizde ±8 ms (38 iš 57 žybsnių matomi); 105 B ginklo paketas ateina ~200 ms po pirmo serijos šūvio ir ~40 ms po kitų. Akinių absoliutaus vėlinimo išmatuoti negalima (akinių laikrodis). **Kitam bandymui: uždaryti V4 Settings langą VM darbalaukyje** (dengė didžiąją vaizdo dalį) |
| 2026-12-03 | Gautas SR `1.7.0-beta3` su 9 tracking profiliais (`data\game\`). Paruoštas testavimo planas (9 skyrius): `tools/qbt_config.py` (konfigūracijos sujungimas, kad liktų mūsų tinklas), `computerVision/profiles.py` (profilių metrikos), `fetch-data.ps1 -V4 -TrackingSub`. Dar nepaleista |
| 2026-12-03 | 1.7.0-beta3 paleistas iš `C:\experiences\QB_ShootingRange_1.7.0-beta3\`: perkėlus V4 `network` bloką į `<exe>\QBTechnologies\QBTSavedData.json` ginklas prisijungė (komandos: `tyrimas-tracking-profiliai.md` 6.1) |

## Testo sesijos tvarka (santrauka)

Eiliškumas svarbus: **pirma PBS ir akiniai, tik tada Shooting Range V4**.

| # | Veiksmas | Kur | Skyrius |
|---|---|---|---|
| 1 | Sesija `$s` atidaryta | savo PC | 2 |
| 2 | Paleisti PBS (`Start-AsMaia ... Business Streaming.exe`) | VM | 5 |
| 3 | Prijungti akinius prie PBS (PBS lange) | RDP / Apollo | 5 |
| 4 | Ginklas įjungtas | | |
| 5 | Pradėti įrašymą: `gun-capture.ps1 -Action start` (ginklas + GPU + tinklas) | savo PC → VM | 6 |
| 6 | Pažymėti ir paleisti V4 (`Start-AsMaia ... QBTechnologies-ShootingRange.exe`) | VM | 4 |
| 7 | Testo veiksmai su žymėmis (`-Action mark`) | savo PC → VM | 6 |
| 8 | Sustabdyti įrašymą (`-Action stop`) ir parsisiųsti į `data\gun\` | savo PC | 6 |
| 9 | Kol PBS dar veikia: `pbs-inspect.ps1` → `data\pbs_inspect.txt` | savo PC → VM | 5 |

Su vaizdu: tarp 4 ir 5 žingsnių akiniuose pradėti ekrano įrašymą; po 5 žingsnio `video-capture.ps1 -Action start`; prieš 8 žingsnį `video-capture.ps1 -Action stop` (7 skyrius).

---

## 1. Vienkartinis paruošimas (savo kompiuteryje, kaip administratorius)

```powershell
Start-Service WinRM
Set-Item WSMan:\localhost\Client\TrustedHosts -Value "172.16.43.175" -Concatenate -Force
Get-Item WSMan:\localhost\Client\TrustedHosts      # patikrinti
```

VM'e WinRM jau įjungtas (5985/5986 atviri). Jei reikėtų iš naujo, VM'e: `Enable-PSRemoting -Force`.

## 2. Prisijungimas

Yra du būdai, ir jie skiriasi:

| Komanda | Kas vyksta | Kada naudoti |
|---|---|---|
| `Enter-PSSession -ComputerName ...` (arba `Admin/enter-vm.ps1`) | Laikinas ryšys, po `exit` dingsta | Tik pasižvalgyti VM'e |
| `$s = New-PSSession ...` + `Enter-PSSession $s` | Ilgalaikis ryšys `$s`, lieka po `exit` | Kai reikia kopijuoti failus |

```powershell
# Tik nuotolinė konsolė
powershell -ExecutionPolicy Bypass -File C:\Code\Tyrimai\Admin\enter-vm.ps1

# Ilgalaikė sesija (failų kopijavimui)
$s = New-PSSession -ComputerName 172.16.43.175 -Credential (Get-Credential)
$s                       # State turi būti Opened; jei Broken/Closed, sukurti iš naujo
```

**Svarbu:** `Copy-Item -ToSession` ir `-FromSession` vykdomi **savo kompiuteryje**. Jei eilutės pradžioje matote `[172.16.43.175]: PS`, esate VM viduje: pirmiausia `exit`.

## 3. Šablonas: įkelti skriptą → paleisti → parsisiųsti rezultatą

```powershell
Invoke-Command -Session $s { New-Item -ItemType Directory -Force C:\Temp\admin | Out-Null }
Copy-Item C:\Code\Tyrimai\Admin\<skriptas>.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { Set-ExecutionPolicy -Scope Process Bypass -Force; & C:\Temp\admin\<skriptas>.ps1 }
Copy-Item C:\Temp\<rezultatas>.txt -Destination C:\Code\Tyrimai\ShootingRange\data\ -FromSession $s
```

Arba viskas vienu kartu: `Admin/run-vm.ps1` (sukuria sesiją, įkelia, paleidžia, parsisiunčia, uždaro):

```powershell
.\run-vm.ps1 -ComputerName 172.16.43.175 -Script .\sr-inspect.ps1 -Fetch C:\Temp\sr-inspect.txt
```

Jau atlikti pavyzdžiai:

```powershell
# VM inventorius
Copy-Item C:\Code\Tyrimai\Admin\vm-inventory.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { Set-ExecutionPolicy -Scope Process Bypass -Force; & C:\Temp\admin\vm-inventory.ps1 }
Copy-Item C:\Temp\vm-inventory.txt -Destination C:\Code\Tyrimai\Admin\ -FromSession $s

# Shooting Range sandara
Copy-Item C:\Code\Tyrimai\Admin\sr-inspect.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { Set-ExecutionPolicy -Scope Process Bypass -Force; & C:\Temp\admin\sr-inspect.ps1 }
Copy-Item C:\Temp\sr-inspect.txt -Destination C:\Code\Tyrimai\ShootingRange\data\sr_inspect.txt -FromSession $s
```

> Pradiniame `run.txt` buvo kopijuojama į `C:\Documents\Temp\admin\`. Tokio aplanko VM'e nėra, todėl naudokite `C:\Temp\admin\`.

## 4. Programų paleidimas Maia darbalaukyje

Per nuotolinę sesiją tiesiogiai paleista programa veikia **nematomoje fono sesijoje (session 0)**. VR programa ten negauna ekrano ir akinių. Programą reikia paleisti **Maia** sesijoje, o Maia turi būti prisijungusi (`query user`).

Būdas 1: užduočių planuoklis (bet kuriai programai). Įklijuoti VM'e:

```powershell
function Start-AsMaia([string]$Exe, [string]$Name = "RunAsMaia") {
  $a = New-ScheduledTaskAction -Execute $Exe -WorkingDirectory (Split-Path $Exe)
  $p = New-ScheduledTaskPrincipal -UserId "Maia" -LogonType Interactive
  Register-ScheduledTask -TaskName $Name -Action $a -Principal $p -Force | Out-Null
  Start-ScheduledTask -TaskName $Name
}

Start-AsMaia "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies-ShootingRange.exe" "RunV4"

# Patikrinti
Get-Process | Where-Object { $_.Name -match "ShootingRange|Business|PICO|Streaming" } | Select Name, Id, Path
Get-ScheduledTaskInfo -TaskName "RunV4" | Select LastRunTime, LastTaskResult

# Išvalyti užduotį (programa toliau veikia)
Unregister-ScheduledTask -TaskName "RunV4" -Confirm:$false
```

Stabdymas:

```powershell
# 1 būdas: sustabdyti užduotį (nutraukia jos paleistą procesą)
Stop-ScheduledTask -TaskName "RunV4"

# 2 būdas: pagal proceso pavadinimą
Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force

# Patikrinti ir išvalyti
Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue
Unregister-ScheduledTask -TaskName "RunV4" -Confirm:$false

# PBS analogiškai
Stop-ScheduledTask -TaskName "RunPBS"
```

Iš nuotolinės sesijos langas uždaromas tik priverstinai (jis kitoje sesijoje), todėl `Player.log` pabaiga gali būti neįrašyta. Jei V4 paleista per agentą, stabdyti per agentą (`"action":"stop"`).

Būdas 2: stoties agentas (patirtims iš `C:\experiences`). Paleidžia tą patį `.exe`, kurio kelias nurodytas `metadata.json`:

```powershell
$key = (Select-String -Path C:\Station-Agent\configs\config.yaml -Pattern 'api_key:\s*"?([^"\s]+)').Matches[0].Groups[1].Value
$h = @{ Authorization = "Bearer $key" }
Invoke-RestMethod http://localhost:8087/experience -Method Post -Headers $h -ContentType 'application/json' -Body '{"id":"VRShootingRange-V4","action":"start"}'
Invoke-RestMethod http://localhost:8087/experience -Headers $h        # kas veikia
# Stabdyti: tas pats POST su "action":"stop"
```

> `C:\Program Files (x86)\Steam\streaming_client.exe` yra Steam Remote Play, **ne** PICO Business Streaming.

## 5. PICO Business Streaming (PBS)

- Diegimo failas: `C:\experiences\VRShootingRange-V4\BusinessStreaming-v2.2.0-win32-x64.exe` (228 MB, „PICO Streaming Team“).
- Paleidus per `Start-AsMaia`, Maia darbalaukyje atsidaro diegimo wizard (licencija, Next). **2026-12-02 diegiama rankiniu būdu per wizard.**
- Prieš diegiant: **Proxmox snapshot**.
- Po įdiegimo pirmą kartą reikės susieti akinius PBS lange (per RDP arba Apollo konsolę).
- Tikėtina, kad PBS pakeis aktyvų OpenXR runtime iš VDXR į savo. Patikrinti: `(Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1).ActiveRuntime`.

Kur įsidiegė:

```powershell
Get-ChildItem "C:\Program Files", "C:\Program Files (x86)", "C:\Users\Maia\AppData\Local\Programs" -Directory -EA SilentlyContinue |
  Where-Object Name -match "Business|PICO|Streaming" | Select FullName
```

Rezultatas (2026-12-02):

```
C:\Program Files\Business Streaming
C:\Program Files\Streaming Service
C:\Users\Maia\AppData\Local\streamingassistant-updater
```

### PBS paleidimas per sesiją (VM'e, `Enter-PSSession $s`)

```powershell
# 1. Rasti PBS .exe (pagrindinis paprastai didžiausias, ne Uninstall*.exe ar elevate.exe)
Get-ChildItem "C:\Program Files\Business Streaming" -Filter *.exe | Select Name, @{n='MB';e={[math]::Round($_.Length/1MB,1)}}

# 1b. Jei nieko nerado: ieškoti ir pakatalogiuose
Get-ChildItem "C:\Program Files\Business Streaming", "C:\Program Files\Streaming Service" -Recurse -Filter *.exe -EA SilentlyContinue |
  Select FullName, @{n='MB';e={[math]::Round($_.Length/1MB,1)}} | Sort MB -Descending

# 2. Start-AsMaia funkcija iš 4 skyriaus (jei dar neįklijuota šioje sesijoje)

# 3. Paleisti (pagrindinis .exe patvirtintas 2026-12-02)
Start-AsMaia "C:\Program Files\Business Streaming\Business Streaming.exe" "RunPBS"

# 4. Patikrinti
Start-Sleep 5
Get-Process | Where-Object { $_.Path -like "C:\Program Files\Business Streaming*" -or $_.Path -like "C:\Program Files\Streaming Service*" } | Select Name, Id, Path
```

PBS langas atsidaro Maia darbalaukyje: akinių susiejimas matomas per RDP arba Apollo konsolę.

`C:\Program Files\Business Streaming` .exe failai (2026-12-02):

| Failas | MB | Pastaba tyrimams |
|---|---|---|
| `Business Streaming.exe` | 170.1 | **Pagrindinė programa**, ją paleidžiame |
| `adb.exe` | 2.5 | PBS bendrauja su akiniais per adb: galimas kelias akinių vaizdo įrašymui ir metrikoms |
| `capture_server.exe` | 1.5 | Galimai vaizdo įrašymas ar transliavimas, ištirti |
| `body_tracking.exe` | 0.2 | Tikriausiai PICO Motion Tracker (ginklo ir dėtuvių sekikliai) |
| `log_collector.exe`, `log_scan.exe` | 0.1 | Žurnalų rinkimas: ieškoti, kur rašomi žurnalai |
| `pico_setting.exe` | 0.3 | Nustatymai (bitų srautas, kodekas, raiška?) |
| `StreamingServiceSetup.exe` | 54.4 | „Streaming Service“ diegimo failas |
| `elevation_service.exe`, `port_occupation_detect.exe`, `staticip_scan.exe` | | Pagalbiniai |
| `dump_reporter.exe`, `parfait_crash_handler.exe`, `tt_crash_reporter.exe` | | Klaidų ataskaitos |
| `Uninstall Business Streaming.exe` | 0.4 | Pašalinimas |

### Ar akiniai matomi per PBS adb (VM'e, tik skaito)

```powershell
& "C:\Program Files\Business Streaming\adb.exe" devices -l
```

Jei akiniai matomi, per šį adb galima bandyti akinių vaizdo įrašymą ir metrikas. Jei sąrašas tuščias, PBS jungiasi be adb (per Wi-Fi protokolą).

### PBS išnagrinėjimas (`Admin/pbs-inspect.ps1`)

Tik skaito: paslaugos, procesai, prievadai, OpenXR runtime, konfigūracija, žurnalai. Geriausia leisti, kai PBS paleistas ir akiniai prijungti. Savo kompiuteryje:

```powershell
Copy-Item C:\Code\Tyrimai\Admin\pbs-inspect.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { Set-ExecutionPolicy -Scope Process Bypass -Force; & C:\Temp\admin\pbs-inspect.ps1 }
Copy-Item C:\Temp\pbs-inspect.txt -Destination C:\Code\Tyrimai\ShootingRange\data\pbs_inspect.txt -FromSession $s
```

Tylusis diegimas kitoms stotims (vėliau). Pirmiausia nustatyti diegimo programos tipą:

```powershell
$f = "C:\experiences\VRShootingRange-V4\BusinessStreaming-v2.2.0-win32-x64.exe"
$fs = [IO.File]::OpenRead($f); $buf = New-Object byte[] (8MB); $null = $fs.Read($buf, 0, $buf.Length); $fs.Close()
$txt = [Text.Encoding]::ASCII.GetString($buf)
foreach ($k in "Nullsoft", "NSIS", "Inno Setup", "InstallShield", "WiX", "Squirrel", "electron-builder") { if ($txt -match [regex]::Escape($k)) { "Rasta: $k" } }
```

| Tipas | Raktai |
|---|---|
| NSIS | `/S` |
| Inno Setup | `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART` |

```powershell
$a = New-ScheduledTaskAction -Execute $f -Argument "/S"
$p = New-ScheduledTaskPrincipal -UserId "Maia" -LogonType Interactive -RunLevel Highest
Register-ScheduledTask -TaskName "InstallPBS" -Action $a -Principal $p -Force | Out-Null
Start-ScheduledTask -TaskName "InstallPBS"
```

## 6. Ginklo (HK416) paketai

Žinoma iš V4 `QBTSavedData.json`: multicast `239.0.0.222:5005`, ginklo MAC `44:B1:76:A8:E9:7C`. Ginklo IP nereikia.

### Greitas patikrinimas realiu laiku (VM'e, `Enter-PSSession $s`)

```powershell
# Kas klauso 5005 (kai V4 paleistas)
Get-NetUDPEndpoint -LocalPort 5005 | Select LocalAddress, LocalPort, @{n='Proc';e={(Get-Process -Id $_.OwningProcess).Name}}

pktmon filter remove
pktmon filter add GUN -t UDP -p 5005
pktmon filter add GUNMAC -m 44-B1-76-A8-E9-7C
pktmon start --capture --comp nics --pkt-size 0 --log-mode real-time
# Ctrl+C, tada:
pktmon stop
pktmon filter remove
```

Realaus laiko režimas rodo tik antraštes, be paketų turinio. Turiniui reikia pilno įrašo (žemiau).

Pirmas stebėjimas (2026-12-02 12:32, V4 + PBS):

| Kryptis | Iš → į | Dydis | Dažnis |
|---|---|---|---|
| Tx | `172.16.43.175:5005` → `239.0.0.222:5005` (multicast) | 39 B | ~2 Hz (V4 švyturys?) |
| Tx | `172.16.43.175:5005` → `239.0.0.222:5005` | 16 B | vieną kartą |
| Rx | `172.16.43.139:5005` (MAC `3A-0F-02-D7-EA-75`) → `172.16.43.175:5006` | 72 B | 1 Hz, tik 4 paketai, paskui nutrūko |

Kas yra `.139` (akiniai, ginklo imtuvas ar ginklas)? Patikrinti VM'e:

```powershell
Get-NetNeighbor -IPAddress 172.16.43.139 | Select IPAddress, LinkLayerAddress, State
ping -a -n 1 172.16.43.139
```

Jei realiu laiku nieko nerodo (WinRM kaupia išvestį), naudoti skaitiklius:

```powershell
pktmon start --capture --comp nics
pktmon counters          # kartoti šaudant
pktmon stop
```

### Pilnas įrašas su žymėmis (`Admin/gun-capture.ps1`)

Vienu metu įrašo: ginklo paketus (`gun.etl` → `gun.pcapng`, `gun.txt`), GPU/NVENC kas 1 s (`gpu.csv`), tinklo srautą kas 1 s (`net.csv`), žymes (`markers.csv`, UTC ms), būseną prieš ir po (`state-*.txt`).
`gpu.csv` ir `net.csv` laikas yra VM vietinis (UTC+2/+3), `markers.csv` yra UTC.

Prieš pradedant: PBS paleistas, akiniai prijungti, ginklas įjungtas (žr. „Testo sesijos tvarka“).

```powershell
# Savo kompiuteryje
Copy-Item C:\Code\Tyrimai\Admin\gun-capture.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action start }

# Žymė prieš kiekvieną veiksmą
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "ramybe" }

# V4 paleidimas Maia darbalaukyje (Start-AsMaia apibrėžiama sesijoje $s, žr. 4 skyrių)
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "V4 paleistas" }
Invoke-Command -Session $s { Start-AsMaia "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies-ShootingRange.exe" "RunV4" }

# ...testo veiksmai su žymėmis...

Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action stop }
New-Item -ItemType Directory -Force C:\Code\Tyrimai\ShootingRange\data\gun | Out-Null
Copy-Item C:\Temp\gun\* -Destination C:\Code\Tyrimai\ShootingRange\data\gun\ -Recurse -FromSession $s

# Arba tik vieną konkretų įrašą
Copy-Item C:\Temp\gun\20261202-124021 -Destination C:\Code\Tyrimai\ShootingRange\data\gun\ -Recurse -FromSession $s
```

Patikrinti, ar įrašymas tikrai sustabdytas:

```powershell
Invoke-Command -Session $s {
  "current.txt yra: $(Test-Path C:\Temp\gun\current.txt)"          # turi būti False
  pktmon status
  Get-Process nvidia-smi, typeperf -EA SilentlyContinue | Select Name, Id   # turi būti tuščia
  Get-ChildItem C:\Temp\gun -Directory | Select Name
}
```

Kiekvienas `start` sukuria naują aplanką `C:\Temp\gun\<data-laikas>`, todėl ankstesni įrašai neperrašomi. Kol įrašymas vyksta, yra `C:\Temp\gun\current.txt`, o naujas `start` atsisako pradėti, kol ankstesnis nesustabdytas.

### Bandymų žurnalas

| # | Aplankas | Kas atlikta | Pastabos |
|---|---|---|---|
| 1 | `20261202-124021` | `start` → `ramybe` → `V4 paleistas` → `stop` | 37 496 paketai; ginklas prisijungęs, šūvių nėra |
| 2 | `20261202-130415` | Pilna seka su žymėmis (žemiau) | 10 005 paketai. Ginklas prisijungė tik po `ginklas on`; po to **18 šūvių (6 serijos po 3)**. Dėtuvės keitimas neužfiksuotas. Žr. `ginklo-protokolas.md` |

Analizė savo kompiuteryje (`Tyrimai/tools/pcap_tool.py`, Python 3, be papildomų bibliotekų):

```powershell
cd C:\Code\Tyrimai\tools
python pcap_tool.py flows     ..\ShootingRange\data\gun\20261202-130415   # srautai
python pcap_tool.py periods   ..\ShootingRange\data\gun\20261202-130415   # paketai pagal žymes
python pcap_tool.py dump      ..\ShootingRange\data\gun\20261202-130415 src=172.16.43.139 len=105
python pcap_tool.py gunevents ..\ShootingRange\data\gun\20261202-130415   # -> gun_events.csv
```

Grafikai naršyklėje (JupyterLab, aplinka `Tyrimai\.venv`):

```powershell
cd C:\Code\Tyrimai
.\.venv\Scripts\jupyter lab analysis\bandymas.ipynb
```

Notebook'e pakeisti `BANDYMAS = "..."` ir *Run → Run All Cells*. Notebook'as generuojamas iš `analysis\make_bandymas_nb.py`.

2 bandymo seka, paleista 2026-12-02 (po `start`):

```powershell
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "ramybe" }
# → 30 s nieko nedaryta

Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "5 suviai" }
# → 5 pavieniai šūviai kas ~5 s

Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "detuve" }
# → ištraukta dėtuvė, palaukta 3 s, įdėta

Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "ginklas off" }
# → ginklas išjungtas, palaukta 10 s

Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "ginklas on" }
# → ginklas įjungtas, palaukta, kol prisijungs

Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action stop }
```

Testo veiksmai: `ramybe` (30 s) → `V4 paleistas` (palaukti, kol ginklas prisijungs) → `5 suviai` (kas ~5 s) → `detuve` (ištraukti, palaukti 3 s, įdėti) → `serija` (gaidukas 3 s) → `lazeris`.

## 7. Vaizdo įrašymas

Transliuoja **PICO Business Streaming** (ne VDS). Vaizdas imamas dviejuose taškuose:

| Taškas | Kas | Kaip |
|---|---|---|
| ① VM | V4 atvaizduotas vaizdas prieš PBS kodavimą | `Admin/video-capture.ps1` (ffmpeg Maia sesijoje) |
| ④ Akiniai | Ką mato žmogus po kodavimo, Wi-Fi ir dekodavimo | PICO ekrano įrašymas arba `scrcpy` per USB |

### ① VM vaizdas (`Admin/video-capture.ps1`)

- ffmpeg: `C:\Program Files\Virtual Desktop Streamer\ffmpeg.exe` (ateina su VDS).
- Įrašo visą darbalaukį (`gdigrab`), 60 fps, NVENC H.264 25 Mbit/s → `video_vm.mkv`.
- Jei vyksta `gun-capture.ps1` įrašas, rašo į tą patį aplanką ir prideda žymes `video_start`/`video_stop`.
- `video_vm_start_utc.txt`: UTC ms prieš ffmpeg paleidimą (apytikslis sinchronizavimas; tikslus pagal šūvius).

```powershell
# Savo kompiuteryje
Copy-Item C:\Code\Tyrimai\Admin\video-capture.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action start }
# ... testas ...
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action stop }
```

Rizikos, kurias tikrinsime pirmame bandyme:
- **NVENC dalijasi PBS:** papildomas kodavimas gali paveikti PBS srautą. Žiūrėti `gpu.csv` (`utilization.encoder`). Jei trukdo: `-Encoder libx264` (apkrauna CPU).
- **Juodas vaizdas:** jei V4 veikia išskirtiniame pilno ekrano režime, `gdigrab` gali įrašyti juodą kadrą. Tada bandysime `ddagrab`.
- `ffmpeg_vm.log`: klaidos ir faktinis fps.

### ④ Akinių vaizdas

1 variantas: **PICO sistemos ekrano įrašymas** (paprasčiausia):
1. Akiniuose: greitieji nustatymai → ekrano įrašymas (Record). Pradėti **prieš** `gun-capture start`.
2. Testo pabaigoje sustabdyti.
3. Failą perkelti per USB į kompiuterį (akiniai kaip MTP įrenginys, aplankas su įrašais) → `data\gun\<aplankas>\video_hmd.mp4`.
4. Užrašyti apytikslį pradžios laiką (sinchronizuosime pagal šūvius).

2 variantas: **`scrcpy` per USB** į nešiojamą kompiuterį (tikslesnis laikas, bet su laidu):
- Akiniuose įjungti kūrėjo režimą ir USB derinimą, prijungti laidą.
- `scrcpy --no-audio --record video_hmd.mkv` (laikas pagal nešiojamo kompiuterio laikrodį).
- **Ne per Wi-Fi**, kad nekonkuruotų su PBS srautu.

PICO įrašas yra **vienos akies** vaizdas (1920×1920, 30 fps). Akies pasirinkimo nustatymas nerastas; tikėtina kairė, reikia patikrinti. Nustatymai: Settings → General → Screen Mirroring, Recording, and Screenshots (patikrinti, ar yra akies, raiškos ir fps parinktys). Patikrinimas: taikiklyje nusitaikyti kaire akimi į taikinio centrą ir palaikyti 3 s; jei įraše taikiklis sutampa su centru, įrašoma kairė akis.

Abiem atvejais akinių įrašymas šiek tiek apkrauna akinius (įvertinsime lyginant su įrašu be jo).

Akinių įrašo perkėlimas į kompiuterį:

| Būdas | Kaip | Pastabos |
|---|---|---|
| **USB laidas** (pradžiai) | Akiniai prie kompiuterio → Explorer (MTP) → aplankas su ekrano įrašais | Patikima, nieko diegti nereikia |
| Belaidis FTP | Vieną kartą per USB įdiegti failų tvarkyklę su FTP serveriu (pvz., CX File Explorer) → pasiimti failus per Wi-Fi | Tik **po sesijos** (nekonkuruoti su PBS) |
| PICO telefono programa | Medijos sinchronizavimas į telefoną | Lėta, sunku automatizuoti |

Belaidžio adb vartotojiškuose PICO nėra (žr. `cloud-atlas/vr-metrics-exporter/context.md`), todėl `scrcpy` ir adb reikia laido.

### A. Greitas VM vaizdo patikrinimas (~30 s, be ginklo)

Tikslas: ar ffmpeg pasileidžia Maia sesijoje ir ar V4 vaizdas **ne juodas**. PBS ir V4 jau veikia.

```powershell
# Savo kompiuteryje
Copy-Item C:\Code\Tyrimai\Admin\video-capture.ps1 -Destination C:\Temp\admin\ -ToSession $s
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action start }
# laukti ~20 s; akiniuose pajudėti, kad vaizdas keistųsi
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action stop }
Invoke-Command -Session $s { Get-ChildItem C:\Temp\video -Recurse | Select-Object FullName, Length }
# parsisiųsti (pakeisti <aplankas> į rodomą pavadinimą)
Copy-Item C:\Temp\video\<aplankas> -Destination C:\Code\Tyrimai\ShootingRange\data\video\ -Recurse -FromSession $s
```

Tikrinti: `video_vm.mkv` dydis > 0 ir atsidaro (VLC / Media Player), vaizde V4, ne juodas ekranas; `ffmpeg_vm.log` be klaidų.
Jei `ffmpeg nepasileido`: atsiųsti `ffmpeg_vm.log` ir `Invoke-Command -Session $s { query user }` išvestį.

### B. Paprastas bandymas su vaizdu (be rankinių žymių)

Dėmesys vaizdui: kas vyksta, nustatys CV iš vaizdo. Ginklo paketai įrašomi kaip **tikrieji šūviai**, kad būtų galima patikrinti CV (žymės `video_start`/`video_stop` įrašomos automatiškai).

**Laikas.** Ginklo paketai ir VM vaizdas naudoja tą patį VM laikrodį (`video_vm_start_utc.txt`). Akinių įrašas turi tik apytikslį laiką: failo pavadinimą arba sukūrimo laiką, o akinių laikrodis gali skirtis nuo VM per šimtus ms ar sekundes. Todėl akinių vaizdas sulygiuojamas **pagal šūvius**:
- **sinchronizavimo šūvis pradžioje:** vienas pavienis šūvis po ~5 s ramybės. Jis matomas ginklo pakete (ms tikslumu), VM vaizde ir akinių vaizde, todėl duoda poslinkį;
- **sinchronizavimo šūvis pabaigoje:** dar vienas pavienis šūvis po ~5 s ramybės. Jis parodo, ar laikrodžiai nenuslinko per įrašą;
- likę šūviai patikrina sulygiavimą.

**Eiliškumas.** Akinių įrašymas pradedamas **pirmas** ir sustabdomas **paskutinis**, kad apimtų visą įrašą.

| # | Veiksmas | Kur |
|---|---|---|
| 1 | PBS paleistas, akiniai prijungti, V4 veikia, ginklas įjungtas ir prisijungęs. Akiniuose išjungtas dvigubo bakstelėjimo passthrough | VM / akiniai |
| 2 | **V4: Settings → PICO → Record Tracking įjungti → Save** | akiniai (V4 meniu) |
| 3 | **Akiniuose pradėti ekrano įrašymą** (dešiniojo valdiklio fotoaparato mygtuką **palaikyti**; trumpas paspaudimas = tik ekrano nuotrauka; arba greitieji nustatymai → Record). Įrašant **viršuje dešinėje raudonas taškas**; sustabdyti dar kartą palaikius. Failai: `Movies/ScreenRecording` arba „File Manager“. Nustatymai (neišbandyta): **Camera išjungta** (be realaus pasaulio kameros vaizdo), **Uninterrupted capture įjungta** (kad įrašymas nesustotų). Pasižymėti laikrodžio laiką | akiniai |
| 4 | `gun-capture.ps1 -Action start` | savo PC → VM |
| 5 | `video-capture.ps1 -Action start` (laukti žalio „Video įrašymas pradėtas“) | savo PC → VM |
| 6 | ~5 s ramybės → **1 pavienis sinchronizavimo šūvis** | akiniai + ginklas |
| 7 | ~2–3 min. laisvai: ramybė, pavieniai šūviai, serijos, dėtuvės keitimas, dairymasis | akiniai + ginklas |
| 8 | ~5 s ramybės → **1 pavienis sinchronizavimo šūvis** | akiniai + ginklas |
| 9 | `video-capture.ps1 -Action stop` | savo PC → VM |
| 10 | `gun-capture.ps1 -Action stop` | savo PC → VM |
| 11 | **Akiniuose sustabdyti įrašymą** | akiniai |
| 12 | **V4: Settings → PICO → Record Tracking išjungti → Save** | akiniai (V4 meniu) |
| 13 | Parsisiųsti VM aplanką ir `TrackingRecordings`; akinių įrašą per USB → `video_hmd.mp4` tame pačiame aplanke, originalų failo pavadinimą užrašyti į `video_hmd_info.txt` | savo PC |
| 14 | `TrackingRecordings` nusiųsti SR kūrėjui (Fire Hold derinimui) | |

```powershell
# Savo kompiuteryje. Prieš tai: V4 Record Tracking įjungtas (2), akiniuose pradėtas ekrano įrašymas (3)
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action start }
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action start }
# 5 s ramybės -> 1 šūvis; 2-3 min. laisvai; 5 s ramybės -> 1 šūvis
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action stop }
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action stop }
# akiniuose sustabdyti įrašymą; V4 Record Tracking išjungti -> Save
Copy-Item C:\Temp\gun\<aplankas> -Destination C:\Code\Tyrimai\ShootingRange\data\gun\ -Recurse -FromSession $s
Invoke-Command -Session $s { Get-ChildItem "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\TrackingRecordings" | Select-Object Name, Length, LastWriteTime }
Copy-Item "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\TrackingRecordings" -Destination C:\Code\Tyrimai\ShootingRange\data\gun\<aplankas>\ -Recurse -FromSession $s
# akinių įrašą per USB nukopijuoti į data\gun\<aplankas>\video_hmd.mp4
```

Pirmame bandyme patikrinti akinių įrašą:
- ar jame matomas **PBS transliuojamas V4 vaizdas**, ne juodas ekranas ar tik sistemos meniu;
- skiriamoji geba ir fps (jei PICO įrašymo nustatymuose galima, rinktis didžiausią fps);
- ar įrašymas nesukelia strigimų akiniuose.

### V4 „Record Tracking“ (SR komandos prašymas)

Tai **V4 žaidimo vidinis** sekimo įrašas (ne PICO ekrano įrašymas). SR kūrėjas jį naudoja ginklo „Fire Hold“ nustatymui derinti; mums tai papildomas žaidimo duomenų šaltinis su laiko žymomis.

Įjungimas, išjungimas ir parsisiuntimas įtraukti į B bandymą (2, 12, 13 žingsniai). Kelias `<root>/QBTechnologies/TrackingRecordings/` laikomas V4 diegimo aplanku, nes ten yra `QBTechnologies\QBTSavedData.json` (nepatikrinta).

Jei aplanko ten nėra, ieškoti: `Invoke-Command -Session $s { Get-ChildItem C:\experiences\VRShootingRange-V4, C:\Users\Maia\AppData\LocalLow\QBTechnologies -Recurse -Directory -Filter TrackingRecordings }`.

Akiniuose verta išjungti **dvigubo bakstelėjimo passthrough** (PICO nustatymai), nes šautuvas atsitrenkęs į akinius jį įjungia (SR kūrėjo pastaba).

### Duomenų parsisiuntimas po bandymo (VM vaizdas, ginklas, V4 TrackingRecordings)

**Paprasčiausia: `Admin/fetch-data.ps1`** (savo kompiuteryje, ne VM viduje). Parsisiunčia viską, ko dar nėra lokaliai: `C:\Temp\gun\*` → `data\gun\`, `C:\Temp\video\*` → `data\video\vm\`, nauji `TrackingRecordings` → `data\sr_tracking\`, V4 `Player.log` + `QBTSavedData.json` → `data\sr_logs\<data-laikas>\`. Jau esančių neperrašo, vykstančio įrašo nekopijuoja.

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force                              # kartą šiame lange (ne "powershell -ExecutionPolicy ...": naujas procesas nemato $s)
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -List                      # tik parodyti, kas bus kopijuojama (su MB)
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s                            # kopijuoti
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -Skip 20261202-150211      # praleisti didelį aplanką
```

**Dideli video failai per WinRM gali būti nukopijuoti nepilnai be klaidos** (2026-12-02: `150211` 408 iš ~514 MB, `154500` 244 iš 627 MB). `fetch-data.ps1` dabar lygina dydžius. Vieno failo pakartotinis kopijavimas ir patikrinimas:

```powershell
Copy-Item C:\Temp\video\20261202-154500\video_vm.mkv -Destination C:\Code\Tyrimai\ShootingRange\data\video\vm\20261202-154500\ -FromSession $s
Copy-Item C:\Temp\gun\20261202-150211\video_vm.mkv -Destination C:\Code\Tyrimai\ShootingRange\data\gun\20261202-150211\ -FromSession $s
Invoke-Command -Session $s { (Get-Item C:\Temp\video\20261202-154500\video_vm.mkv).Length, (Get-Item C:\Temp\gun\20261202-150211\video_vm.mkv).Length }
(Get-Item C:\Code\Tyrimai\ShootingRange\data\video\vm\20261202-154500\video_vm.mkv).Length, (Get-Item C:\Code\Tyrimai\ShootingRange\data\gun\20261202-150211\video_vm.mkv).Length
```

Jei kopijuojant `gpu.csv`/`net.csv` užrakinti („being used by another process“): liko veikiantys `nvidia-smi`/`typeperf` nuo nesustabdyto įrašo. Sustabdyti ir nukopijuoti iš naujo (nuo 2026-12-02 `gun-capture.ps1` juos stabdo automatiškai per `start` ir `stop`):

```powershell
Invoke-Command -Session $s { Get-CimInstance Win32_Process -Filter "Name='nvidia-smi.exe' OR Name='typeperf.exe'" | Select-Object ProcessId, Name, CommandLine | Format-List }
Invoke-Command -Session $s { Get-CimInstance Win32_Process -Filter "Name='nvidia-smi.exe' OR Name='typeperf.exe'" | Where-Object { $_.CommandLine -like "*C:\Temp\gun*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force } }
Copy-Item C:\Temp\gun\<aplankas>\gpu.csv, C:\Temp\gun\<aplankas>\net.csv -Destination C:\Code\Tyrimai\ShootingRange\data\gun\<aplankas>\ -FromSession $s
```

Akinių įrašai perkeliami atskirai per USB → `data\video\akiniai\` (suporuojama pagal MP4 laiką).

Rankiniu būdu (tas pats, atskiromis komandomis):

V4 pats įrašo sekimo duomenis į `...\ShootingRange\QBTechnologies\TrackingRecordings` (formatas dar netirtas).

```powershell
# Savo kompiuteryje
# 1. Kokie aplankai ir failai yra (paskutinis = šio bandymo)
Invoke-Command -Session $s { Get-ChildItem C:\Temp\gun, C:\Temp\video -Directory -EA SilentlyContinue | Sort-Object LastWriteTime | Select-Object FullName, LastWriteTime }
Invoke-Command -Session $s { Get-ChildItem C:\Temp\gun\<aplankas> | Select-Object Name, Length }
Invoke-Command -Session $s { Get-ChildItem "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\TrackingRecordings" -Recurse | Select-Object FullName, Length, LastWriteTime }

# 2. Parsisiųsti (pakeisti <aplankas>)
$d = "<aplankas>"
Copy-Item "C:\Temp\gun\$d" -Destination C:\Code\Tyrimai\ShootingRange\data\gun\ -Recurse -FromSession $s
Copy-Item "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\TrackingRecordings\*" -Destination C:\Code\Tyrimai\ShootingRange\data\sr_tracking\ -FromSession $s
```

`TrackingRecordings`: kiekvienam V4 šaudymo raundui `yyyy-MM-dd_HH-mm-ss_HK416.csv` + `_summary.txt` (2026-12-02: 5 poros, ~19 MB). Kopijuojami visi į `data\sr_tracking\` (prieš tai `New-Item -ItemType Directory -Force C:\Code\Tyrimai\ShootingRange\data\sr_tracking`); su bandymu siejama pagal laiką.

Jei `video_vm.mkv` nėra ginklo aplanke (video buvo paleistas be `gun-capture`), jis yra `C:\Temp\video\<aplankas>`. Akinių įrašas → `data\gun\<aplankas>\video_hmd.mp4`.

### C. Bandymas su žymėmis (vėliau, jei reikės)

1. PBS paleistas, akiniai prijungti, ginklas **įjungtas ir prisijungęs**.
2. Akiniuose pradėti ekrano įrašymą.
3. `gun-capture.ps1 -Action start` → `video-capture.ps1 -Action start`.
4. V4 paleistas → žymės ir veiksmai: `ramybe` (20 s), `pavienis` (3 šūviai), `detuve`, `serija` (2 paspaudimai).
5. `video-capture.ps1 -Action stop` → `gun-capture.ps1 -Action stop`. Akiniuose sustabdyti įrašymą.
6. Parsisiųsti aplanką ir įdėti akinių įrašą į jį (`video_hmd.mp4`).

```powershell
# Savo kompiuteryje (PBS veikia, akiniai prijungti, ginklas įjungtas; akiniuose įrašymas pradėtas)
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action start }
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action start }
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "V4 paleistas" }
Invoke-Command -Session $s { Start-AsMaia "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies-ShootingRange.exe" "RunV4" }   # jei dar nepaleistas
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "ramybe" }     # 20 s nieko nedaryti
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "pavienis" }   # 3 pavieniai šūviai
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "detuve" }     # pakeisti dėtuvę
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action mark -Note "serija" }     # 2 paspaudimai serijos režimu
Invoke-Command -Session $s { & C:\Temp\admin\video-capture.ps1 -Action stop }
Invoke-Command -Session $s { & C:\Temp\admin\gun-capture.ps1 -Action stop }
# akiniuose sustabdyti įrašymą
Copy-Item C:\Temp\gun\<aplankas> -Destination C:\Code\Tyrimai\ShootingRange\data\gun\ -Recurse -FromSession $s
# akinių įrašą per USB nukopijuoti į data\gun\<aplankas>\video_hmd.mp4
```

## 8. Žinomi spąstai

- **Session 0:** GUI ir VR programos per nuotolinę sesiją paleidžiamos tik per `Start-AsMaia` arba agentą.
- **Notepad skriptuose:** nuotolinėje sesijoje skriptas pakibtų ant nematomo lango, todėl skriptai tikrina `$PSSenderInfo`.
- **HKCU nuotoliniu būdu** yra prisijungusio naudotojo registras, ne Maia (nebent jungiatės kaip Maia).
- **Lietuviškos raidės `.ps1` failuose:** saugoti UTF-8 su BOM, nes Windows PowerShell 5.1 kitaip skaito ANSI.
- **Pakeitimai VM'e:** prieš kiekvieną diegimą Proxmox snapshot.

## 8a. Kiti VM'ai (1001 = ?, 3001 = 172.16.43.179): PBS „connected“, bet akiniuose nėra vaizdo

2026-12-03, maia-3001: PBS 2.2.0 rodo akinius prisijungusius, akiniuose vaizdo nėra net be žaidimo.
Patikrinta ir sutampa su veikiančiu 2001: Maia `console`/Active; NVIDIA + Virtual Display Driver 1920; PBS
procesai sesijoje 1; `ps_service` Running; NVENC `sessionCount` 1; užkarda išjungta; ping į akinius
(172.16.43.104) veikia; PBS 2.2.0.0.

**Priežastis:** 3001 PBS nebuvo nustatytas kaip numatytasis OpenXR runtime. [GUI] PBS → Settings → nustatyti PBS
kaip default OpenXR runtime. Naujame VM'e tikrinti pirmiausia:

```powershell
# [VM] turi rodyti PICO/PBS .json (ne SteamVR, ne tuščia)
(Get-ItemProperty 'HKLM:\SOFTWARE\Khronos\OpenXR\1' -EA SilentlyContinue).ActiveRuntime
(Get-ItemProperty 'HKCU:\SOFTWARE\Khronos\OpenXR\1' -EA SilentlyContinue).ActiveRuntime
```

```powershell
# [PC] vieną kartą (administratorius): Set-Item WSMan:\localhost\Client\TrustedHosts -Value "172.16.43.179" -Concatenate -Force
# [VM 3001 GUI, administratorius] jei "Access is denied":
#   Enable-PSRemoting -Force
#   New-ItemProperty HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System -Name LocalAccountTokenFilterPolicy -Value 1 -PropertyType DWord -Force
$s3 = New-PSSession -ComputerName 172.16.43.179 -Credential (Get-Credential "172.16.43.179\<vardas>")

# [VM] patikrinimų rinkinys (paleisti 3001 ir 2001, palyginti)
quser
Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, CurrentHorizontalResolution, Status
Get-CimInstance Win32_Service | Where-Object { $_.PathName -match 'Streaming|Business|PICO' } | Select-Object Name, State, StartMode
Get-Process | Where-Object { $_.Path -match 'Streaming|Business|PICO' } | Select-Object Name, Id, SessionId
nvidia-smi --query-gpu=encoder.stats.sessionCount --format=csv
Get-NetFirewallProfile | Select-Object Name, Enabled
(Get-Item "C:\Program Files\Business Streaming\Business Streaming.exe").VersionInfo.ProductVersion

# [PC] PBS žurnalai ir nustatymai abiejuose VM'uose (palyginimui)
Invoke-Command -Session $s3 { New-Item -ItemType Directory -Force C:\Temp\admin | Out-Null }
Copy-Item C:\Code\Tyrimai\Admin\pbs-inspect.ps1 -Destination C:\Temp\admin\ -ToSession $s3
Invoke-Command -Session $s3 { powershell -ExecutionPolicy Bypass -File C:\Temp\admin\pbs-inspect.ps1 }
Copy-Item C:\Temp\pbs-inspect.txt -Destination C:\Code\Tyrimai\Admin\pbs-inspect_3001.txt -FromSession $s3
# tas pats su $s -> pbs-inspect_2001.txt
```

## 9. Shooting Range 1.7.0-beta3: tracking profilių testas

**Tyrimo planas, protokolas, parametrų keitimas ir rezultatai: [`tyrimas-tracking-profiliai.md`](tyrimas-tracking-profiliai.md).** Čia tik VM komandos.

**Svarbu:** jų JSON yra jų laboratorijos tinklo nustatymai (`mode 1`, multicast `225.0.0.222`, dongle `192.168.1.199`), o dėtuvių sekikliai išjungti. Įkėlus tiesiai, **mūsų ginklas neprisijungs**. Todėl failas sujungiamas: mūsų `network`, MAC ir sekikliai, jų profiliai (`tools/qbt_config.py`).

Naujas build'as diegiamas **atskirame aplanke** `C:\experiences\QB_ShootingRange_1.7.0-beta3\`, dabartinis V4 nekeičiamas. Paleidžiamas per `Start-AsMaia` (stoties agentas jo nemato, `metadata.json` nereikia).

### 9.1 Paruošimas (vieną kartą)

0. **[GUI] Proxmox snapshot** maia-2001.

1. **[PC]** Dabartinio V4 konfigūracija ir vietos patikrinimas:
```powershell
Invoke-Command -Session $s { Get-PSDrive C | Select-Object Used, Free }      # reikia ~5 GB laisvos vietos
Copy-Item C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\QBTSavedData.json -Destination C:\Code\Tyrimai\ShootingRange\data\game\qbt_v4_stotis.json -FromSession $s
```

2. **[PC]** Sujungti konfigūraciją (patikrinti išvestį: network turi būti mūsų `239.0.0.222`, HK416 sekiklis su profiliu `HK416 Static`):
```powershell
cd C:\Code\Tyrimai
python tools\qbt_config.py diff ShootingRange\data\game\qbt_v4_stotis.json ShootingRange\data\game\QBTSavedData.json
python tools\qbt_config.py merge ShootingRange\data\game\qbt_v4_stotis.json ShootingRange\data\game\QBTSavedData.json ShootingRange\data\game\QBTSavedData_170b3_2001.json
```

3. **[PC]** Build'as į vieną ZIP, nukopijuoti ir patikrinti SHA256 (dideli failai per WinRM gali nusikopijuoti nepilnai):
```powershell
tar -a -cf C:\Temp\sr170b3.zip -C "C:\Code\Tyrimai\ShootingRange\data\game\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3" .
(Get-FileHash C:\Temp\sr170b3.zip).Hash
Copy-Item C:\Temp\sr170b3.zip -Destination C:\Temp\ -ToSession $s
Invoke-Command -Session $s { (Get-FileHash C:\Temp\sr170b3.zip).Hash }     # turi sutapti su viršutiniu
```

4. **[PC]** Išpakuoti VM'e ir įdėti sujungtą konfigūraciją:
```powershell
Invoke-Command -Session $s {
  $d = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3"
  New-Item -ItemType Directory -Force "$d\QBTechnologies" | Out-Null
  tar -xf C:\Temp\sr170b3.zip -C $d
  Get-ChildItem $d | Select-Object Name
}
Copy-Item C:\Code\Tyrimai\ShootingRange\data\game\QBTSavedData_170b3_2001.json -Destination C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json -ToSession $s
```

### 9.2 Paleidimas

5. **[PC]** PBS jau veikia ir akiniai prijungti (5 skyrius). Senas V4 **nepaleistas**. Paleisti naują:
```powershell
Invoke-Command -Session $s { Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force }   # jei veikia senas V4
Invoke-Command -Session $s { Start-AsMaia "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange.exe" "RunV4b3" }
Invoke-Command -Session $s { Get-Process "QBTechnologies-ShootingRange" | Select-Object Id, Path }
```

6. **[PC]** Patikrinti, kad žaidimas naudoja mūsų konfigūraciją (ne sukūrė naują kitur) ir ginklas prisijungė:
```powershell
Invoke-Command -Session $s { Get-Content C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json | Select-String "ipMulticastAddress|recordTracking" }
Invoke-Command -Session $s { Get-ChildItem C:\experiences\QB_ShootingRange_1.7.0-beta3, C:\Users\Maia\AppData\LocalLow -Recurse -Filter QBTSavedData.json -EA SilentlyContinue | Select-Object FullName, LastWriteTime }
```
Ginklas: akiniuose šautuvas turi judėti ir šaudyti. Jei ne, `pktmon` patikrinimas (6 skyrius) ir `network` laukai.

### 9.3 Testas ir parametrų keitimas

Protokolas (vienam profiliui ~1,5 min.) ir pojūčių lentelė: `tyrimas-tracking-profiliai.md` 5.2–5.3. Savų profilių pridėjimas (žaidimas sustabdytas, konfigūracija parsisiunčiama, `qbt_config.py add-profile`, įkeliama atgal):

```powershell
Invoke-Command -Session $s { Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force }
$cfg = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json"
Copy-Item $cfg -Destination C:\Code\Tyrimai\ShootingRange\data\game\qbt_170b3_vm.json -FromSession $s
python C:\Code\Tyrimai\tools\qbt_config.py add-profile C:\Code\Tyrimai\ShootingRange\data\game\qbt_170b3_vm.json --from "HK416 B4 DZ 2" --name "LT1 DZ1.0" --set "Steady Aim.deadZoneAngle=1.0"
Copy-Item C:\Code\Tyrimai\ShootingRange\data\game\qbt_170b3_vm.json -Destination $cfg -ToSession $s
Invoke-Command -Session $s { Start-AsMaia "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange.exe" "RunV4b3" }
```

### 9.3a Duomenų rinkimo sesija (visi profiliai iš eilės)

Skriptas `Admin/sr-session.ps1`: vienas `start` = vienas profilis = aplankas `C:\Temp\sr\<laikas>_<profilis>\` (tracking, Player.log, JSON, gun, info.json). Kitas `start` ankstesnę sesiją užbaigia ir išsaugoja pats. Parametrai ir naudingi `-Set` laukai: `tyrimas-tracking-profiliai.md` 5.1a.

```powershell
# [PC] vieną kartą (ir po kiekvieno skripto pakeitimo)
Copy-Item C:\Code\Tyrimai\Admin\sr-session.ps1, C:\Code\Tyrimai\Admin\gun-capture.ps1 -Destination C:\Temp\admin\ -ToSession $s

# [VM] Enter-PSSession $s; cd C:\Temp\admin
# [GUI] akiniuose pradėti įrašymą (ilgas paspaudimas ant kameros mygtuko); pbs-inspect.ps1 vieną kartą
.\sr-session.ps1                       # profilių sąrašas su numeriais
.\sr-session.ps1 start -P 1            # protokolas (5.2), pirmas pavienis šūvis po 5 s ramybės
.\sr-session.ps1 start -P 2            # ankstesnė išsaugoma; patikrinti: „Užsidarė švelniai“, tracking „su summary“
# ... kiti profiliai ...
.\sr-session.ps1 stop
# [GUI] akiniuose sustabdyti įrašymą; video per USB į data\video\akiniai
```

C etapas (bandymas 4, tvarka ir aklas bandymas: `tyrimas-tracking-profiliai.md` 5 skyrius). Po kiekvienos sesijos, prieš kitą `start`, įrašyti pojūčius:

```powershell
# [VM] (Enter-PSSession $s; cd C:\Temp\admin), ginklo baterija įkrauta, akinių įrašymas paleistas
.\sr-session.ps1 start -P 14                                       # C1 LT5
.\sr-session.ps1 mark -Note "C1 ramybe=_ velavimas=_ atatranka=_"
.\sr-session.ps1 start -P 11                                       # C2 LT2
# toliau tas pats: -P 11, 14, 14, 11 (C3..C6), po kiekvieno mark; jei lieka laiko -P 13 (LT4)
.\sr-session.ps1 stop
```

### 9.4 Parsisiuntimas ir analizė

```powershell
# [PC] sr-session aplankai -> data\sr_sessions\; TrackingRecordings iš naujo diegimo -> data\sr_tracking\v170b3\ (atsarginė kopija)
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -V4 "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3" -TrackingSub v170b3 -List
& C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -V4 "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3" -TrackingSub v170b3

# [PC] Profilių palyginimas
cd C:\Code\Tyrimai\computerVision
python profiles.py ..\ShootingRange\data\sr_tracking\v170b3 out\profiliai_170b3
```
Rezultatai: `out\profiliai_170b3\profiliai_suvestine.csv` (mediana per profilį) ir `profiliai_irasai.csv` (kiekvienas įrašas). Kiekvieno įrašo profilis nuskaitomas iš `_summary.txt`, todėl žymių nereikia.

### 9.5 Grąžinimas

```powershell
# [PC] Sustabdyti naują build'ą; senas V4 nepakeistas ir paleidžiamas kaip anksčiau (4 skyrius)
Invoke-Command -Session $s { Stop-ScheduledTask -TaskName "RunV4b3"; Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue | Stop-Process -Force; Unregister-ScheduledTask -TaskName "RunV4b3" -Confirm:$false }
```

### 9.6 Kasdienis paleidimas per .exe: Raw pagal nutylėjimą (2026-12-03 sprendimas)

Žaidimas paleidžiamas skaito `<ExeDir>\QBTechnologies\QBTSavedData.json`; kas ten įrašyta, tas ir naudojama (Settings → Save rašo į tą patį failą). Vykdyti, kai žaidimas **išjungtas**.

```powershell
# [VM] HK416 profilis = Raw, Record Tracking išjungtas; lieka tik Raw ir LT5 (atsarginė kopija .bak-<laikas>)
Invoke-Command -Session $s {
  $cfg = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json"
  if (Get-Process "QBTechnologies-ShootingRange" -EA SilentlyContinue) { throw "Pirma uždaryk žaidimą" }
  Copy-Item $cfg "$cfg.bak-$(Get-Date -f yyyyMMdd-HHmm)"
  $j = Get-Content $cfg -Raw -Encoding UTF8 | ConvertFrom-Json
  ($j.shared.pico.trackers | Where-Object name -eq "HK416").profile = "Raw"
  $j.shared.pico.recordTracking = $false
  $j.shared.pico.profiles = @($j.shared.pico.profiles | Where-Object { $_.name -in "Raw", "LT5 Drift 1.5" })
  [IO.File]::WriteAllText($cfg, ($j | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding $false))
  $p = (Get-Content $cfg -Raw -Encoding UTF8 | ConvertFrom-Json).shared.pico
  "HK416: $(($p.trackers | Where-Object name -eq 'HK416').profile); recordTracking: $($p.recordTracking); profiliai: $($p.profiles.name -join ' | ')"
}

# [VM] Grąžinti visus profilius (paskutinė atsarginė kopija)
Invoke-Command -Session $s {
  $cfg = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3\QBTechnologies\QBTSavedData.json"
  $bak = Get-ChildItem "$cfg.bak-*" | Sort-Object LastWriteTime | Select-Object -Last 1
  Copy-Item $bak.FullName $cfg -Force; "Grąžinta: $($bak.Name)"
}
```
```powershell
# [VM] Kokį profilį žaidimas iš tikrųjų įkėlė (Player.log "Loaded settings", rašoma ~3 s po paleidimo)
Invoke-Command -Session $s {
  $log = Get-ChildItem C:\Users\Maia\AppData\LocalLow -Recurse -Filter Player.log -EA SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
  $t = Get-Content $log.FullName
  $i = ($t | Select-String 'Loaded settings' | Select-Object -Last 1).LineNumber
  "Player.log: $($log.LastWriteTime)"
  if ($i) { $t[$i..($t.Count - 1)] | Select-String '"recordTracking"|"profile"' | Select-Object -First 2 | ForEach-Object { $_.Line.Trim() } }
  else { "Dar neįkelta (žaidimas ką tik paleistas?)" }
}
```
[GUI] Arba žaidime: Settings → **Pico** (HK416 sekiklio profilis).

Po sutrumpinimo `sr-session.ps1` numeriai keičiasi: `-P 1` = Raw, `-P 2` = LT5 (arba rašyti vardą: `-P Raw`). `sr-session.ps1 start` vėl įjungia Record Tracking tai sesijai; po jos paleidus per .exe įrašymas liks įjungtas, kol nepaleisi šio bloko vėl (arba `-NoRecord`).
