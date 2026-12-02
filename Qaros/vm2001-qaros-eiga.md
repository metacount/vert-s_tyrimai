# QAROS Hub + Blender demo ant maia-2001: planas ir eiga

Šaltinis: Lukas Jelinek (Quaternar) laiškai, 2026-11-17 – 2026-12-01. Tikslas: paleisti jų Blender demo (kraštovaizdis + potvynio simuliacija) per QAROS Hub ir pamatyti jį VR akiniuose.

Bendros komandos (sesija `$s`, `Start-AsMaia`, failų kopijavimas) aprašytos [../ShootingRange/docs/vm2001-darbo-eiga.md](../ShootingRange/docs/vm2001-darbo-eiga.md), 2–4 skyriai. Čia tik tai, kas skirta QAROS.

## Būsena

| Data | Kas padaryta |
|---|---|
| 2026-12-02 | Sukurtas planas pagal laiškus. Dar nieko neįdiegta |
| 2026-12-02 | Diegiama: „QAROS Demo Setup“ **0.10.0-rc.5.16+0e4c30e3** (NSIS). Komponentai: QAROS + ANARI device (numatytieji); OSPRay ir NVIDIA VisRTX nepažymėti |
| 2026-12-02 | `dist\`: `QAROS-Demo-Setup-0.10.0-rc.5.16+0e4c30e3.exe` (251 MB), `ahr-valley-flood.blend` (9,3 MB). Blender: `C:\Tools\blender-5.3.0-windows-x64\blender.exe`. QAROS Hub įdiegtas ir paleistas |
| 2026-12-02 | Hub'e atsiųsti platform tools (adb rastas). Quest dar neporuotas: neaišku, ar Player yra akiniuose; Hub rodo „No package found“. Pirmas bandymas: Blender per QAROS į **Display Receiver** VM'e, be akinių |
| 2026-12-02 | Blender 5.3 su `ahr-valley-flood.blend` atsidarė (reljefas, pastatai, vandens telkiniai matomi). Hub: `maia-2001 · 0 apps · 0 devices`, Stream Graph „No target app is receiving a stream yet“. Transliacija dar neprasidėjo. Hub GUI FPS krito iki ~6,6, kai veikė Blender |
| 2026-12-02 | **Quest 3 suporuotas** su Hub (Android headsets: „Quest 3 · Meta Quest 3 · Streaming“, `1 device · 1 streaming`). Player akiniuose jau buvo, USB nereikėjo. Stream Graph vis dar be programos: Blender dar netransliuoja |
| 2026-12-02 | Blender paleistas per QAROS: Running → „Blender 5.3 · QAROS API app · **Not joined**“ (00:05:39), Streams to „Chosen by the app“, Approved apps 1. Add-on neprisijungia prie sesijos. Tikrinama: QAROS skirtukas Blender'yje, System Console, Hub Logs; atsarginis variantas: Blender 5.2 |
| 2026-12-02 | QAROS add-on **su Blender 5.3 įsijungia** (QAROS skirtukas yra, Active Object „Terrain“, medžiaga „aerial“). Klaida: **„Not streaming: C…stream.cpp:1424“** (tekstas nukirptas). Renderer Automatic → VisGL. Reikia pilno klaidos teksto (System Console / Hub Logs) |
| 2026-12-02 | **Priežastis rasta** (`%TEMP%\quaternar\logs\qar-launcher-default\<session>\api_app_*_stdout.log`): `1808 OnboardingAppIdentityMismatch`: Hub atmeta Blender, nes `C:\Tools\...` gali rašyti ne administratorius (apsauga nuo DLL įterpimo). Sprendimas: Blender perkelti į `C:\Program Files\Blender Foundation\Blender 5.3\` |
| 2026-12-02 | Perkelta su `Move-Item`, bet ta pati klaida 1808: perkėlimas tame pačiame diske išlaiko senas teises (`Authenticated Users: Modify`). Sprendimas: `icacls ... /reset /T` |
| 2026-12-02 | Po `icacls /reset`, senojo patvirtinimo (`C:\Tools`) **Revoke** ir naujo patvirtinimo **Blender transliuoja** |
| 2026-12-02 | Hub: `1 app · 1 device`, APPS: Blender (žalias), DEVICES: Quest 3 (žalias). Stream Graph vis dar „No target app is receiving a stream yet“: akiniai srauto negauna. Tikrinama Streams To ir QAROS Player akiniuose |
| 2026-12-02 | Po anchoring QR **Blender scena matoma Quest 3 akiniuose** (toli, valdymas dar neišbandytas). Toliau: 5b testo planas |

## Ko reikia (iš laiškų)

| # | Kas | Iš kur | Pastaba |
|---|---|---|---|
| 1 | Blender demo failas (kraštovaizdis + potvynis) | [Google Drive](https://drive.google.com/file/d/1UCQk2QjmTY8o1bmustjJRu7-0JF9nNb8/view?usp=sharing) | Pirmas atidarymas ilgas. Tekstūros matomos tik **Rendered** režimu |
| 2 | Naujausias QAROS Hub **diegimo failas** | [Google Drive](https://drive.google.com/file/d/1iIEKCPjKKCtlDBXAef3wipc9OZ0bMaWZ/view?usp=sharing) | Portable versija neveikia, naudoti installer. Senesnis (11-17) link'as nebeaktualus |
| 3 | Blender **5.3** | blender.org | Dabar palaikomas; QAROS Hub'e galima nurodyti kelią diske |
| 4 | QAROS Blender plugin **0.8** | Diegiamas QAROS Hub'e („visualizer“ dalyje) | Turi būti naujausias |
| 5 | QAROS programa akiniuose (APK) | Iš Quaternar | Anksčiau: Hub 0.10.0, APK 0.10.1. Lukas: skirtingi versijų numeriai yra normalu |

Dokumentacija: [Blender | QAROS Docs](https://docs.quaternar.com/docs/dev/user-guide/supported-apps/blender/), [Rerun | QAROS Docs](https://docs.quaternar.com/docs/dev/user-guide/supported-apps/rerun/).

Google Drive failai pasiekiami tik su el. paštais, kuriems Quaternar suteikė prieigą. Jei reikia kito pašto, prašyti Luko.

## Žingsniai

Visos komandos leidžiamos per **PowerShell remoting**. Kiekvienas blokas pažymėtas, kur jį leisti:

| Žymė | Kur | Kaip atpažinti |
|---|---|---|
| **[VM]** | VM viduje: `Enter-PSSession $s` | eilutės pradžia `[172.16.43.175]: PS` |
| **[PC]** | savo kompiuteryje, kur yra `$s` (failų kopijavimas `-ToSession` / `-FromSession`) | paprastas `PS C:\...>`. Jei esate VM'e: `exit` |
| **[GUI]** | Maia darbalaukis per RDP / Apollo | PS remote čia nepadeda |

Programos su langais per remote paleidžiamos tik per `Start-AsMaia` (kitaip jos atsidaro nematomoje session 0). Maia turi būti prisijungusi: `query user`.

### 0. Prieš pradedant

**[PC]** Sesija. Vienkartinis paruošimas (`TrustedHosts`) jau atliktas, žr. SR eigos 1 skyrių.

```powershell
$s = New-PSSession -ComputerName 172.16.43.175 -Credential (Get-Credential)
$s                       # State turi būti Opened; jei Broken/Closed, sukurti iš naujo
Enter-PSSession $s       # į VM; atgal į PC: exit (sesija $s lieka)
```

**[VM]** Funkcija `Start-AsMaia` (su argumentais). Įklijuoti kiekvienoje naujoje sesijoje:

```powershell
function Start-AsMaia([string]$Exe, [string]$Name = "RunAsMaia", [string]$Arg = "") {
  if ($Arg) { $a = New-ScheduledTaskAction -Execute $Exe -Argument $Arg -WorkingDirectory (Split-Path $Exe) }
  else      { $a = New-ScheduledTaskAction -Execute $Exe -WorkingDirectory (Split-Path $Exe) }
  $p = New-ScheduledTaskPrincipal -UserId "Maia" -LogonType Interactive
  Register-ScheduledTask -TaskName $Name -Action $a -Principal $p -Force | Out-Null
  Start-ScheduledTask -TaskName $Name
}
```

**[VM]** Dabartinė būsena ir PBS / V4 išjungimas:

```powershell
query user                                                     # Maia turi būti Active
(Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1).ActiveRuntime # užsirašyti į Būsenos lentelę
Get-Process | Where-Object { $_.Name -match "ShootingRange|Business Streaming|Streaming" } | Select Name, Id
Get-Process "QBTechnologies-ShootingRange", "Business Streaming" -EA SilentlyContinue | Stop-Process -Force
New-Item -ItemType Directory -Force C:\Temp\qaros | Out-Null
```

### 1. Failų perkėlimas į VM

Google Drive reikalauja prisijungimo, todėl VM'e per PowerShell jų parsisiųsti nepavyks.

1. **[PC]** Naršyklėje parsisiųsti į `C:\Code\Tyrimai\Qaros\dist\` (aplankas įtrauktas į `.gitignore`).

   `dist\` turi būti **tik šie 2 failai** (tikslūs pavadinimai paaiškės parsisiuntus, užrašyti į Būsenos lentelę):

   | Failas | Link'as | Tikėtinas tipas |
   |---|---|---|
   | QAROS Hub diegimo failas, naujausias (12-01 laiškas) | [Drive …1iIEKCPj…](https://drive.google.com/file/d/1iIEKCPjKKCtlDBXAef3wipc9OZ0bMaWZ/view?usp=sharing) | `.exe` arba `.msi` |
   | Blender demo (kraštovaizdis + potvynis) | [Drive …1UCQk2Qj…](https://drive.google.com/file/d/1UCQk2QjmTY8o1bmustjJRu7-0JF9nNb8/view?usp=sharing) | `.blend` arba `.zip` (jei su tekstūromis) |

   Ko **nedėti** į `dist\`:
   - senojo QAROS diegimo failo iš 11-17 laiško, nes 3 žingsnis paima pirmą rastą `qaros` `.exe`;
   - Blender 5.3, nes jis parsisiunčiamas tiesiai VM'e (2 žingsnis);
   - Blender plugin 0.8, nes jis diegiamas pačiame QAROS Hub'e (4 žingsnis);
   - akinių APK, nes jis diegiamas į akinius, ne į VM.

   Didelius failus Drive gali atiduoti su perspėjimu „can't scan for viruses“: spausti „Download anyway“.

2. **[PC]** Nukopijuoti į VM:

```powershell
Copy-Item C:\Code\Tyrimai\Qaros\dist\* -Destination C:\Temp\qaros\ -ToSession $s
Invoke-Command -Session $s { Get-ChildItem C:\Temp\qaros | Select Name, Length }
```

Jei demo atsisiuntė kaip `.zip`, **[VM]**:

```powershell
Get-ChildItem C:\Temp\qaros\*.zip | ForEach-Object { Expand-Archive $_ -DestinationPath C:\Temp\qaros\demo -Force }
Get-ChildItem C:\Temp\qaros -Recurse -Filter *.blend | Select FullName, Length
```

### 2. Blender 5.3

**[VM]** Ar jau yra:

```powershell
Get-ChildItem "C:\Program Files\Blender Foundation", C:\Tools -Recurse -Filter blender.exe -Depth 3 -EA SilentlyContinue |
  Select FullName, @{n="Version";e={$_.VersionInfo.ProductVersion}}
