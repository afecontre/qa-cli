# -*- coding: utf-8 -*-
"""crear_tcs_hijos_flujos.py
Para cada Flujo Crítico:
  1. Lee los TCs relacionados desde ADO
  2. Selecciona los 2 más representativos (1 happy path + 1 caso de error)
  3. Crea nuevos 'Caso de prueba' hijos del flujo (los originales NO se tocan)

Uso: py crear_tcs_hijos_flujos.py
"""
import requests, base64, os, json, io, sys, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG   = CONFIG["organization"]
PROJ  = CONFIG["project"]
EMAIL = CONFIG["user_email"]
BASE  = f"https://dev.azure.com/{ORG}"
PAT   = os.environ.get("AZURE_DEVOPS_PAT", "")

CAMPO_TIPO_EJECUCION = "Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390"
CAMPO_FASE           = "Custom.Fase"
CAMPO_NIVEL_PRUEBA   = "Custom.Niveldeprueba"
CAMPO_PRIORIDAD      = "Custom.Prioridaddecaso"

FLUJOS_TCS = {
    1233682: [1035691, 1035835, 1035816, 1071141, 1063568],
    1233683: [1035824, 1063567, 1071139, 1071144, 1072079],
    1233684: [1113366, 1113370, 1113404, 1113704, 1113706],
    1233685: [1113393, 1113406, 1113662, 1113677],
    1233686: [1142309, 1142312, 1150318, 1142270],
    1233687: [1033298, 1033221, 1141990, 1141999, 1142020],
    1233688: [945580,  957518,  957519,  957522],
    1233689: [979240,  979194,  972284,  972305,  935368],
    1233690: [981732,  981738,  981741,  981760,  981762],
    1233691: [1032820, 1032823, 1005209, 1041518, 1005217],
    1233692: [1008145, 1008153, 1008161, 1008169],
}

# Palabras clave para clasificar TCs por tipo
HAPPY_KEYS  = ["exitosa", "exitoso", "éxito", "correcto", "válido", "válida",
               "correcta", "completo", "procesada", "procesado", "radicad",
               "generado", "registrado", "creado", "creación exitosa"]
ERROR_KEYS  = ["error", "fallo", "fallido", "fallida", "rechazo", "rechazado",
               "rechazada", "sin radicación", "sin radicacion", "duplicado",
               "inválido", "inválida", "incompleto", "incompleta", "no existe",
               "ausencia", "no encontrad", "dead letter", "reproceso"]

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def get_wi(wid):
    r = requests.get(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
        headers=h_json(), timeout=15
    )
    return r.json() if r.status_code == 200 else None

def score_tc(titulo):
    t = titulo.lower()
    happy = sum(1 for k in HAPPY_KEYS if k in t)
    error = sum(1 for k in ERROR_KEYS if k in t)
    return happy, error

def seleccionar_tcs(tc_data_list):
    """Devuelve lista de hasta 2 TCs: el mejor happy-path y el mejor de error."""
    happy_candidatos = sorted(
        [tc for tc in tc_data_list if score_tc(tc["titulo"])[0] > 0],
        key=lambda x: score_tc(x["titulo"])[0], reverse=True
    )
    error_candidatos = sorted(
        [tc for tc in tc_data_list if score_tc(tc["titulo"])[1] > 0],
        key=lambda x: score_tc(x["titulo"])[1], reverse=True
    )

    seleccion = []
    if happy_candidatos:
        seleccion.append(("happy", happy_candidatos[0]))
    if error_candidatos:
        mejor_error = error_candidatos[0]
        if not seleccion or mejor_error["id"] != seleccion[0][1]["id"]:
            seleccion.append(("error", mejor_error))

    # Si no hay clasificados claros, toma los 2 primeros de la lista
    if not seleccion:
        seleccion = [("generic", tc) for tc in tc_data_list[:2]]
    elif len(seleccion) == 1:
        # Agrega el primer TC que no sea el ya seleccionado
        ya = seleccion[0][1]["id"]
        resto = [tc for tc in tc_data_list if tc["id"] != ya]
        if resto:
            seleccion.append(("generic", resto[0]))

    return seleccion[:2]

