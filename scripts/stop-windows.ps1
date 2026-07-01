$ErrorActionPreference = "SilentlyContinue"
$Port = if ($env:PORT) { [int]$env:PORT } else { 9091 }
$pids = Get-NetTCPConnection -LocalPort $Port -State Listen | Select-Object -ExpandProperty OwningProcess | Sort-Object -Unique
foreach ($pidValue in $pids) {
  Stop-Process -Id $pidValue -Force
  Write-Host "Stopped process $pidValue listening on port $Port"
}
if (-not $pids) {
  Write-Host "No process is listening on port $Port"
}