```

**[VM]** Jei nėra: parsisiųsti portable zip tiesiai iš blender.org (vieša, prisijungti nereikia):

```powershell
$ProgressPreference = "SilentlyContinue"     # be jo Invoke-WebRequest labai lėtas
$base = "https://download.blender.org/release/Blender5.3/"
$zip  = (Invoke-WebRequest $base -UseBasicParsing).Links.href | Where-Object { $_ -match "windows-x64\.zip$" } | Sort-Object | Select-Object -Last 1
$zip                                          # patikrinti pavadinimą
Invoke-WebRequest ($base + $zip) -OutFile "C:\Temp\qaros\$zip" -UseBasicParsing
New-Item -ItemType Directory -Force "C:\Program Files\Blender Foundation" | Out-Null
Expand-Archive "C:\Temp\qaros\$zip" -DestinationPath "C:\Program Files\Blender Foundation" -Force   # NE C:\Tools (žr. žemiau)
Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter blender.exe -Depth 2 | Select FullName
```

2026-12-02 iš pradžių išskleista į `C:\Tools\blender-5.3.0-windows-x64\`. **Ten netinka:** Hub atmeta Blender (`1808 OnboardingAppIdentityMismatch`), nes aplanką gali rašyti ne administratorius. Blender turi būti `C:\Program Files\...` (rašyti gali tik administratoriai).

**[VM]** Perkelti į Program Files (Blender ir QAROS paleistą Blender pirma sustabdyti):

```powershell
Get-Process blender -EA SilentlyContinue | Stop-Process -Force
New-Item -ItemType Directory -Force "C:\Program Files\Blender Foundation" | Out-Null
Move-Item C:\Tools\blender-5.3.0-windows-x64 "C:\Program Files\Blender Foundation\Blender 5.3"
icacls "C:\Program Files\Blender Foundation\Blender 5.3" /reset /T /C /Q   # Move-Item palieka senas C:\Tools teises; /reset paveldi Program Files teises
Get-Item "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" | Select FullName, @{n="Version";e={$_.VersionInfo.ProductVersion}}
(Get-Acl "C:\Program Files\Blender Foundation\Blender 5.3").Access | Where-Object { $_.FileSystemRights -match "Write|Modify|FullControl" } | Select IdentityReference, FileSystemRights
```

Paskutinė eilutė turi rodyti rašymo teises tik `SYSTEM`, `Administrators` ir `TrustedInstaller` (ne `Users` / `Authenticated Users`).

**[GUI]** Hub'e: Sources → **+** → *Open QAROS supported app* → `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` → *Add app* → **Install QAROS add-on** → **Launch**. Seną `C:\Tools` Blender įrašą (jei liko Sources / Approved apps) pašalinti. Pirmą kartą per 120 s patvirtinti.

**[VM]** Atsarginis variantas, jei QAROS add-on su 5.3 neprisijungia (docs palaiko 4.5 LTS–5.2). Tos pačios komandos, tik kitas aplankas:

```powershell
$ProgressPreference = "SilentlyContinue"
$base = "https://download.blender.org/release/Blender5.2/"
$zip  = (Invoke-WebRequest $base -UseBasicParsing).Links.href | Where-Object { $_ -match "windows-x64\.zip$" } | Sort-Object | Select-Object -Last 1
$zip
Invoke-WebRequest ($base + $zip) -OutFile "C:\Temp\qaros\$zip" -UseBasicParsing
Expand-Archive "C:\Temp\qaros\$zip" -DestinationPath "C:\Program Files\Blender Foundation" -Force
Get-ChildItem "C:\Program Files\Blender Foundation" -Recurse -Filter blender.exe -Depth 2 | Select FullName
```

Tada Hub'e Sources → **+** → *Open QAROS supported app* → 5.2 `blender.exe` → *Add app* → Install QAROS add-on → Launch.

### 3. QAROS Hub diegimas

**[VM]** Paleisti diegimo failą Maia darbalaukyje:

```powershell
$inst = (Get-ChildItem C:\Temp\qaros\*.exe, C:\Temp\qaros\*.msi -EA SilentlyContinue | Where-Object Name -match "qaros" | Select -First 1).FullName
$inst; (Get-Item $inst).VersionInfo | Select ProductName, ProductVersion, CompanyName
Start-AsMaia $inst "InstallQaros"
```

**[GUI]** Užbaigti wizard'ą. Komponentų lange palikti numatytuosius: **QAROS** (privalomas) + **ANARI device**. OSPRay backend ir NVIDIA VisRTX skirti ANARI programoms, o ne Blender demo, todėl jų nežymėti. Jei vėliau prireiktų, tinka VisRTX (VM turi NVIDIA RTX); OSPRay skaičiuoja procesoriumi.

**[VM]** Kur įsidiegė ir ar pasikeitė OpenXR runtime:

```powershell
Get-ChildItem "C:\Program Files", "C:\Program Files (x86)", "C:\Users\Maia\AppData\Local", "C:\Users\Maia\AppData\Roaming" -Directory -EA SilentlyContinue |
  Where-Object Name -match "qaros|quaternar" | Select FullName
(Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1).ActiveRuntime
Get-ChildItem "C:\Users\Maia\Desktop", "C:\Users\Public\Desktop" -Filter *.lnk | Where-Object Name -match "qaros" | Select FullName
Unregister-ScheduledTask -TaskName "InstallQaros" -Confirm:$false
```

(`$env:LOCALAPPDATA` per remote rodytų jūsų admin vartotojo aplanką, ne Maia, todėl keliai nurodyti tiesiogiai.)

### 4. QAROS Hub, akiniai ir Blender add-on

Pagal [QAROS Blender docs](https://docs.quaternar.com/docs/dev/user-guide/supported-apps/blender/): **Blender paleidžia pats QAROS** (Visualizer → Sources). Rankinis paleidimas skirtas tik problemoms ieškoti.

Tvarka pagal docs: **QAROS → akiniai → Blender.** Jei nėra nė vieno imtuvo, Blender transliuoja niekam ir nieko nesimato.

**[VM]** Ar Hub veikia (jis paleidžiamas ir pats, kai Maia prisijungia prie Windows):

```powershell
Get-Process | Where-Object { $_.Path -match "qaros|quaternar" } | Select Name, Id, Path
```

**[GUI]** QAROS Visualizer lange:

1. **Akiniai (Meta Quest 3)**: žr. žemiau „Quest prijungimas“. Bandymui be akinių galima Stream Graph → **+ Add receiver** (Display Receiver kompiuteryje).
2. **Blender:** Sources → ieškoti „Blender“ → Blender eilutė.
   - Jei eilutė pilka su **Locate...**: nurodyti aplanką `C:\Program Files\Blender Foundation\Blender 5.3\`.
   - Jei eilutės nėra: Sources **+** → *Open QAROS supported app* → Browse į `blender.exe` → *Add app*.
3. **Install QAROS add-on** (arba *Update*). Turi būti **0.8**.

#### Quest prijungimas

Šaltinis: docs [Pair a headset](https://docs.quaternar.com/docs/dev/operator-guide/visualizer-tutorials/pair-a-headset/), [Meta Quest](https://docs.quaternar.com/docs/dev/operator-guide/player-installation-to-device/meta-quest/), [Networking](https://docs.quaternar.com/docs/dev/operator-guide/networking-and-federation/).

Hub'o lange „Set up or update a device“ (Meta Quest · USB, adb) skirtas **QAROS Player** įdiegimui per USB kabelį. VM yra nutolęs, todėl Quest į jį USB nejungiamas. **Poravimui USB nereikia.**

**A. QAROS Player akiniuose jau yra** (lapkritį buvo įdiegtas APK 0.10.1):

1. Quest prijungti prie **5 GHz** Wi-Fi, iš kurio pasiekiamas `172.16.43.175` (docs: 2,4 GHz netinka).
2. Akiniuose paleisti **QAROS Player** (Library → Unknown sources). Jis rodo adresą, 6 skaitmenų kodą ir laikmatį.
3. **[GUI]** Hub: Session → Devices → **Pair headset**. Arba:
   - akiniais nuskenuoti Hub'o rodomą QR kodą (galioja 60 s), arba
   - sąraše spausti akinius (arba įvesti jų adresą) ir įvesti akiniuose rodomą kodą (keičiasi kas 30 s) → **Pair**.
4. Akiniai atsiranda „Android headsets“ sąraše. Toliau jie prisijungia patys, net po perkrovimo.

**B. Player nėra arba reikia atnaujinti:** įdiegti APK **savo kompiuteryje** per USB (Quest Developer Mode turi būti įjungtas):

```powershell
# [PC] APK paimti iš VM (kelią rasti komanda žemiau), adb: Android platform-tools
Copy-Item "<kelias VM'e>\QAROS Player Quest <versija>.apk" -Destination C:\Code\Tyrimai\Qaros\dist\ -FromSession $s
adb devices                                     # "unauthorized" → akiniuose leisti USB debugging
adb install -r "C:\Code\Tyrimai\Qaros\dist\QAROS Player Quest <versija>.apk"
```

Tada tęsti A būdu.

**[VM]** Ar QAROS diegime yra Quest APK (Hub rodo „No package found“, todėl gali ir nebūti; tada prašyti Luko):

```powershell
Get-ChildItem "C:\Program Files", "C:\Users\Maia\AppData\Local" -Recurse -Filter "*.apk" -Depth 5 -EA SilentlyContinue | Select FullName, Length
```

**[VM]** Tinklas: ar Hub klauso (docs: TCP/UDP 19120–19200, discovery multicast `239.77.77.77:7445`):

```powershell
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -ge 19120 -and $_.LocalPort -le 19200 } |
  Select LocalAddress, LocalPort, @{n="Proc";e={(Get-Process -Id $_.OwningProcess).Name}}
