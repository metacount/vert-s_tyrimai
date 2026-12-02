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

Abiem atvejais akinių įrašymas šiek tiek apkrauna akinius (įvertinsime lyginant su įrašu be jo).

Akinių įrašo perkėlimas į kompiuterį:

| Būdas | Kaip | Pastabos |
|---|---|---|
| **USB laidas** (pradžiai) | Akiniai prie kompiuterio → Explorer (MTP) → aplankas su ekrano įrašais | Patikima, nieko diegti nereikia |
| Belaidis FTP | Vieną kartą per USB įdiegti failų tvarkyklę su FTP serveriu (pvz., CX File Explorer) → pasiimti failus per Wi-Fi | Tik **po sesijos** (nekonkuruoti su PBS) |
| PICO telefono programa | Medijos sinchronizavimas į telefoną | Lėta, sunku automatizuoti |

Belaidžio adb vartotojiškuose PICO nėra (žr. `cloud-atlas/vr-metrics-exporter/context.md`), todėl `scrcpy` ir adb reikia laido.

### Bandymo tvarka su vaizdu

1. PBS paleistas, akiniai prijungti, ginklas **įjungtas ir prisijungęs**.
2. Akiniuose pradėti ekrano įrašymą.
3. `gun-capture.ps1 -Action start` → `video-capture.ps1 -Action start`.
4. V4 paleistas → žymės ir veiksmai: `ramybe` (20 s), `pavienis` (3 šūviai), `detuve`, `serija` (2 paspaudimai).
5. `video-capture.ps1 -Action stop` → `gun-capture.ps1 -Action stop`. Akiniuose sustabdyti įrašymą.
6. Parsisiųsti aplanką ir įdėti akinių įrašą į jį (`video_hmd.mp4`).

## 8. Žinomi spąstai

- **Session 0:** GUI ir VR programos per nuotolinę sesiją paleidžiamos tik per `Start-AsMaia` arba agentą.
- **Notepad skriptuose:** nuotolinėje sesijoje skriptas pakibtų ant nematomo lango, todėl skriptai tikrina `$PSSenderInfo`.
- **HKCU nuotoliniu būdu** yra prisijungusio naudotojo registras, ne Maia (nebent jungiatės kaip Maia).
- **Lietuviškos raidės `.ps1` failuose:** saugoti UTF-8 su BOM, nes Windows PowerShell 5.1 kitaip skaito ANSI.
- **Pakeitimai VM'e:** prieš kiekvieną diegimą Proxmox snapshot.
