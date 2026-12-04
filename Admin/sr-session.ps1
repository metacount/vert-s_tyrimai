# sr-session.ps1
# Shooting Range (1.7.0-beta3) bandymo sesija: vienas paleidimas = vienas profilis = vienas aplankas su visais duomenimis.
# Paleisti VM'e kaip administratorius (Enter-PSSession $s arba Invoke-Command -Session $s -FilePath ...).
#
#   .\sr-session.ps1                                     # būsena: aktyvi sesija, profilių sąrašas su numeriais
#   .\sr-session.ps1 start -P "HK416 Static"             # (jei vyksta sesija - ją užbaigia ir išsaugo) ir pradeda naują
#   .\sr-session.ps1 start -P 4                          # profilis pagal numerį iš sąrašo#   .\sr-session.ps1 start -P 4 -Note "25 m, stovint"    # pastaba į info.json
#   .\sr-session.ps1 start -P 4 -Set "shared.hk416.sightingDevice=1","shared.logLevel=1"   # bet kuris JSON laukas
#   .\sr-session.ps1 start -P 4 -NoRecord -NoGun         # be V4 Record Tracking, be ginklo paketų įrašo
#   .\sr-session.ps1 mark -Note "serija"                 # žymė (UTC) į sesijos markers.csv ir ginklo įrašą; tik vykstant sesijai
#   .\sr-session.ps1 stop                                # užbaigti paskutinę sesiją
#
# start:
#   1. jei vyksta sesija - stop (žr. žemiau); jei žaidimas veikia be sesijos - uždaro
#   2. JSON: HK416 sekiklio profilis, shared.pico.recordTracking, -Set laukai (išlieka ir kitoms sesijoms!)
#   3. gun-capture.ps1 start (ginklo paketai, GPU, tinklas) ir žymė "profilis <vardas>"
#   4. paleidžia žaidimą Maia sesijoje
# stop:
#   1. uždaro žaidimą švelniai (taskkill be /F Maia sesijoje), kad tracking įrašas užsibaigtų; priverstinai po 20 s
#   2. į sesijos aplanką: tracking\ (nauji TrackingRecordings), Player.log, QBTSavedData.json, gun\ (gun-capture stop)
#   3. info.json: profilis, nustatymai, pradžios/pabaigos UTC, ar užsidarė švelniai, tracking failai
#
# Rezultatai: C:\Temp\sr\<data-laikas>_<profilis>\   (parsisiųsti: Admin\fetch-data.ps1 -> data\sr_sessions\)

param(
  [Parameter(Position = 0)] [ValidateSet("status", "start", "stop", "mark")] [string]$Action = "status",
  [Alias("P")] [string]$TrackingProfile = "",
  [switch]$NoRecord,
  [switch]$NoGun,
  [string[]]$Set = @(),
  [string]$Note = "",
  [string]$ExeDir = "C:\experiences\QB_ShootingRange_1.7.0-beta3\QBTechnologies-ShootingRange_1.7.0-beta3",
  [string]$Root = "C:\Temp\sr",
  [string]$GunScript = "C:\Temp\admin\gun-capture.ps1",
  # Iš čia kiekvieną start nukopijuojami shared.network ir ginklo MAC (V4 su ginklu veikia). "" = nekopijuoti
  [string]$NetFrom = "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange\QBTechnologies\QBTSavedData.json"
)

$ErrorActionPreference = "Stop"
$cfg = Join-Path $ExeDir "QBTechnologies\QBTSavedData.json"
$trkDir = Join-Path $ExeDir "QBTechnologies\TrackingRecordings"
$exe = Join-Path $ExeDir "QBTechnologies-ShootingRange.exe"
$proc = "QBTechnologies-ShootingRange"
$currentFile = Join-Path $Root "current.txt"
$gunCurrent = "C:\Temp\gun\current.txt"

function Get-Utc { [DateTime]::UtcNow.ToString("o") }
function Get-Cfg { Get-Content $cfg -Raw -Encoding UTF8 | ConvertFrom-Json }
function Save-Cfg($j) { [IO.File]::WriteAllText($cfg, ($j | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding $false)) }
function Test-Game { [bool](Get-Process $proc -EA SilentlyContinue) }

