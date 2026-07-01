$ErrorActionPreference = "Stop"
$Port = if ($env:PORT) { [int]$env:PORT } else { 9091 }
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Split-Path -Parent $Here
$Addon = Join-Path $Root "claude_ios_session_expirer.py"
$Venv = Join-Path $Root ".venv"

function Get-LanIp {
  $ips = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object {
      $_.IPAddress -notlike '127.*' -and
      $_.IPAddress -notlike '169.254.*' -and
      $_.InterfaceAlias -notlike '*WSL*' -and
      ($_.IPAddress -like '192.168.*' -or $_.IPAddress -like '10.*' -or $_.IPAddress -like '172.*')
    } |
    Sort-Object { if ($_.IPAddress -like '192.168.*') { 0 } elseif ($_.IPAddress -like '10.*') { 1 } else { 2 } }
  if (-not $ips) { return "<your-computer-lan-ip>" }
  return $ips[0].IPAddress
}

if (-not (Test-Path $Venv)) {
  Write-Host "Creating Python virtual environment..."
  python -m venv $Venv
}

$Python = Join-Path $Venv "Scripts\python.exe"
$MitmDump = Join-Path $Venv "Scripts\mitmdump.exe"

if (-not (Test-Path $MitmDump)) {
  Write-Host "Installing mitmproxy. This can take a few minutes on first run..."
  & $Python -m pip install --upgrade pip
  & $Python -m pip install "mitmproxy==11.0.2"
}

$ip = Get-LanIp
Write-Host ""
Write-Host "Claude iOS Session Expirer is running in aggressive mode."
Write-Host "Set iPhone Wi-Fi HTTP Proxy to Manual:"
Write-Host "  Server: $ip"
Write-Host "  Port:   $Port"
Write-Host "Certificate URL on iPhone Safari: http://mitm.it"
Write-Host "Expected success log: SESSION_EXPIRED ... -> 401"
Write-Host "Stop with Ctrl+C, then turn off the iPhone proxy and remove the mitmproxy certificate."
Write-Host ""

& $MitmDump --listen-host 0.0.0.0 --listen-port $Port -s $Addon
