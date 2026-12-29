# Restaura la memoria de Claude Code en un equipo nuevo.
# Uso (desde la raíz del repo):  .\handoff\restaurar_memoria.ps1
# Copia handoff\memoria\*.md a la carpeta de memoria que Claude Code usa para ESTE repo.

$repo = (Resolve-Path "$PSScriptRoot\..").Path
# Claude Code nombra la carpeta del proyecto con la ruta del repo: "C:\Sura\X" -> "c--Sura-X"
$slug = ($repo -replace '^([A-Za-z]):', { $_.Groups[1].Value.ToLower() + '-' }) -replace '[\\/:]', '-'
$destino = Join-Path $env:USERPROFILE ".claude\projects\$slug\memory"

New-Item -ItemType Directory -Force $destino | Out-Null
Copy-Item "$PSScriptRoot\memoria\*.md" $destino -Force
Write-Host "Memoria restaurada en: $destino" -ForegroundColor Green
Write-Host "Archivos:" (Get-ChildItem $destino -Filter *.md).Count
