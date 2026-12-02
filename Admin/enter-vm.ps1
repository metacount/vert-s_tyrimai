# enter-vm.ps1
# Tik prisijungia prie VM nuotolinės PowerShell konsolės (WinRM). Nieko neįkelia ir nepaleidžia.
# Išeiti iš VM konsolės: exit
#
#   .\enter-vm.ps1
#   .\enter-vm.ps1 -ComputerName 10.0.0.50 -UserName admin
#
# Vieną kartą VM'e (kaip administratorius):   Enable-PSRemoting -Force
# Jei VM ne domene, vieną kartą savo kompiuteryje (kaip administratorius):
#   Set-Item WSMan:\localhost\Client\TrustedHosts -Value "maia-vm-2001" -Concatenate -Force

param(
  [string]$ComputerName = "172.16.43.175",
  [string]$UserName,
  [switch]$UseSSL               # WinRM per HTTPS (5986)
)

$msg = "VM $ComputerName prisijungimas"
$cred = if ($UserName) { Get-Credential -UserName $UserName -Message $msg } else { Get-Credential -Message $msg }

$opts = @{ ComputerName = $ComputerName; Credential = $cred }
if ($UseSSL) { $opts.UseSSL = $true; $opts.SessionOption = New-PSSessionOption -SkipCACheck -SkipCNCheck }

Enter-PSSession @opts
