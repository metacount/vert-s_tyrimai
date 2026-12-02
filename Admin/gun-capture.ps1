# gun-capture.ps1
# Pasyviai įrašo ginklo (HK416) tinklo paketus UDP 5005 prievade su Windows pktmon,
# kartu GPU/NVENC apkrovą (nvidia-smi, gpu.csv) ir tinklo srautą (typeperf, net.csv) kas 1 s.
# Žaidimui netrukdo: prie prievado nesijungia, tik stebi tinklo plokštę.
# Paleisti VM'e kaip administratorius.
#
#   .\gun-capture.ps1 -Action start                 # pradėti įrašymą
#   .\gun-capture.ps1 -Action mark -Note "suvis 1"  # pažymėti veiksmą (UTC laikas į markers.csv)
#   .\gun-capture.ps1 -Action stop                  # sustabdyti, konvertuoti į pcapng ir txt
#
# Rezultatai: C:\Temp\gun\<data-laikas>\  (gun.etl, gun.pcapng, gun.txt, state-*.txt, markers.csv)

param(
  [Parameter(Mandatory)] [ValidateSet("start", "mark", "stop")] [string]$Action,
  [string]$Note = "",
  [int]$Port = 5005,
  [string]$GunMac = "44-B1-76-A8-E9-7C",
  [string]$Group = "239.0.0.222"
)

$root = "C:\Temp\gun"
$currentFile = Join-Path $root "current.txt"
function Get-UtcMs { [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() }

function Write-State([string]$path) {
  & {
    "UTC: $([DateTime]::UtcNow.ToString('o'))"
    "--- UDP $Port klausytojai ---"
    Get-NetUDPEndpoint -LocalPort $Port -EA SilentlyContinue | ForEach-Object {
      $p = Get-Process -Id $_.OwningProcess -EA SilentlyContinue
      "$($_.LocalAddress):$($_.LocalPort)  PID=$($_.OwningProcess)  $($p.ProcessName)"
    }
    "--- Shooting Range procesas ---"
    Get-Process | Where-Object { $_.Name -match "ShootingRange|QBTechnologies" } | Select-Object Name, Id, StartTime | Format-Table -AutoSize
    "--- Multicast narystės (ar prisijungta prie $Group) ---"
    netsh interface ipv4 show joins
    "--- Ginklo MAC $GunMac ARP lentelėje (IP, jei tame pačiame tinkle) ---"
    Get-NetNeighbor -LinkLayerAddress $GunMac -EA SilentlyContinue | Select-Object IPAddress, InterfaceAlias, State | Format-Table -AutoSize
    "--- PBS ir V4 UDP prievadai (visi UDP su procesais) ---"
    Get-NetUDPEndpoint -EA SilentlyContinue | ForEach-Object {
      $p = Get-Process -Id $_.OwningProcess -EA SilentlyContinue
      if ($p.ProcessName -match "ShootingRange|QBTechnologies|Streaming|PICO|pico") { "$($_.LocalAddress):$($_.LocalPort)  $($p.ProcessName)" }
    }
  } *>&1 | Out-File $path -Encoding utf8 -Width 300
}

# Sustabdo nvidia-smi / typeperf, kurie rašo į C:\Temp\gun (likę nuo anksčiau nesustabdyto įrašo)
function Stop-Orphans {
  Get-CimInstance Win32_Process -Filter "Name='nvidia-smi.exe' OR Name='typeperf.exe'" |
    Where-Object { $_.CommandLine -like "*$root*" } |
    ForEach-Object { Write-Host "Stabdomas likęs procesas $($_.Name) PID $($_.ProcessId)"; Stop-Process -Id $_.ProcessId -Force -EA SilentlyContinue }
}

switch ($Action) {
  "start" {
    if (Test-Path $currentFile) {
      Write-Host "Įrašymas jau vyksta: $(Get-Content $currentFile). Pirmiausia: -Action stop" -ForegroundColor Yellow
      return
    }
    Stop-Orphans
    $dir = Join-Path $root (Get-Date -Format "yyyyMMdd-HHmmss")
    New-Item -ItemType Directory -Force $dir | Out-Null
    Set-Content $currentFile $dir -Encoding utf8
    "utc_ms,note" | Set-Content (Join-Path $dir "markers.csv") -Encoding utf8
    "$(Get-UtcMs),capture_start" | Add-Content (Join-Path $dir "markers.csv") -Encoding utf8

    Write-State (Join-Path $dir "state-start.txt")

    pktmon stop 2>$null | Out-Null
    pktmon filter remove | Out-Null
    pktmon filter add GUN -t UDP -p $Port | Out-Null
    pktmon filter add GUNMAC -m $GunMac | Out-Null      # visas ginklo srautas (jei tame pačiame L2 tinkle)
    pktmon filter list
    pktmon start --capture --comp nics --pkt-size 0 --file-name (Join-Path $dir "gun.etl")

    # GPU / NVENC kas 1 s (laikas - VM vietinis)
    $gpuArgs = "--query-gpu=timestamp,utilization.gpu,utilization.encoder,utilization.decoder,memory.used,temperature.gpu,clocks.gr,power.draw --format=csv -lms 1000 -f `"$(Join-Path $dir 'gpu.csv')`""
    $nv = Start-Process "C:\Windows\System32\nvidia-smi.exe" -ArgumentList $gpuArgs -PassThru -WindowStyle Hidden
    # Tinklo srautas kas 1 s (siunčiama = PBS vaizdo srautas į akinius)
    $netArgs = "`"\Network Interface(*)\Bytes Sent/sec`" `"\Network Interface(*)\Bytes Received/sec`" -si 1 -f CSV -o `"$(Join-Path $dir 'net.csv')`" -y"
    $tp = Start-Process "typeperf.exe" -ArgumentList $netArgs -PassThru -WindowStyle Hidden
    "$($nv.Id),$($tp.Id)" | Set-Content (Join-Path $dir "pids.txt") -Encoding utf8

    Write-Host "Įrašymas pradėtas: $dir (ginklas + GPU + tinklas)" -ForegroundColor Green
  }

  "mark" {
    $dir = Get-Content $currentFile -EA Stop
    $line = "$(Get-UtcMs),$($Note -replace ',', ';')"
    Add-Content (Join-Path $dir "markers.csv") $line -Encoding utf8
    Write-Host "Pažymėta: $line"
  }

  "stop" {
    $dir = Get-Content $currentFile -EA Stop
    "$(Get-UtcMs),capture_stop" | Add-Content (Join-Path $dir "markers.csv") -Encoding utf8
    pktmon stop
    pktmon filter remove | Out-Null
    $pidFile = Join-Path $dir "pids.txt"
    if (Test-Path $pidFile) {
      (Get-Content $pidFile) -split "," | Where-Object { $_ } | ForEach-Object { Stop-Process -Id ([int]$_) -Force -EA SilentlyContinue }
    }
    Stop-Orphans
    Write-State (Join-Path $dir "state-stop.txt")

    $etl = Join-Path $dir "gun.etl"
    pktmon etl2pcap $etl --out (Join-Path $dir "gun.pcapng")
    pktmon etl2txt $etl --out (Join-Path $dir "gun.txt") --hex 2>$null
    if (-not (Test-Path (Join-Path $dir "gun.txt"))) { pktmon etl2txt $etl --out (Join-Path $dir "gun.txt") }

    Remove-Item $currentFile -EA SilentlyContinue
    Get-ChildItem $dir | Select-Object Name, Length | Format-Table -AutoSize
    Write-Host "Baigta: $dir" -ForegroundColor Green
  }
}
