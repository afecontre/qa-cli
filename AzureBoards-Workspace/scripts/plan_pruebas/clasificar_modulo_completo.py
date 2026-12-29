# -*- coding: utf-8 -*-
"""clasificar_modulo_completo.py - Clasifica TODOS los Casos de prueba de un
modulo (usando el inventario ya generado) por su combinacion real de
Nivel de Prueba + Tipo de Ejecucion, agrupando dinamicamente (no hardcoded).
Genera el JSON de 'filas' listo para plan_pruebas_generador.py.

Uso: py clasificar_modulo_completo.py <ID_proyecto>
"""
import requests, base64, os, sys, json
from collections import defaultdict
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

CAMPO_TIPO_EJECUCION = "Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390"
CAMPO_NIVEL_PRUEBA = "Custom.Niveldeprueba"

MAPEO_NIVEL_A_COLUMNA = {
    "Unitarias": "Unitarias", "Análisis estático": "Análisis estático",
    "Integración": "Integración", "Revisión par": "Revisión par",
    "P. Humo": "P. Humo", "Funcional": "Funcional", "Seguridad": "Seguridad",
    "Rendimiento": "Rendimiento", "Regresión": "Regresión",
    "P. Aceptación": "P. Aceptación", "Exploratorias": "Exploratorias",
}

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def obtener_varios_con_campos(ids, campos):
    if not ids:
        return []
    todos = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        url = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&fields={campos}&api-version=7.1"
        r = requests.get(url, headers=h(), timeout=30)
        if r.status_code == 200:
            todos.extend(r.json().get("value", []))
    return todos

def normalizar_ejecucion(valor):
    """La plantilla oficial solo tiene 2 casillas: Manual / Automatizada.
    ADO guarda 'Automatizado' (masculino) para la segunda. Valores ambiguos
    (Hibrido, sin clasificar, etc.) NO se fuerzan a ninguna casilla -
    quedan sin marcar y se explican en Actividades, para no mentir en la tabla."""
    if valor == "Manual":
        return "Manual"
    if valor in ("Automatizado", "Automatizada"):
        return "Automatizada"
    return None  # no marca ninguna casilla


def main():
    proyecto_id = sys.argv[1]
    inv_path = f"inventario_completo_{proyecto_id}.json"
    if not os.path.exists(inv_path):
        sys.exit(f"[ERROR] No existe {inv_path}. Corre antes ver_inventario_completo.py {proyecto_id}")

    with open(inv_path, encoding="utf-8") as f:
        inv = json.load(f)

    tc_ids = inv["ids_por_tipo"].get("Caso de prueba", []) + inv["ids_por_tipo"].get("Test Case", [])
    print(f"[INFO] Clasificando {len(tc_ids)} Casos de prueba...")

    campos = f"{CAMPO_NIVEL_PRUEBA},{CAMPO_TIPO_EJECUCION}"
    items = obtener_varios_con_campos(tc_ids, campos)

    grupos = defaultdict(list)
    for it in items:
        f_ = it["fields"]
        nivel = f_.get(CAMPO_NIVEL_PRUEBA, "(sin clasificar)")
        ejec = f_.get(CAMPO_TIPO_EJECUCION, "(sin clasificar)")
        grupos[(nivel, ejec)].append(it["id"])

    print(f"\n[INFO] {len(grupos)} combinaciones distintas encontradas:")
    filas = []
    for (nivel, ejec), ids in sorted(grupos.items(), key=lambda x: -len(x[1])):
        print(f"  {nivel:20} + {ejec:15} -> {len(ids)} TCs")
        columna = MAPEO_NIVEL_A_COLUMNA.get(nivel)
        ejec_norm = normalizar_ejecucion(ejec)
        actividades = (f"Clasificacion oficial ADO: Nivel de prueba={nivel}, "
                      f"Tipo de ejecucion={ejec}. ({len(ids)} Casos de prueba)")
        if ejec_norm is None:
            actividades += (" NOTA: el valor real de ADO no corresponde a ninguna "
                           "de las 2 casillas de la plantilla (Manual/Automatizada); "
                           "se deja sin marcar para no falsear el dato.")
        fila = {
            "tipo_prueba": [columna] if columna else ["Otro"],
            "tipo_ejecucion": ejec_norm or "",
            "id_hus": ", ".join(str(i) for i in sorted(ids)),
            "actividades": actividades,
            "roles": "",
        }
        if not columna:
            fila["otro_cual"] = nivel
        filas.append(fila)

    out = f"filas_estrategia_{proyecto_id}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(filas, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] Guardado en {out} ({len(filas)} filas, {len(tc_ids)} TCs totales)")

if __name__ == "__main__":
    main()