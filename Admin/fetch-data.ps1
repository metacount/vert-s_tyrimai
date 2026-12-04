# fetch-data.ps1
# Parsisiunčia iš maia-2001 į savo kompiuterį visus tyrimų duomenis, kurių dar nėra lokaliai.
# Paleisti SAVO kompiuteryje (ne VM viduje), kai atidaryta sesija $s:
#
#   & C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s            # parodo, kas bus kopijuojama, ir kopijuoja
#   & C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -List      # tik parodo, nieko nekopijuoja
#   & C:\Code\Tyrimai\Admin\fetch-data.ps1 -Session $s -Skip 20261202-150211   # praleisti aplanką (pvz., didelį)
#
# Kas kopijuojama:
#   C:\Temp\gun\<aplankas>    -> data\gun\<aplankas>       (ginklo paketai, gpu.csv, net.csv, VM video, jei buvo)
#   C:\Temp\video\<aplankas>  -> data\video\vm\<aplankas>  (VM video be ginklo įrašo)
#   C:\Temp\sr\<aplankas>     -> data\sr_sessions\<aplankas>  (sr-session.ps1: tracking, Player.log, JSON, gun, info.json)
#   V4 TrackingRecordings\*   -> data\sr_tracking\          (tik nauji failai)
#   V4 Player.log ir QBTSavedData.json -> data\sr_logs\<data-laikas>\
# Jau esantys lokalūs aplankai ir failai neperrašomi.

param(
  [Parameter(Mandatory)] [System.Management.Automation.Runspaces.PSSession]$Session,
  [string]$Data = "C:\Code\Tyrimai\ShootingRange\data",
  [string[]]$Skip = @(),
  [switch]$List,
  # Kito Shooting Range diegimo aplankas (pvz., 1.7.0-beta3 testui) ir poaplankis data\sr_tracking\<TrackingSub>
  [string]$V4 = "C:\experiences\VRShootingRange-V4\installed_game\ShootingRange",
  [string]$TrackingSub = ""
)

$v4 = $V4
$trackingDst = if ($TrackingSub) { Join-Path $Data "sr_tracking\$TrackingSub" } else { Join-Path $Data "sr_tracking" }

$remote = Invoke-Command -Session $Session -ArgumentList $v4 {
  param($v4)
  $dirs = foreach ($root in "C:\Temp\gun", "C:\Temp\video", "C:\Temp\sr") {
    Get-ChildItem $root -Directory -EA SilentlyContinue | ForEach-Object {
      [pscustomobject]@{
        Kind = (Split-Path $root -Leaf)
        Name = $_.Name
        Path = $_.FullName
        MB   = [math]::Round(((Get-ChildItem $_.FullName -Recurse -File | Measure-Object Length -Sum).Sum) / 1MB, 1)
        Active = (Test-Path (Join-Path $root "current.txt")) -and ((Get-Content (Join-Path $root "current.txt")).Trim() -eq $_.FullName)
      }
    }
  }
  $tracking = Get-ChildItem (Join-Path $v4 "QBTechnologies\TrackingRecordings") -File -EA SilentlyContinue |
    Select-Object Name, FullName, Length
  $logs = @(Get-ChildItem "C:\Users\Maia\AppData\LocalLow" -Recurse -File -Include "Player.log", "Player-prev.log" -EA SilentlyContinue |
              Where-Object { $_.FullName -match "QB|Shooting" }) +
          @(Get-Item (Join-Path $v4 "QBTechnologies\QBTSavedData.json") -EA SilentlyContinue)
  [pscustomobject]@{ Dirs = $dirs; Tracking = $tracking; Logs = ($logs | Select-Object Name, FullName, Length) }
}

function Get-LocalDir($d) {
  switch ($d.Kind) {
    "gun"     { Join-Path $Data "gun" }
    "sr"      { Join-Path $Data "sr_sessions" }
    default   { Join-Path $Data "video\vm" }
  }
}

# 1. Aplankai
$plan = foreach ($d in $remote.Dirs) {
  $dst = Get-LocalDir $d
  $state = if ($d.Active) { "VYKSTA įrašas - praleidžiama" }
           elseif ($Skip -contains $d.Name) { "praleidžiama (-Skip)" }
           elseif (Test-Path (Join-Path $dst $d.Name)) { "jau yra" }
           else { "KOPIJUOTI" }
  [pscustomobject]@{ Tipas = $d.Kind; Aplankas = $d.Name; MB = $d.MB; Busena = $state; Path = $d.Path; Dst = $dst }
}
$plan | Format-Table Tipas, Aplankas, MB, Busena -AutoSize

$newTracking = @($remote.Tracking | Where-Object { -not (Test-Path (Join-Path $trackingDst $_.Name)) })
Write-Host "V4 TrackingRecordings: nauji failai $($newTracking.Count) iš $(@($remote.Tracking).Count)"
Write-Host "V4 žurnalai: $((@($remote.Logs) | ForEach-Object Name) -join ', ')"

if ($List) { return }

foreach ($p in $plan | Where-Object Busena -eq "KOPIJUOTI") {
  New-Item -ItemType Directory -Force $p.Dst | Out-Null
  Write-Host "Kopijuojama $($p.Path) ($($p.MB) MB) -> $($p.Dst)" -ForegroundColor Cyan
  Copy-Item $p.Path -Destination $p.Dst -Recurse -FromSession $Session
  # Patikrinimas: dideli failai per WinRM kartais nukopijuojami nepilnai be klaidos
  $localMB = [math]::Round(((Get-ChildItem (Join-Path $p.Dst $p.Aplankas) -Recurse -File | Measure-Object Length -Sum).Sum) / 1MB, 1)
  if ($localMB -lt $p.MB) { Write-Host "  DĖMESIO: nukopijuota $localMB MB iš $($p.MB) MB - kopijuoti iš naujo" -ForegroundColor Red }
  else { Write-Host "  OK: $localMB MB" -ForegroundColor Green }
}

# 2. V4 TrackingRecordings
if ($newTracking.Count) {
  $dst = $trackingDst
  New-Item -ItemType Directory -Force $dst | Out-Null
  foreach ($t in $newTracking) { Copy-Item $t.FullName -Destination $dst -FromSession $Session }
  Write-Host "TrackingRecordings nukopijuota: $($newTracking.Count)" -ForegroundColor Cyan
}

# 3. V4 žurnalai (kiekvieną kartą nauja kopija, nes Player.log perrašomas paleidus V4)
if (@($remote.Logs).Count) {
  $dst = Join-Path $Data ("sr_logs\" + (Get-Date -Format "yyyyMMdd-HHmmss"))
  New-Item -ItemType Directory -Force $dst | Out-Null
  foreach ($l in $remote.Logs) { Copy-Item $l.FullName -Destination $dst -FromSession $Session }
  Write-Host "V4 žurnalai -> $dst" -ForegroundColor Cyan
}

Write-Host "Baigta." -ForegroundColor Green
