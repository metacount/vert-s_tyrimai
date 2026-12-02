# video-capture.ps1
# Įrašo VM darbalaukio (V4 lango) vaizdą su ffmpeg Maia sesijoje (per užduočių planuoklį).
# Jei vyksta gun-capture.ps1 įrašas, video rašomas į tą patį aplanką (C:\Temp\gun\<data-laikas>).
# Paleisti VM'e kaip administratorius (per Invoke-Command -Session $s).
#
#   .\video-capture.ps1 -Action start        # pradėti
#   .\video-capture.ps1 -Action stop         # sustabdyti
#
# Rezultatai: video_vm.mkv, video_vm_start_utc.txt (UTC ms prieš ffmpeg paleidimą), ffmpeg_vm.log
# MKV pasirinktas todėl, kad failas lieka tinkamas net priverstinai nutraukus ffmpeg.

param(
  [Parameter(Mandatory)] [ValidateSet("start", "stop", "worker")] [string]$Action,
  [string]$Out = "",
  [int]$Fps = 60,
  [string]$Bitrate = "25M",
  [string]$Encoder = "h264_nvenc",
  [string]$FFmpeg = "C:\Program Files\Virtual Desktop Streamer\ffmpeg.exe",
  [string]$User = "Maia"
)

$videoRoot = "C:\Temp\video"
$currentFile = Join-Path $videoRoot "current.txt"
$gunCurrent = "C:\Temp\gun\current.txt"
$taskName = "VideoCapture"
function Get-UtcMs { [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() }

switch ($Action) {
  "start" {
    New-Item -ItemType Directory -Force $videoRoot | Out-Null
    if (Test-Path $currentFile) { Write-Host "Video jau įrašomas: $(Get-Content $currentFile). Pirmiausia: -Action stop" -ForegroundColor Yellow; return }
    if (-not (Test-Path $FFmpeg)) { Write-Host "Nerastas ffmpeg: $FFmpeg" -ForegroundColor Red; return }

    $dir = if (Test-Path $gunCurrent) { (Get-Content $gunCurrent).Trim() } else { Join-Path $videoRoot (Get-Date -Format "yyyyMMdd-HHmmss") }
    New-Item -ItemType Directory -Force $dir | Out-Null
    icacls $dir /grant "${User}:(OI)(CI)M" | Out-Null          # kad Maia galėtų rašyti
    Set-Content $currentFile $dir -Encoding utf8

    $markers = Join-Path $dir "markers.csv"
    if (Test-Path $markers) { "$(Get-UtcMs),video_start" | Add-Content $markers -Encoding utf8 }

    $script = $PSCommandPath
    $arg = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`" -Action worker -Out `"$dir`" -Fps $Fps -Bitrate $Bitrate -Encoder $Encoder -FFmpeg `"$FFmpeg`""
    $a = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arg
    $p = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive
    Register-ScheduledTask -TaskName $taskName -Action $a -Principal $p -Force | Out-Null
    Start-ScheduledTask -TaskName $taskName
    Start-Sleep 3
    $ff = Get-CimInstance Win32_Process -Filter "Name='ffmpeg.exe'" | Where-Object { $_.CommandLine -match "video_vm" }
    if ($ff) { Write-Host "Video įrašymas pradėtas: $dir (ffmpeg PID $($ff.ProcessId))" -ForegroundColor Green }
    else { Write-Host "ffmpeg nepasileido. Žr. $dir\ffmpeg_vm.log ir: query user" -ForegroundColor Yellow }
  }

  "worker" {
    # Vykdoma Maia sesijoje
    Set-Content (Join-Path $Out "video_vm_start_utc.txt") (Get-UtcMs) -Encoding ascii
    # Start-Process, kad log'as būtų paprastas tekstas (PS 5.1 "2>" rašo UTF-16 su klaidų antraštėmis)
    $ffArgs = "-hide_banner -y -f gdigrab -framerate $Fps -draw_mouse 0 -i desktop " +
              "-c:v $Encoder -preset p1 -b:v $Bitrate -g $Fps `"$(Join-Path $Out 'video_vm.mkv')`""
    Start-Process -FilePath $FFmpeg -ArgumentList $ffArgs -NoNewWindow -Wait `
      -RedirectStandardError (Join-Path $Out "ffmpeg_vm.log")
  }

  "stop" {
    $dir = if (Test-Path $currentFile) { (Get-Content $currentFile).Trim() } else { "" }
    Stop-ScheduledTask -TaskName $taskName -EA SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='ffmpeg.exe'" | Where-Object { $_.CommandLine -match "video_vm" } |
      ForEach-Object { Stop-Process -Id $_.ProcessId -Force -EA SilentlyContinue }
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -EA SilentlyContinue
    if ($dir) {
      $markers = Join-Path $dir "markers.csv"
      if (Test-Path $markers) { "$(Get-UtcMs),video_stop" | Add-Content $markers -Encoding utf8 }
      # ffmpeg nutraukiamas priverstinai, todėl MKV neturi indekso (negalima prasukti).
      # Perpakuojama į MP4 be perkodavimo: atsiranda trukmė ir prasukimas. MKV paliekamas.
      $mkv = Join-Path $dir "video_vm.mkv"
      if (Test-Path $mkv) {
        Start-Sleep 1
        Start-Process -FilePath $FFmpeg -NoNewWindow -Wait -RedirectStandardError (Join-Path $dir "ffmpeg_remux.log") `
          -ArgumentList "-hide_banner -y -i `"$mkv`" -c copy -movflags +faststart `"$(Join-Path $dir 'video_vm.mp4')`""
      }
      Get-ChildItem $dir -Filter "*vm*" | Select-Object Name, Length | Format-Table -AutoSize
      Write-Host "Video sustabdytas: $dir" -ForegroundColor Green
    }
    Remove-Item $currentFile -EA SilentlyContinue
  }
}