Get-NetFirewallProfile | Select Name, Enabled
```

Jei akiniai Hub'o nemato, priežastis greičiausiai tinkle: Wi-Fi kitame potinklyje, client isolation arba blokuojamas multicast. Tada poruoti įvedant adresą ranka.

**[VM]** Patikrinti, ar add-on įsidiegė:

```powershell
Get-ChildItem "C:\Program Files\Blender Foundation\Blender 5.3", "C:\Users\Maia\AppData\Roaming\Blender Foundation\Blender\5.3" -Recurse -Depth 5 -EA SilentlyContinue |
  Where-Object Name -match "qaros" | Select FullName
```

> **Docs ir Luko laiškas nesutampa.** Docs (dev versija): add-on 0.6.4, Blender 4.5 LTS–5.2, **5.3 nepalaikoma** (add-on 5.3 neįsijungia); per stream eina tik pastovios Principled BSDF spalvos, **be tekstūrų**. Lukas (12-01): 5.3 palaikoma, add-on 0.8, „nice textures“ Rendered režimu. Tikėtina, kad docs atsilieka. Jei add-on 5.3 neįsijungia, išbandyti Blender 5.2 (2 žingsnio komandos su `Blender5.2`) ir parašyti Lukui.

### 5. Demo paleidimas

**[VM]** Ar demo failas VM'e:

```powershell
Test-Path C:\Temp\qaros\ahr-valley-flood.blend      # True; jei False, nukopijuoti (1 žingsnis)
```

**[GUI]**

1. Visualizer'yje Blender eilutėje spausti **Launch**. Blender atsidaro ir pradeda transliuoti pats.
2. Pirmą kartą per **120 s** patvirtinti užklausą skiltyje *Waiting for approval*.
3. Blender'yje: File → Open → `C:\Temp\qaros\ahr-valley-flood.blend`. Pirmas atidarymas ilgas.
4. Paspausti **N** (sidebar) → **QAROS** skirtukas. Patikrinti būseną; jei transliacija nevyksta, spausti *Start Streaming*.
5. Perjungti 3D vaizdą į **Rendered** (stream seka viewport shading).
6. *View* skiltyje **Fit Scene to Volume**, jei scena akiniuose per didelė ar maža (docs: Blender vienetų mastelis ignoruojamas, 1 vnt = 0,25 m).
7. *Renderer*: akiniams docs rekomenduoja **VisGL**; VisRTX irgi galima (RTX), bet pirmas paleidimas trunka kelias minutes.
8. *Streams To*: pažymėti akinius arba *All devices*. Patikrinti, ar vaizdas ateina.

Stabdymas: QAROS skirtuke **Stop** (Blender lieka atidarytas) arba Visualizer'yje Running kortelėje **Stop** (uždaro Blender).

**[VM]** Jei Launch neveikia, rankinis paleidimas (docs „By hand“, problemoms ieškoti):

```powershell
Start-AsMaia "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" "RunBlender" "`"C:\Temp\qaros\ahr-valley-flood.blend`""
Get-Process blender -EA SilentlyContinue | Select Id, StartTime
```

