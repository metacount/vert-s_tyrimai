# sr-inspect.ps1
# Išnagrinėja Shooting Range (ir kitų Unity patirčių) sandarą. NIEKO NEKEIČIA - tik skaito.
# Paleisti VM'e kaip naudotojas Maia (kad matytųsi jo AppData), PowerShell lange:
#   powershell -ExecutionPolicy Bypass -File .\sr-inspect.ps1
# Rezultatas: C:\Temp\sr-inspect.txt (atsidaro Notepad'e)

New-Item -ItemType Directory -Force C:\Temp | Out-Null
$out = "C:\Temp\sr-inspect.txt"
$pattern = "ShootingRange"

& {
  "=== OpenXR runtime'ai ==="
  "Aktyvus: " + (Get-ItemProperty HKLM:\SOFTWARE\Khronos\OpenXR\1 -EA SilentlyContinue).ActiveRuntime
  "Galimi:"
  (Get-Item HKLM:\SOFTWARE\Khronos\OpenXR\1\AvailableRuntimes -EA SilentlyContinue).Property

  foreach ($dir in Get-ChildItem C:\experiences -Directory | Where-Object Name -match $pattern) {
    ""
    "##################################################################"
    "### $($dir.FullName)"
    "##################################################################"

    "--- metadata.json ---"
    Get-Content (Join-Path $dir.FullName "metadata.json") -EA SilentlyContinue

    "--- .exe failai ---"
    Get-ChildItem $dir.FullName -Recurse -Filter *.exe -EA SilentlyContinue |
      Where-Object { $_.Name -notmatch "UnityCrashHandler" } |
      ForEach-Object { [pscustomobject]@{
        Path = $_.FullName.Replace($dir.FullName, ".")
        SizeMB = [math]::Round($_.Length / 1MB, 1)
        Product = $_.VersionInfo.ProductName
        Company = $_.VersionInfo.CompanyName
        Version = $_.VersionInfo.FileVersion
        Modified = $_.LastWriteTime
      } } | Format-Table -AutoSize

    "--- Unity versija (UnityPlayer.dll) ---"
    Get-ChildItem $dir.FullName -Recurse -Filter UnityPlayer.dll -EA SilentlyContinue |
      ForEach-Object { "$($_.FullName.Replace($dir.FullName, '.')) : $($_.VersionInfo.FileVersion)" }

    foreach ($data in Get-ChildItem $dir.FullName -Recurse -Directory -Filter *_Data -EA SilentlyContinue) {
      "--- $($data.FullName.Replace($dir.FullName, '.')) ---"
      "boot.config:"
      Get-Content (Join-Path $data.FullName "boot.config") -EA SilentlyContinue
      "Plugins (XR ir kt.):"
      Get-ChildItem (Join-Path $data.FullName "Plugins") -Recurse -File -EA SilentlyContinue |
        Select-Object @{n='Plugin'; e={ $_.FullName.Replace($data.FullName, '.') }}, @{n='KB'; e={ [math]::Round($_.Length / 1KB) }} | Format-Table -AutoSize
      "UnitySubsystems (XR provider'iai):"
      Get-ChildItem (Join-Path $data.FullName "UnitySubsystems") -Recurse -File -EA SilentlyContinue | ForEach-Object { "## $($_.Name)"; Get-Content $_.FullName -EA SilentlyContinue }
      "StreamingAssets (pirmi 50):"
      Get-ChildItem (Join-Path $data.FullName "StreamingAssets") -Recurse -File -EA SilentlyContinue | Select-Object -First 50 |
        Select-Object @{n='File'; e={ $_.FullName.Replace($data.FullName, '.') }}, Length | Format-Table -AutoSize
      "Managed DLL (pirmi 80, rodo naudojamas bibliotekas):"
      Get-ChildItem (Join-Path $data.FullName "Managed") -Filter *.dll -EA SilentlyContinue | Select-Object -First 80 -ExpandProperty Name
    }

    "--- Konfigūracijos failai už *_Data ribų ---"
    Get-ChildItem $dir.FullName -Recurse -File -Include *.json, *.ini, *.xml, *.cfg, *.config, *.yaml, *.txt -EA SilentlyContinue |
      Where-Object { $_.FullName -notmatch "_Data\\(Managed|Plugins|il2cpp_data|Resources)" -and $_.Length -lt 200KB } |
      Select-Object -First 40 | ForEach-Object { "## $($_.FullName.Replace($dir.FullName, '.')) ($($_.Length) B)" ; Get-Content $_.FullName -TotalCount 30 -EA SilentlyContinue }
  }

  ""
  "=== Unity Player.log failai (visi naudotojai) ==="
  $logs = Get-ChildItem C:\Users\*\AppData\LocalLow -Recurse -Filter "Player*.log" -EA SilentlyContinue
  $logs | Select-Object FullName, Length, LastWriteTime | Format-Table -AutoSize
  foreach ($l in $logs | Where-Object { $_.FullName -match "QB|Shoot|Range" }) {
    "--- $($l.FullName): pradžia (60 eil.) ---"; Get-Content $l.FullName -TotalCount 60 -EA SilentlyContinue
    "--- $($l.FullName): pabaiga (60 eil.) ---"; Get-Content $l.FullName -Tail 60 -EA SilentlyContinue
  }

  ""
  "=== Unity PlayerPrefs registre ==="
  Get-ChildItem HKCU:\Software -EA SilentlyContinue | Where-Object { $_.PSChildName -match "QB|Branch" } | ForEach-Object {
    Get-ChildItem $_.PSPath -EA SilentlyContinue | ForEach-Object { "## $($_.Name)"; (Get-ItemProperty $_.PSPath | Out-String) }
  }
} *>&1 | Out-File $out -Encoding utf8 -Width 300

if (-not $PSSenderInfo) { notepad $out }   # nuotoliniu būdu Notepad neatidaromas