function Start-AsMaiaTask([string]$Name, [string]$Exe, [string]$Arg, [string]$Dir) {
  $p = @{ Execute = $Exe }
  if ($Arg) { $p.Argument = $Arg }
  if ($Dir) { $p.WorkingDirectory = $Dir }
  $a = New-ScheduledTaskAction @p
  $pr = New-ScheduledTaskPrincipal -UserId "Maia" -LogonType Interactive
  Register-ScheduledTask -TaskName $Name -Action $a -Principal $pr -Force | Out-Null
  Start-ScheduledTask -TaskName $Name
}

# gun-capture.ps1 kviečia pktmon, kuris rašo į stderr (pvz., „Packet Monitor is not running“);
# su $ErrorActionPreference = "Stop" nuotolinėje sesijoje tai nutrauktų skriptą, todėl čia "Continue"
function Invoke-Gun {
  $ErrorActionPreference = "Continue"
  & $GunScript @args 2>&1 | ForEach-Object { if ($_ -is [System.Management.Automation.ErrorRecord]) { "  $($_.Exception.Message)" } else { $_ } } | Out-Host
}

function Get-ProfileNames { @((Get-Cfg).shared.pico.profiles.name) }

function Resolve-Profile([string]$p) {
  $names = Get-ProfileNames
  if ($p -match '^\d+$' -and [int]$p -ge 1 -and [int]$p -le $names.Count) { return $names[[int]$p - 1] }
  if ($names -contains $p) { return $p }
  throw "Nėra profilio '$p'. Yra: $($names -join ' | ')"
}

function Set-JsonPath($obj, [string]$path, [string]$raw) {
  $parts = $path.Split(".")
  $cur = $obj
  for ($i = 0; $i -lt $parts.Count - 1; $i++) {
    if ($null -eq $cur.PSObject.Properties[$parts[$i]]) { throw "Nėra JSON lauko '$path' (nerasta '$($parts[$i])')" }
    $cur = $cur.($parts[$i])
  }
  $last = $parts[-1]
  if ($null -eq $cur.PSObject.Properties[$last]) { throw "Nėra JSON lauko '$path'" }
  $old = $cur.$last
  $val = if ($raw -match '^(true|false)$') { [bool]::Parse($raw) }
         elseif ($raw -match '^-?\d+$') { [int]$raw }
         elseif ($raw -match '^-?\d+\.\d+$') { [double]::Parse($raw, [Globalization.CultureInfo]::InvariantCulture) }
         else { $raw }
  $cur.$last = $val
  "$path : $old -> $val"
}

