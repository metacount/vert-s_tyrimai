# connect-vm.ps1
# Prisijungia prie VM per WinRM (PowerShell Remoting), įkelia skriptą, paleidžia jį
# ir parsisiunčia rezultatą atgal. Principas kaip Ansible: prisijungti -> nukopijuoti -> įvykdyti.
#
# Pavyzdžiai (paleisti savo kompiuteryje):
#   .\connect-vm.ps1                                     # vm-inventory.ps1 -> maia-vm-2001
#   .\connect-vm.ps1 -ComputerName 10.0.0.50 -UserName admin
#   .\connect-vm.ps1 -Script .\kitas.ps1 -Fetch C:\Temp\kitas.txt
#   .\connect-vm.ps1 -Interactive                        # tiesiog nuotolinė konsolė
#
# Vieną kartą VM'e (kaip administratorius):   Enable-PSRemoting -Force
# Jei VM ne domene, vieną kartą savo kompiuteryje (kaip administratorius):
#   Set-Item WSMan:\localhost\Client\TrustedHosts -Value "maia-vm-2001" -Concatenate -Force

param(
  [string]$ComputerName = "maia-vm-2001",
  [string]$UserName,
  [string]$Script = (Join-Path $PSScriptRoot "vm-inventory.ps1"),
  [string]$Fetch = "C:\Temp\vm-inventory.txt",   # tuščias "" = nieko nesiųsti atgal
  [switch]$UseSSL,                               # WinRM per HTTPS (5986)
  [switch]$Interactive
)
$ErrorActionPreference = "Stop"

$msg = "VM $ComputerName prisijungimas"
$cred = if ($UserName) { Get-Credential -UserName $UserName -Message $msg } else { Get-Credential -Message $msg }

$opts = @{ ComputerName = $ComputerName; Credential = $cred }
if ($UseSSL) { $opts.UseSSL = $true; $opts.SessionOption = New-PSSessionOption -SkipCACheck -SkipCNCheck }

if ($Interactive) { Enter-PSSession @opts; return }

try { $s = New-PSSession @opts }
catch {
  Write-Host "Nepavyko prisijungti prie ${ComputerName}: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Patikrink:"
  Write-Host "  - Test-NetConnection $ComputerName -Port 5985   (5986 su -UseSSL)"
  Write-Host "  - VM'e paleista: Enable-PSRemoting -Force"
  Write-Host "  - jei VM ne domene: TrustedHosts (žr. skripto viršų)"
  exit 1
}

try {
  $remoteDir = "C:\Temp\admin"
  $remoteScript = Join-Path $remoteDir (Split-Path $Script -Leaf)

  Invoke-Command -Session $s { param($d) New-Item -ItemType Directory -Force $d | Out-Null } -ArgumentList $remoteDir
  Copy-Item $Script -Destination $remoteScript -ToSession $s
  Write-Host "Įkelta: $remoteScript. Paleidžiu..." -ForegroundColor Cyan

  Invoke-Command -Session $s {
    param($p)
    try { Set-ExecutionPolicy -Scope Process Bypass -Force } catch {}
    & $p
  } -ArgumentList $remoteScript

  if ($Fetch) {
    if (Invoke-Command -Session $s { param($f) Test-Path $f } -ArgumentList $Fetch) {
      $localDir = Join-Path $PSScriptRoot "out"
      New-Item -ItemType Directory -Force $localDir | Out-Null
      $local = Join-Path $localDir "$ComputerName-$(Split-Path $Fetch -Leaf)"
      Copy-Item $Fetch -Destination $local -FromSession $s
      Write-Host "Rezultatas: $local" -ForegroundColor Green
      notepad $local
    } else {
      Write-Host "Rezultato failo $Fetch VM'e nėra." -ForegroundColor Yellow
    }
  }
}
finally { Remove-PSSession $s }
