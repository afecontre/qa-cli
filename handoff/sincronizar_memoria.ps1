# Copia la memoria local de Claude Code (perfil del usuario) al repo, para versionarla.
# Uso (desde la raíz del repo):  .\handoff\sincronizar_memoria.ps1   y luego commit.
# Es el inverso de restaurar_memoria.ps1.

$repo = (Resolve-Path "$PSScriptRoot\..").Path
$slug = ($repo -replace '^([A-Za-z]):', { $_.Groups[1].Value.ToLower() + '-' }) -replace '[\\/:]', '-'
$origen = Join-Path $env:USERPROFILE ".claude\projects\$slug\memory"

if (-not (Test-Path $origen)) { Write-Host "No hay memoria local en $origen" -ForegroundColor Yellow; exit 1 }
Copy-Item "$origen\*.md" "$PSScriptRoot\memoria\" -Force
Write-Host "Memoria copiada al repo:" (Get-ChildItem "$PSScriptRoot\memoria" -Filter *.md).Count "archivos" -ForegroundColor Green
Write-Host "Revisa que no haya secretos y haz commit." -ForegroundColor Cyan