function Edit-Cfg($j, [string]$name) {
  $changes = @()
  $tr = $j.shared.pico.trackers | Where-Object { $_.name -eq "HK416" }
  $changes += "HK416 profilis: $($tr.profile) -> $name"
  $tr.profile = $name
  $j.shared.pico.recordTracking = -not $NoRecord
  if ($NetFrom) {
    if (-not (Test-Path $NetFrom)) { throw "Nėra $NetFrom (tinklo nustatymų šaltinis; -NetFrom `"`" - nekopijuoti)" }
    $src = Get-Content $NetFrom -Raw -Encoding UTF8 | ConvertFrom-Json
    $sn = if ($src.shared) { $src.shared } else { $src }
    if ($sn.network) {
      $old = $j.shared.network | ConvertTo-Json -Compress
      $j.shared.network = $sn.network
      $new = $j.shared.network | ConvertTo-Json -Compress
      $changes += if ($old -ne $new) { "network: $old -> $new" } else { "network: $new (kaip V4)" }
    }
    if ($sn.hk416.macAddress) { $j.shared.hk416.macAddress = $sn.hk416.macAddress }
  }
  foreach ($s in $Set) {
    $k, $v = $s.Split("=", 2)
    if ($null -eq $v) { throw "-Set '$s': reikia 'kelias=reikšmė'" }
    $changes += Set-JsonPath $j $k.Trim() $v.Trim()
  }
  $changes
}

function Close-Game {
  if (-not (Test-Game)) { return "neveikė" }
  Write-Host "Uždaromas žaidimas..."
  # Iš nuotolinės sesijos langas uždaromas tik priverstinai, Stop-ScheduledTask irgi nutraukia priverstinai,
  # todėl taskkill be /F paleidžiamas Maia sesijoje
  Start-AsMaiaTask "CloseSR" "C:\Windows\System32\taskkill.exe" "/IM $proc.exe" "C:\Windows\System32"
  for ($i = 0; $i -lt 20 -and (Test-Game); $i++) { Start-Sleep 1 }
  $how = "švelniai"
  if (Test-Game) {
    Write-Host "  Neužsidarė per 20 s - nutraukiama priverstinai (tracking įrašas gali būti nebaigtas)" -ForegroundColor Yellow
    Get-Process $proc | Stop-Process -Force
    Start-Sleep 2
    $how = "priverstinai"
  } else { Write-Host "  Užsidarė švelniai" -ForegroundColor Green }
  Stop-ScheduledTask -TaskName "RunV4b3" -EA SilentlyContinue
  $how
}

function Stop-Session {
  if (-not (Test-Path $currentFile)) {
    Write-Host "Aktyvios sesijos nėra."
    if (Test-Game) { Close-Game | Out-Null }
    return
  }
  $dir = (Get-Content $currentFile).Trim()
  $info = Get-Content (Join-Path $dir "info.json") -Raw -Encoding UTF8 | ConvertFrom-Json
  Write-Host "Užbaigiama sesija: $dir" -ForegroundColor Cyan
  $how = Close-Game
  $stopUtc = Get-Utc

  # V4 TrackingRecordings, sukurti šios sesijos metu
  $start = [DateTimeOffset]::Parse($info.start_utc).UtcDateTime
  $new = @(Get-ChildItem $trkDir -File -EA SilentlyContinue | Where-Object { $_.LastWriteTimeUtc -ge $start })
  $trk = @()
  if ($new.Count) {
    New-Item -ItemType Directory -Force (Join-Path $dir "tracking") | Out-Null
    $new | Copy-Item -Destination (Join-Path $dir "tracking")
    foreach ($c in $new | Where-Object { $_.Name -like "*.csv" }) {
      $sum = Test-Path ($c.FullName -replace "\.csv$", "_summary.txt")
      $trk += [pscustomobject]@{ file = $c.Name; MB = [math]::Round($c.Length / 1MB, 1); summary = $sum }
      Write-Host ("  Tracking: {0} {1} MB, {2}" -f $c.Name, [math]::Round($c.Length / 1MB, 1), $(if ($sum) { "su summary" } else { "BE summary" })) `
        -ForegroundColor $(if ($sum) { "Green" } else { "Yellow" })
    }
  } elseif ($info.record) { Write-Host "  DĖMESIO: naujų TrackingRecordings nėra" -ForegroundColor Yellow }

  # Player.log (perrašomas kiekvieną paleidimą) ir JSON
  $log = Get-ChildItem C:\Users\Maia\AppData\LocalLow -Recurse -Filter Player.log -EA SilentlyContinue |
    Where-Object { $_.FullName -match "QB|Shooting" } | Sort-Object LastWriteTime | Select-Object -Last 1
  if ($log) { Copy-Item $log.FullName $dir } else { Write-Host "  Player.log nerastas" -ForegroundColor Yellow }
  Copy-Item $cfg (Join-Path $dir "QBTSavedData_stop.json")

  # Ginklo paketai
  if ($info.gun_owned -and (Test-Path $gunCurrent)) {
    Invoke-Gun -Action mark -Note "sesija baigta"
    Invoke-Gun -Action stop
    if (Test-Path $info.gun_dir) { Move-Item $info.gun_dir (Join-Path $dir "gun") }
  }

  $info | Add-Member -Force stop_utc $stopUtc
  $info | Add-Member -Force closed $how
  $info | Add-Member -Force tracking $trk
  $info | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $dir "info.json") -Encoding UTF8
  Remove-Item $currentFile
  $mb = [math]::Round(((Get-ChildItem $dir -Recurse -File | Measure-Object Length -Sum).Sum) / 1MB, 1)
  Write-Host "  Išsaugota: $dir ($mb MB)" -ForegroundColor Green
}

