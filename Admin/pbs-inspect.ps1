# pbs-inspect.ps1
# Išnagrinėja PICO Business Streaming (PBS) diegimą. NIEKO NEKEIČIA - tik skaito.
# Paleisti VM'e:  powershell -ExecutionPolicy Bypass -File .\pbs-inspect.ps1
# Rezultatas: C:\Temp\pbs-inspect.txt

New-Item -ItemType Directory -Force C:\Temp | Out-Null
$out = "C:\Temp\pbs-inspect.txt"
$match = "Business|Streaming|PICO|pico|streamingassistant"
$secret = "token|secret|password|passwd|key|auth|cookie|session"

$dirs = @(
  "C:\Program Files\Business Streaming",
  "C:\Program Files\Streaming Service",
  "C:\Users\Maia\AppData\Local\streamingassistant-updater"
)
# Galimos žurnalų ir nustatymų vietos
$dataRoots = "C:\ProgramData", "C:\Users\Maia\AppData\Roaming", "C:\Users\Maia\AppData\Local", "C:\Users\Maia\AppData\LocalLow", "C:\Users\Maia\Documents"

& {
  "=== Programos (registras) ==="
  Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*, HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\* -EA SilentlyContinue |
    Where-Object { $_.DisplayName -match $match } | Select-Object DisplayName, DisplayVersion, Publisher, InstallLocation | Format-List

  "=== Paslaugos ==="
  Get-CimInstance Win32_Service | Where-Object { $_.Name -match $match -or $_.PathName -match $match } |
    Select-Object Name, DisplayName, State, StartMode, PathName | Format-List

  "=== Procesai ==="
  Get-Process | Where-Object { $_.Name -match $match -or $_.Path -match $match } | Select-Object Name, Id, Path | Format-Table -AutoSize

  "=== Tinklo prievadai (PBS procesai) ==="
  $pids = (Get-Process | Where-Object { $_.Path -match $match }).Id
  Get-NetTCPConnection -State Listen -EA SilentlyContinue | Where-Object { $pids -contains $_.OwningProcess } |
    ForEach-Object { "TCP $($_.LocalAddress):$($_.LocalPort)  $((Get-Process -Id $_.OwningProcess).Name)" }
  Get-NetUDPEndpoint -EA SilentlyContinue | Where-Object { $pids -contains $_.OwningProcess } |
    ForEach-Object { "UDP $($_.LocalAddress):$($_.LocalPort)  $((Get-Process -Id $_.OwningProcess).Name)" }

  "=== OpenXR runtime ==="
  "Aktyvus: " + (Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1 -EA SilentlyContinue).ActiveRuntime
  "Galimi:"; (Get-Item HKLM:\SOFTWARE\Khronos\OpenXR\1\AvailableRuntimes -EA SilentlyContinue).Property
  "API layers:"; (Get-Item HKLM:\SOFTWARE\Khronos\OpenXR\1\ApiLayers\Implicit -EA SilentlyContinue).Property

  "=== SteamVR tvarkyklės (openvrpaths) ==="
  Get-Content "C:\Users\Maia\AppData\Local\openvr\openvrpaths.vrpath" -EA SilentlyContinue

  foreach ($d in $dirs) {
    if (-not (Test-Path $d)) { continue }
    ""
    "##### $d #####"
    "--- .exe / .dll su versijomis (pagrindiniai) ---"
    Get-ChildItem $d -Recurse -File -Include *.exe -EA SilentlyContinue | ForEach-Object {
      [pscustomobject]@{ Path = $_.FullName.Replace($d, "."); MB = [math]::Round($_.Length / 1MB, 1); Product = $_.VersionInfo.ProductName; Version = $_.VersionInfo.FileVersion }
    } | Format-Table -AutoSize
    "--- OpenXR / OpenVR failai ---"
    Get-ChildItem $d -Recurse -File -EA SilentlyContinue | Where-Object { $_.Name -match "openxr|openvr|vrdrivermanifest|driver_" } | ForEach-Object { $_.FullName.Replace($d, ".") }
    "--- Katalogų struktūra (iki 3 lygių, be node_modules/locales) ---"
    Get-ChildItem $d -Recurse -Directory -Depth 2 -EA SilentlyContinue | Where-Object { $_.FullName -notmatch "node_modules|locales" } | ForEach-Object { $_.FullName.Replace($d, ".") }
    "--- Konfigūracijos failai (json/ini/xml/yaml/cfg/conf < 100 KB) ---"
    Get-ChildItem $d -Recurse -File -Include *.json, *.ini, *.xml, *.yaml, *.yml, *.cfg, *.conf -EA SilentlyContinue |
      Where-Object { $_.Length -lt 100KB -and $_.FullName -notmatch "node_modules|locales" } | Select-Object -First 30 | ForEach-Object {
        "## $($_.FullName.Replace($d, '.')) ($($_.Length) B)"
        Get-Content $_.FullName -TotalCount 40 -EA SilentlyContinue | Select-String -NotMatch $secret
      }
  }

  ""
  "=== Žurnalų ir nustatymų katalogai kitur ==="
  foreach ($r in $dataRoots) {
    Get-ChildItem $r -Directory -EA SilentlyContinue | Where-Object { $_.Name -match $match } | ForEach-Object {
      "--- $($_.FullName) ---"
      Get-ChildItem $_.FullName -Recurse -File -EA SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 40 |
        Select-Object @{n='File'; e={ $_.FullName.Replace($r, '') }}, Length, LastWriteTime | Format-Table -AutoSize
    }
  }

  ""
  "=== Naujausi žurnalai (pabaiga 40 eil.) ==="
  $logs = foreach ($r in $dirs + $dataRoots) {
    Get-ChildItem $r -Recurse -File -Include *.log, *.txt -EA SilentlyContinue |
      Where-Object { $_.FullName -match $match -and $_.FullName -notmatch "node_modules|LICENSE|licen" }
  }
  foreach ($l in $logs | Sort-Object LastWriteTime -Descending | Select-Object -First 5) {
    "--- $($l.FullName) ($($l.Length) B, $($l.LastWriteTime)) ---"
    Get-Content $l.FullName -Tail 40 -EA SilentlyContinue | Select-String -NotMatch $secret
  }
} *>&1 | Out-File $out -Encoding utf8 -Width 300

if (-not $PSSenderInfo) { notepad $out }   # nuotoliniu būdu Notepad neatidaromas