Tada Blender'yje QAROS skirtuke spausti **Start Streaming**.

### 5b. Testo planas akiniuose

Pagal docs (Blender puslapis, Step 8; [The shared space](https://docs.quaternar.com/docs/dev/user-guide/the-shared-space/)). Valdoma **rankomis** (hand tracking), docs valdiklių mygtukų nenurodo: valdiklius padėti, Meta panelę uždaryti (Meta mygtukas arba rankos gestas).

| # | Ką daryti | Kur | Ką žiūrėti |
|---|---|---|---|
| 1 | **Fit Scene to Volume** (QAROS → View) | Blender | Reljefas telpa į tūrį |
| 2 | Pagriebti tūrį ranka ir atitraukti arčiau; dviem rankom suspausti/išskėsti = mastelis | akiniai | Ar tūris juda, ar sukasi |
| 3 | *Headset* = **Navigation**: viena ranka tempti (judina vaizdą), dvi rankos (zoom) | Blender → akiniai | Sklandumas, vėlinimas |
| 4 | Vaizdas **Solid → Material Preview → Rendered** | Blender | Ar akiniuose atsiranda tekstūros (docs: ne; Lukas: taip) |
| 5 | *Headset* = **Object selection**: rankos spinduliu spausti objektą, tempti | akiniai | Ar objektas juda ir Blender'yje |
| 6 | Šalia tūrio skydelis → **Frame** → paleisti animaciją | akiniai | Ar rodomas potvynis (docs nesako, ar simuliacija transliuojama) |
| 7 | Tas pats per Blender laiko juostą (**Space**) | Blender | Kadrų dažnis akiniuose; Hub GUI FPS |
| 8 | Įrašyti video (5a) per 2–7 žingsnius | akiniai | Medžiaga Arturui / palyginimui |

Scena pastatoma ten, kur buvo anchoring QR kodas. Jei per toli: perskenuoti kodą arčiau (Devices → Quest 3 → Show anchoring QR code). Blender 1 vienetas = 0,25 m.

### 5a. Quest 3 ekrano įrašymas

- **Nuotrauka:** palaikyti **Meta** mygtuką (dešinysis valdiklis) ir paspausti bet kurį gaiduką.
- **Video:** Meta mygtukas → universalus meniu → **Camera** → **Record video**. Stabdyti per tą patį meniu (arba raudoną tašką viršuje).
- **Tiesiogiai į kompiuterį (casting):** Camera → **Cast** → *Computer* → naršyklėje atidaryti `oculus.com/casting` (tas pats Meta paskyra / tinklas).
- Failai akiniuose: `Oculus\VideoShots\` ir `Oculus\Screenshots\`. **[PC]** per USB (MTP, „Quest 3“ Explorer'yje) arba:

```powershell
adb pull /sdcard/Oculus/VideoShots C:\Code\Tyrimai\Qaros\data\quest-video\
```

### 6. Jei kažkas nepavyksta

**[GUI]** QAROS Hub'e paspausti **„Create a crash report“**. Zip atsiranda Maia `Downloads` aplanke.

**[VM]** Rasti failą:

```powershell
Get-ChildItem C:\Users\Maia\Downloads -Filter *.zip | Sort LastWriteTime | Select -Last 3 FullName, LastWriteTime
```

**[PC]** Parsisiųsti ir siųsti Lukui (Lukas siūlo ir skambutį):

```powershell
New-Item -ItemType Directory -Force C:\Code\Tyrimai\Qaros\data | Out-Null
Copy-Item "C:\Users\Maia\Downloads\<crash>.zip" -Destination C:\Code\Tyrimai\Qaros\data\ -FromSession $s
```

### 7. Po testo

**[VM]**

```powershell
Get-Process | Where-Object { $_.Path -match "qaros|quaternar|blender" } | Stop-Process -Force
"RunQaros", "RunBlender" | ForEach-Object { Unregister-ScheduledTask -TaskName $_ -Confirm:$false -EA SilentlyContinue }
(Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1).ActiveRuntime   # palyginti su 0 žingsniu
```

Jei OpenXR runtime pasikeitė, prieš Shooting Range bandymus grąžinti ankstesnį.

**[PC]** Baigus darbą uždaryti sesiją: `Remove-PSSession $s`.

## Žinoma iš anksčiau (2026-11-25, Rerun, ne VM)

- Quest 3 susiporavo, Hub'e rodomas kaip „connected“, bet akiniuose liko **„Waiting for stream“**.
- Rerun kompiuteryje veikė, vietinis Display Receiver srautą gavo. Vadinasi, strigo perdavimas į akinius.
- Klaidų ekrano nuotraukos: `C:\Code\Qaros\errors\`, `C:\Code\Qaros\qaros_errors.zip`.
- Lukas prašė crash report zip; ar jis buvo išsiųstas, iš laiškų neaišku.

## Atviri klausimai

- **Kurie akiniai?** Ankstesnis bandymas buvo su Quest 3. Ar QAROS turi PICO APK? Jei ne, maia-2001 testui reikės Quest 3.
- **Ar QAROS veikia virtualioje mašinoje?** VM turi RTX 4070 Ti SUPER, bet jei QAROS naudoja savo OpenXR runtime ar specifinį GPU kodavimą, gali būti apribojimų. Tai ir yra pagrindinis šio testo klausimas.
- **Tinklas:** akiniai ir VM turi matyti vienas kitą (ugniasienė VM'e išjungta, bet ar tas pats tinklo segmentas / ar neblokuoja multicast discovery).
- **„Wow“ demo:** Arturas 12-01 prašė didesnio, įspūdingesnio simuliatoriaus su reljefu. Šis Blender demo yra Luko atsakymas; ar jo pakanka, nuspręsti po testo.
