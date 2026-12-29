# 00_preparar.ps1 - Deja listo el equipo para correr las pruebas RDA. EJECUTAR CON PUNTO INICIAL:
#     . .\00_preparar.ps1
# (el punto hace que GCP_TOKEN quede en esta misma ventana de PowerShell)
# No imprime ni guarda el token. No cambia nada en GCP: solo lee.

$Proyecto = "gcp-relevant-ws1-interoper-qa"
$Cluster  = "gke-interoperabilidad-qa"
$Region   = "us-east1"

# 1) PATH al dia (Machine + User) por si se instalo algo con la ventana abierta
$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")

function Falta($msg) { Write-Host "[X] $msg" -ForegroundColor Red }
function Ok($msg)    { Write-Host "[OK] $msg" -ForegroundColor Green }

# 2) Python y librerias
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) { Falta "No se encontro Python 3. Instalar Python 3.10+ y reabrir la ventana."; return }
Ok ("Python: " + (& $py.Source --version))
& $py.Source -m pip install --user --quiet requests openpyxl
if ($LASTEXITCODE -ne 0) { Falta "No se pudieron instalar requests/openpyxl (pip)."; return }
Ok "Librerias requests y openpyxl"

# 3) gcloud (SDK) y sesion
$gcloud = Get-Command gcloud -ErrorAction SilentlyContinue
if (-not $gcloud) {
    $cand = Join-Path $env:LOCALAPPDATA "Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    if (Test-Path $cand) { $gcloud = Get-Command $cand }
}
if (-not $gcloud) { Falta "No se encontro gcloud (Google Cloud SDK)."; return }
$cuenta = (& $gcloud.Source config get-value account 2>$null)
if (-not $cuenta -or $cuenta -match "unset") { Falta "No hay sesion de gcloud. Ejecutar:  gcloud auth login   y volver a correr este script."; return }
Ok ("gcloud con la cuenta: " + $cuenta)

# 4) Token (solo en esta ventana)
$tok = (& $gcloud.Source auth print-access-token 2>$null)
if (-not $tok) { Falta "No se pudo generar el token. Ejecutar:  gcloud auth login"; return }
$env:GCP_TOKEN = $tok.Trim()
Ok "GCP_TOKEN cargado en esta ventana (dura ~1 hora; si vence, repetir este paso)"

# 5) kubectl: credenciales del cluster y verificacion
& $gcloud.Source container clusters get-credentials $Cluster --region $Region --project $Proyecto 2>$null | Out-Null
$kc = Get-Command kubectl -ErrorAction SilentlyContinue
if (-not $kc) { Falta "No se encontro kubectl."; return }
$rep = (& $kc.Source get deployment rda-medications-ms -n interoperabilidad -o jsonpath="{.status.readyReplicas}" 2>$null)
if (-not $rep) { Falta "kubectl no puede leer el deployment rda-medications-ms (revisar VPN/permisos del namespace interoperabilidad)."; return }
Ok ("Deployment rda-medications-ms: $rep pod(s) listos")
if ([int]$rep -gt 1) { Write-Host "[!] Hay $rep pods: el mensaje lo puede procesar cualquiera. Ver LEEME, seccion 'Varios pods'." -ForegroundColor Yellow }
$img = (& $kc.Source get deployment rda-medications-ms -n interoperabilidad -o jsonpath="{.spec.template.spec.containers[*].image}" 2>$null)
Write-Host ("Imagen desplegada: " + $img)

Write-Host "`nListo. Siguiente:  py 01_flujo_completo.py" -ForegroundColor Cyan