function Start-Session {
  if (-not $TrackingProfile) { throw "Nurodyk profilį: -P <vardas arba numeris> (sąrašas: .\sr-session.ps1)" }
  $name = Resolve-Profile $TrackingProfile
  Edit-Cfg (Get-Cfg) $name | Out-Null          # patikrinti -Set laukus prieš ką nors stabdant
  if (-not $NoGun -and -not (Test-Path $GunScript)) { throw "Nėra $GunScript (arba -NoGun)" }

  Stop-Session

  $j = Get-Cfg                                  # iš naujo: žaidimas uždarant galėjo perrašyti failą
  $changes = Edit-Cfg $j $name
  Save-Cfg $j
  $changes | ForEach-Object { Write-Host "  $_" }

  New-Item -ItemType Directory -Force $Root | Out-Null
  $dir = Join-Path $Root ((Get-Date -Format "yyyyMMdd-HHmmss") + "_" + ($name -replace '[^\w\.-]', '_'))
  New-Item -ItemType Directory -Force $dir | Out-Null
  Copy-Item $cfg (Join-Path $dir "QBTSavedData_start.json")

  $gunDir = $null; $gunOwned = $false
  if (-not $NoGun) {
    if (Test-Path $gunCurrent) {
      $gunDir = (Get-Content $gunCurrent).Trim()
      Write-Host "  gun-capture jau vyksta ($gunDir) - sesija jo nestabdys" -ForegroundColor Yellow
    } else {
      Invoke-Gun -Action start
      $gunDir = (Get-Content $gunCurrent).Trim(); $gunOwned = $true
    }
    Invoke-Gun -Action mark -Note "profilis $name"
  }

  $info = [ordered]@{
    profile = $name; record = -not $NoRecord; set = $Set; changes = $changes; note = $Note
    start_utc = Get-Utc; start_local = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    gun_dir = $gunDir; gun_owned = $gunOwned; exe = $exe
  }
  Start-AsMaiaTask "RunV4b3" $exe "" $ExeDir
  $info | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $dir "info.json") -Encoding UTF8
  Set-Content $currentFile $dir

  for ($i = 0; $i -lt 15 -and -not (Test-Game); $i++) { Start-Sleep 1 }
  if (Test-Game) { Write-Host "Paleista $(Get-Date -Format 'HH:mm:ss'): '$name', Record Tracking = $(-not $NoRecord), ginklas = $(-not $NoGun)" -ForegroundColor Cyan }
  else { Write-Host "DĖMESIO: žaidimo procesas nepasirodė per 15 s (ar Maia prisijungusi? query user)" -ForegroundColor Red }
  Write-Host "Sesija: $dir"
}

function Show-Status {
  $cur = if (Test-Path $currentFile) { (Get-Content $currentFile).Trim() } else { $null }
  $curProf = ((Get-Cfg).shared.pico.trackers | Where-Object { $_.name -eq "HK416" }).profile
  Write-Host "Žaidimas: $(if (Test-Game) { 'veikia' } else { 'neveikia' })   gun-capture: $(if (Test-Path $gunCurrent) { 'vyksta' } else { 'ne' })"
  Write-Host "Aktyvi sesija: $(if ($cur) { $cur } else { 'nėra' })"
  Write-Host "Tinklas (naujas build'as): $((Get-Cfg).shared.network | ConvertTo-Json -Compress)"
  if ($NetFrom -and (Test-Path $NetFrom)) {
    $sv = Get-Content $NetFrom -Raw -Encoding UTF8 | ConvertFrom-Json
    $svn = if ($sv.shared) { $sv.shared.network } else { $sv.network }
    Write-Host "Tinklas (V4):              $($svn | ConvertTo-Json -Compress)"
  }
  $done = @(Get-ChildItem $Root -Directory -EA SilentlyContinue | Where-Object { $_.Name -like "$(Get-Date -Format yyyyMMdd)-*" })
  $names = Get-ProfileNames
  for ($i = 0; $i -lt $names.Count; $i++) {
    $safe = $names[$i] -replace '[^\w\.-]', '_'
    $n = @($done | Where-Object { $_.Name -match "^\d{8}-\d{6}_$([regex]::Escape($safe))$" }).Count
    $m = if ($n) { "  šiandien: $n" } else { "" }
    if ($names[$i] -eq $curProf) { $m += "  <- JSON" }
    Write-Host ("  {0}) {1}{2}" -f ($i + 1), $names[$i], $m)
  }
}

switch ($Action) {
  "status" { Show-Status }
  "start"  { Start-Session }
  "stop"   { Stop-Session }
  "mark"   {
    if (-not (Test-Path $currentFile)) { Write-Host "Aktyvios sesijos nėra - žymė neįrašyta (pirma: start -P ...)" -ForegroundColor Yellow; return }
    $dir = (Get-Content $currentFile).Trim()
    $mf = Join-Path $dir "markers.csv"
    if (-not (Test-Path $mf)) { "utc_ms,utc,note" | Set-Content $mf -Encoding UTF8 }
    $now = [DateTimeOffset]::UtcNow
    "$($now.ToUnixTimeMilliseconds()),$($now.ToString('o')),$($Note -replace ',', ';')" | Add-Content $mf -Encoding UTF8
    Write-Host "Pažymėta $($now.ToLocalTime().ToString('HH:mm:ss.fff')): $Note"
    if (Test-Path $gunCurrent) { Invoke-Gun -Action mark -Note $Note }
  }
}
