# 03_empaquetar.ps1 - Comprime la carpeta output\ en un ZIP para enviarlo a QA.
# El ZIP lleva logs del pod, JSON y Excel de las pruebas. No incluye tokens ni apikeys (los scripts no los guardan).
#   .\03_empaquetar.ps1
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$out  = Join-Path $aqui "output"
if (-not (Test-Path $out)) { Write-Host "[X] No existe la carpeta output\. Corre primero 01_ o 02_." -ForegroundColor Red; return }
$zip = Join-Path $aqui ("resultados_rda_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".zip")
Compress-Archive -Path (Join-Path $out "*") -DestinationPath $zip -Force
Write-Host "[OK] Listo: $zip" -ForegroundColor Green
Get-ChildItem $out -Recurse -File | Select-Object @{n="Archivo";e={$_.FullName.Substring($out.Length+1)}}, Length | Format-Table -AutoSize
