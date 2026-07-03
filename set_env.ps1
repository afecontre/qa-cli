# set_env.ps1 - credenciales QA SIIFA (NO subir a git: agregar a .gitignore)
$env:RABBIT_PASS  = '19''9XBpy/m££'
$env:SIIFA_APIKEY = '5m75P9NKPep0Fl8xFcprhQAH53fCE3T3MxeukseAUpNpSLTR'
$env:BD_PASS      = 'RHyn,Ho(_$P{G0Eq'
Write-Host "Credenciales cargadas:" -ForegroundColor Green
Write-Host ("  RABBIT_PASS  len=" + $env:RABBIT_PASS.Length + "  (esperado: 12)")
Write-Host ("  SIIFA_APIKEY len=" + $env:SIIFA_APIKEY.Length + "  (esperado: 48)")
Write-Host ("  BD_PASS      len=" + $env:BD_PASS.Length + "  (esperado: 16)")
