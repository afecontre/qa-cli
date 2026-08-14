Write-Host "=== Organizando scripts de hoy (facturas/ariba/backoff) ===" -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path "scripts\setup_catalogo" | Out-Null

# Scripts de un solo uso que ya cumplieron su proposito (modificaron
# tcs_catalog.json y no se vuelven a necesitar salvo para auditoria/revertir)
$unicosUso = @(
    "agregar_tc_facturas.py",
    "corregir_tc_facturas.py",
    "mejorar_validacion_facturas.py",
    "agregar_tc_ariba.py",
    "agregar_tcs_refund_reiteracion.py",
    "actualizar_espera_backoff.py",
    "actualizar_backoff_polling.py",
    "actualizar_backoff_contratos.py",
    "aplicar_patch_content_type.py",
    "aplicar_patch_e2e.py",
    "agregar_tcs_e2e_catalogo.py",
    "reforzar_tc_dos_nits.py"
)

foreach ($f in $unicosUso) {
    if (Test-Path $f) {
        Move-Item $f "scripts\setup_catalogo\" -Force
        Write-Host "  -> scripts\setup_catalogo\: $f"
    }
}

# Los .bak_* del catalogo tambien se archivan (ya cumplieron su rol de respaldo)
New-Item -ItemType Directory -Force -Path "scripts\setup_catalogo\backups_catalogo" | Out-Null
Get-ChildItem "tcs_catalog.json.bak_*" -ErrorAction SilentlyContinue | ForEach-Object {
    Move-Item $_.FullName "scripts\setup_catalogo\backups_catalogo\" -Force
    Write-Host "  -> backups_catalogo\: $($_.Name)"
}

Write-Host "`n=== Raiz final (entrypoints vivos) ===" -ForegroundColor Green
Get-ChildItem *.py | Select-Object -ExpandProperty Name

Write-Host "`nListo. Revisa con 'git status' antes de commitear." -ForegroundColor Cyan