def crear_tc_hijo(flujo_id, flujo_area, flujo_iter, tc_origen):
    desc = tc_origen.get("desc", "")
    tipo_ej = tc_origen.get("tipo_ejecucion", "Manual")
    fase    = tc_origen.get("fase", "Construcción")
    nivel   = tc_origen.get("nivel", "Integración")
    prio    = tc_origen.get("prioridad", "2")

    ops = [
        {"op": "add", "path": "/fields/System.Title",      "value": tc_origen["titulo"]},
        {"op": "add", "path": "/fields/System.Description", "value": desc},
        {"op": "add", "path": "/fields/System.AreaPath",    "value": flujo_area},
        {"op": "add", "path": "/fields/System.IterationPath","value": flujo_iter},
        {"op": "add", "path": "/fields/System.AssignedTo",  "value": EMAIL},
        {"op": "add", "path": f"/fields/{CAMPO_TIPO_EJECUCION}", "value": tipo_ej},
        {"op": "add", "path": f"/fields/{CAMPO_FASE}",       "value": fase},
        {"op": "add", "path": f"/fields/{CAMPO_NIVEL_PRUEBA}","value": nivel},
        {"op": "add", "path": f"/fields/{CAMPO_PRIORIDAD}",  "value": prio},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/{PROJ}/_apis/wit/workItems/{flujo_id}",
        }},
    ]
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/workitems/$Caso%20de%20prueba?api-version=7.1",
        headers=h_patch(), json=ops, timeout=20
    )
    if r.status_code in (200, 201):
        return r.json().get("id"), None
    return None, r.text[:200]

# ─────────────────────────────────────────────
print(f"\n{'='*65}")
print("CREAR TCs HIJOS EN FLUJOS CRÍTICOS (2 por flujo)")
print(f"{'='*65}\n")

total_creados = 0

for flujo_id, tc_ids in FLUJOS_TCS.items():
    flujo_wi = get_wi(flujo_id)
    if not flujo_wi:
        print(f"[SKIP] Flujo #{flujo_id} no encontrado")
        continue

    flds      = flujo_wi["fields"]
    flujo_titulo = flds.get("System.Title", "")
    flujo_area   = flds.get("System.AreaPath", "")
    flujo_iter   = flds.get("System.IterationPath", "")

    print(f"\nFlujo #{flujo_id}: {flujo_titulo[:55]}")

    # Leer todos los TCs candidatos
    tc_data_list = []
    for tc_id in tc_ids:
        wi = get_wi(tc_id)
        if not wi:
            continue
        wf = wi["fields"]
        tc_data_list.append({
            "id":            tc_id,
            "titulo":        wf.get("System.Title", ""),
            "desc":          wf.get("System.Description", ""),
            "tipo_ejecucion":wf.get(CAMPO_TIPO_EJECUCION, "Manual"),
            "fase":          wf.get(CAMPO_FASE, "Construcción"),
            "nivel":         wf.get(CAMPO_NIVEL_PRUEBA, "Integración"),
            "prioridad":     wf.get(CAMPO_PRIORIDAD, "2"),
        })

    if not tc_data_list:
        print(f"  [SKIP] Sin TCs legibles")
        continue

    seleccion = seleccionar_tcs(tc_data_list)

    for tipo_sel, tc in seleccion:
        etiqueta = "✓ happy" if tipo_sel == "happy" else ("✗ error" if tipo_sel == "error" else "  genérico")
        nuevo_id, err = crear_tc_hijo(flujo_id, flujo_area, flujo_iter, tc)
        if nuevo_id:
            print(f"  [{etiqueta}] #{nuevo_id} ← origen #{tc['id']}: {tc['titulo'][:50]}")
            total_creados += 1
        else:
            print(f"  [ERROR] origen #{tc['id']}: {err}")

print(f"\n{'='*65}")
print(f"Total TCs hijos creados: {total_creados} en {len(FLUJOS_TCS)} flujos")
print(f"Los TCs originales siguen intactos bajo sus HU/HT.")
