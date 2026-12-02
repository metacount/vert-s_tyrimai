# vm-inventory.ps1
# Surenka stoties VM būseną prieš ALVR diegimą. NIEKO NEKEIČIA - tik skaito.
# Paleisti VM'e PowerShell lange kaip administratorius:
#   powershell -ExecutionPolicy Bypass -File .\vm-inventory.ps1
# Rezultatas: C:\Temp\vm-inventory.txt (atsidaro Notepad'e)

New-Item -ItemType Directory -Force C:\Temp | Out-Null
$out = "C:\Temp\vm-inventory.txt"

& {
  "=== Sistema ==="; hostname; (Get-CimInstance Win32_OperatingSystem) | Select-Object Caption, Version, BuildNumber | Format-List

  "=== GPU ==="
  Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion | Format-Table -AutoSize
  & "C:\Windows\System32\nvidia-smi.exe" --query-gpu=name,driver_version,memory.total,encoder.stats.sessionCount --format=csv 2>&1

  "=== Programos ==="
  Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*, HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*, HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* -EA SilentlyContinue |
    Where-Object { $_.DisplayName -match "Steam|Virtual Desktop|ALVR|Apollo|Alloy|NVIDIA Graphics|webrtc|UltraVNC" } |
    Select-Object DisplayName, DisplayVersion | Sort-Object DisplayName | Format-Table -AutoSize

  "=== Paslaugos ==="
  Get-Service | Where-Object { $_.Name -match "station|Virtual|Apollo|alloy|webrtc|vnc" } | Select-Object Name, Status, StartType | Format-Table -AutoSize

  "=== Veikiantys VR procesai ==="
  Get-Process | Where-Object { $_.Name -match "vr|Virtual|steam|alvr|station" } | Select-Object Name, Id, Path | Format-Table -AutoSize

  "=== OpenXR runtime ==="
  (Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1 -EA SilentlyContinue).ActiveRuntime

  "=== Steam / SteamVR ==="
  $steam = (Get-ItemProperty HKCU:\Software\Valve\Steam -EA SilentlyContinue).SteamPath
  if (-not $steam) { $steam = "C:\Program Files (x86)\Steam" }
  "SteamPath: $steam"
  $svr = Join-Path $steam "steamapps\common\SteamVR"
  "SteamVR katalogas yra: $(Test-Path $svr)"
  Get-Content (Join-Path $svr "bin\version.txt") -EA SilentlyContinue
  "--- openvrpaths.vrpath ---"; Get-Content "$env:LOCALAPPDATA\openvr\openvrpaths.vrpath" -EA SilentlyContinue
  "--- SteamVR tvarkyklės ---"; Get-ChildItem (Join-Path $svr "drivers") -Directory -EA SilentlyContinue | Select-Object Name
  "--- steamvr.vrsettings ---"; Get-Content (Join-Path $steam "config\steamvr.vrsettings") -EA SilentlyContinue

  "=== VDS nustatymai ==="
  # be paskyrų ir kompiuterio ID (užšifruoti prisijungimo duomenys)
  $vds = "C:\ProgramData\Virtual Desktop\StreamerSettings.json"
  if (Test-Path $vds) { Get-Content $vds -Raw | ConvertFrom-Json | Select-Object * -ExcludeProperty Accounts, ProtectedComputerID | ConvertTo-Json -Depth 5 }

  "=== VDS failai ==="
  foreach ($d in "C:\ProgramData\Virtual Desktop", "$env:LOCALAPPDATA\Virtual Desktop", "$env:APPDATA\Virtual Desktop", "C:\Program Files\Virtual Desktop Streamer") {
    if (Test-Path $d) { "--- $d ---"; Get-ChildItem $d -Recurse -File -EA SilentlyContinue | Select-Object FullName, Length, LastWriteTime | Format-Table -AutoSize }
  }
  "--- Naujausio VDS žurnalo pabaiga ---"
  $log = Get-ChildItem "C:\ProgramData\Virtual Desktop", "$env:LOCALAPPDATA\Virtual Desktop" -Recurse -Include *.log, *.txt -EA SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($log) { $log.FullName; Get-Content $log.FullName -Tail 60 }

  "=== Tinklas ==="
  Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" } | Select-Object InterfaceAlias, IPAddress, PrefixLength | Format-Table -AutoSize
  Get-NetConnectionProfile | Select-Object InterfaceAlias, NetworkCategory | Format-Table -AutoSize
  "--- Ugniasienė ---"; Get-NetFirewallProfile | Select-Object Name, Enabled | Format-Table -AutoSize
  "--- Užimti ALVR prievadai (9943/9944) ---"
  Get-NetUDPEndpoint -LocalPort 9943, 9944 -EA SilentlyContinue; Get-NetTCPConnection -LocalPort 9943, 9944 -EA SilentlyContinue

  "=== Station agent ==="
  $agent = Get-CimInstance Win32_Service | Where-Object { $_.Name -match "^station-agent" } | Select-Object -First 1
  if ($agent) {
    $agent.PathName
    $cfg = Join-Path (Split-Path ($agent.PathName.Trim('"').Split('"')[0])) "configs\config.yaml"
    Get-Content $cfg -EA SilentlyContinue | Select-String -NotMatch "key|secret|token|password"
  }

  "=== Patirtys ==="
  Get-ChildItem C:\experiences -Directory -EA SilentlyContinue | ForEach-Object {
    $m = Join-Path $_.FullName "metadata.json"
    $j = if (Test-Path $m) { Get-Content $m -Raw | ConvertFrom-Json } else { $null }
    [pscustomobject]@{ Id = $_.Name; Name = $j.displayName; Duration = $j.duration; Launch = "$($j.launchCommand)$($j.executablePath)" }
  } | Format-Table -AutoSize

  "=== Diskas ==="; Get-PSDrive C | Select-Object Used, Free
} *>&1 | Out-File $out -Encoding utf8 -Width 300

if (-not $PSSenderInfo) { notepad $out }   # nuotoliniu būdu Notepad neatidaromas
