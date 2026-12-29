Write-Host "=== Organizando scripts del Plan de Pruebas ===" -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path "scripts\plan_pruebas" | Out-Null
New-Item -ItemType Directory -Force -Path "scripts\setup_catalogo" | Out-Null

# Herramientas REUTILIZABLES del pipeline (se corren 4 veces mas, para
# los otros modulos: ARL MOD1, EPS MOD1, EPS MOD2, MOD4)
$pipeline = @(
    "ver_inventario_completo.py",
    "clasificar_modulo_completo.py",
    "crear_plan_pruebas.py",
    "actualizar_plan_pruebas_completo.py",
    "finalizar_descripcion_modulo.py",
    "plan_pruebas_generador.py"
)
foreach ($f in $pipeline) {
    if (Test-Path $f) {
        Move-Item $f "scripts\plan_pruebas\" -Force
        Write-Host "  movido a scripts\plan_pruebas\: $f"
    }
}

# Scripts de diagnostico ya cumplidos (nos dieron los field ref names,
# que ya quedaron hardcodeados en crear_plan_pruebas.py)
$diagnostico = @(
    "ver_campos_completos.py", "ver_html_crudo.py", "ver_picklist.py",
    "ver_valores_permitidos.py", "ver_gherkin.py", "ver_sprints_y_jerarquia.py",
    "ver_clasificacion_tcs.py", "corregir_titulo_plan.py"
)
foreach ($f in $diagnostico) {
    if (Test-Path $f) {
        Move-Item $f "scripts\setup_catalogo\" -Force
        Write-Host "  movido a scripts\setup_catalogo\: $f"
    }
}

# Archivos sueltos de depuracion, ya resueltos
foreach ($f in @("error_creacion.json", "salida_error.txt")) {
    if (Test-Path $f) {
        Remove-Item $f -Force
        Write-Host "  borrado (ya resuelto): $f"
    }
}

Write-Host "`n=== NOTA IMPORTANTE ===" -ForegroundColor Yellow
Write-Host "Los scripts del pipeline quedaron en scripts\plan_pruebas\."
Write-Host "Sigue corriendo los comandos parado en la RAIZ del workspace, asi:"
Write-Host "  python scripts\plan_pruebas\ver_inventario_completo.py <ID>"
Write-Host "  python scripts\plan_pruebas\clasificar_modulo_completo.py <ID>"
Write-Host "  python scripts\plan_pruebas\crear_plan_pruebas.py"
Write-Host "  python scripts\plan_pruebas\actualizar_plan_pruebas_completo.py <ID_plan> <ID_proyecto>"
Write-Host "  python scripts\plan_pruebas\finalizar_descripcion_modulo.py <ID_plan> <ID_proyecto> `"<nombre>`""
Write-Host "`nLos JSON/HTML generados (inventario_completo_*, filas_estrategia_*,"
Write-Host "campos_completos_*, descripcion_final_*, preview_*) se dejan en la raiz"
Write-Host "por ahora - se archivan al final, cuando los 6 modulos esten listos."

Write-Host "`n=== Raiz final (.py) ===" -ForegroundColor Green
Get-ChildItem *.py | Select-Object -ExpandProperty Name