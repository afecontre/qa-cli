# -*- coding: utf-8 -*-
"""crear_tcs_desde_descripcion.py
Lee la descripcion (Gherkin) de cada Flujo Critico y crea un
'Caso de prueba' hijo por cada Scenario encontrado en esa descripcion.

Los TCs originales de las HU/HT no se tocan.
Uso: py crear_tcs_desde_descripcion.py [--borrar-previos]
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

# IDs de los 22 TCs genéricos creados antes (para borrarlos si se pide)
TCS_PREVIOS = list(range(1233706, 1233728))

# Todos los flujos críticos: 10 originales + 11 nuevos + 6 MOD3/MOD4
FLUJOS = [
    # Seguimiento Facturas / FEV/RIPS / Pagos (originales)
    1233098, 1233099, 1233100, 1233394, 1233400,
    1233404, 1233409, 1233411, 1233413, 1233358,
    # EPS MOD2 / Contratación ARL / Contratación EPS (nuevos sprint anterior)
    1233682, 1233683, 1233684, 1233685, 1233686,
    1233687, 1233688, 1233689, 1233690, 1233691, 1233692,
    # MOD 3 Seguimiento Facturas — 4 nuevos flujos
    1233776, 1233777, 1233778, 1233779,
    # MOD 4 Seguimiento Pagos — 2 nuevos flujos
    1233780, 1233781,
]

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def get_wi_con_rel(wid):
    r = requests.get(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?$expand=relations&api-version=7.1",
        headers=h_json(), timeout=15
    )
    return r.json() if r.status_code == 200 else None

def get_wi(wid):
    r = requests.get(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
        headers=h_json(), timeout=15
    )
    return r.json() if r.status_code == 200 else None

def borrar_wi(wid):
    r = requests.delete(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?destroy=false&api-version=7.1",
        headers=h_json(), timeout=15
    )
    return r.status_code == 200

def html_a_texto(html):
    """Convierte HTML de ADO a texto plano preservando saltos de linea."""
    if not html:
        return ""
    t = html
    t = re.sub(r'<br\s*/?>', '\n', t, flags=re.I)
    t = re.sub(r'</?(div|p)[^>]*>', '\n', t, flags=re.I)
    t = re.sub(r'<[^>]+>', '', t)
    t = t.replace('\xa0', ' ').replace('&nbsp;', ' ')
    t = t.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
    # Normalizar: múltiples espacios al inicio → conservar solo leading spaces reales
    lineas = []
    for linea in t.split('\n'):
        # ADO usa &nbsp; para indentación; ya los convertimos a espacio normal
        lineas.append(linea.rstrip())
    return '\n'.join(lineas).strip()

def gherkin_a_html(texto):
    """Convierte texto Gherkin a HTML que ADO muestra con indentacion correcta."""
    if not texto:
        return ""
    html = []
    for linea in texto.split("\n"):
        esc = linea.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        leading = len(linea) - len(linea.lstrip())
        if leading > 0:
            esc = "&nbsp;" * leading + esc.lstrip()
        html.append(f"<div>{esc}</div>" if esc.strip() else "<div>&nbsp;</div>")
    return "".join(html)

def extraer_scenarios(texto):
    """
    Dado el texto de la descripcion, extrae pares (titulo_scenario, bloque_gherkin).
    El bloque incluye la linea Feature: y solo ese Scenario.
    """
    # Quitar linea de "Validado por los Casos..." que a veces cierra la descripcion
    texto = re.sub(r'\nValidado por los Casos.*', '', texto, flags=re.I)

    # Encontrar la linea Feature:
    m_feature = re.search(r'(Feature:[^\n]+)', texto)
    feature_line = m_feature.group(1).strip() if m_feature else "Feature: Flujo Critico"

    # Dividir por Scenario:
    partes = re.split(r'\n(?=\s*Scenario\s*:)', texto)
    scenarios = []
    for parte in partes:
        m = re.match(r'\s*(Scenario\s*:[^\n]+)', parte)
        if not m:
            continue
        titulo_scenario = m.group(1).strip()          # "Scenario: ..."
        nombre_tc       = re.sub(r'^Scenario\s*:\s*', '', titulo_scenario).strip()

        # Recoger los steps (Given/When/Then/And/But)
        steps = []
        for linea in parte.split('\n'):
            stripped = linea.strip()
            if re.match(r'^(Given|When|Then|And|But)\b', stripped, re.I):
                steps.append('    ' + stripped)

        if not steps:
            continue

        bloque = feature_line + '\n\n' + titulo_scenario + '\n' + '\n'.join(steps)
        scenarios.append((nombre_tc, bloque))

    return scenarios

def crear_tc_hijo(flujo_id, flujo_area, flujo_iter, titulo, gherkin_texto):
    ops = [
        {"op": "add", "path": "/fields/System.Title",        "value": titulo},
        {"op": "add", "path": "/fields/System.Description",  "value": gherkin_a_html(gherkin_texto)},
        {"op": "add", "path": "/fields/System.AreaPath",     "value": flujo_area},
        {"op": "add", "path": "/fields/System.IterationPath","value": flujo_iter},
        {"op": "add", "path": "/fields/System.AssignedTo",   "value": EMAIL},
        {"op": "add", "path": f"/fields/{CAMPO_TIPO_EJECUCION}", "value": "Manual"},
        {"op": "add", "path": f"/fields/{CAMPO_FASE}",           "value": "Construcción"},
        {"op": "add", "path": f"/fields/{CAMPO_NIVEL_PRUEBA}",   "value": "E2E"},
        {"op": "add", "path": f"/fields/{CAMPO_PRIORIDAD}",      "value": "1"},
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
    return None, r.text[:250]

# ─────────────────────────────────────────────────────────
borrar_previos = "--borrar-previos" in sys.argv

if borrar_previos:
    print(f"\nBorrando {len(TCS_PREVIOS)} TCs genericos anteriores...")
    ok_b = sum(1 for wid in TCS_PREVIOS if borrar_wi(wid))
    print(f"  Eliminados: {ok_b}/{len(TCS_PREVIOS)}\n")

print(f"{'='*65}")
print("CREAR TCs HIJOS DESDE DESCRIPCION DE FLUJOS CRÍTICOS")
print(f"{'='*65}\n")

total = 0
for flujo_id in FLUJOS:
    wi = get_wi(flujo_id)
    if not wi:
        print(f"[SKIP] #{flujo_id} no encontrado")
        continue

    flds  = wi["fields"]
    titulo_flujo = flds.get("System.Title", "")
    area  = flds.get("System.AreaPath", "")
    itera = flds.get("System.IterationPath", "")
    desc_html    = flds.get("System.Description", "")

    # Saltar si ya tiene hijos (Caso de prueba creados en ejecución anterior)
    wi_rels = get_wi_con_rel(flujo_id)
    hijos = [r for r in (wi_rels or {}).get("relations", [])
             if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    if hijos:
        print(f"\nFlujo #{flujo_id}: {flds.get('System.Title','')[:50]}")
        print(f"  [SKIP] Ya tiene {len(hijos)} hijo(s)")
        continue

    texto = html_a_texto(desc_html)
    scenarios = extraer_scenarios(texto)

    print(f"\nFlujo #{flujo_id}: {titulo_flujo[:55]}")
    if not scenarios:
        print(f"  [WARN] No se encontraron Scenarios en la descripcion")
        continue

    for nombre_tc, bloque in scenarios:
        nuevo_id, err = crear_tc_hijo(flujo_id, area, itera, nombre_tc, bloque)
        if nuevo_id:
            print(f"  [OK] #{nuevo_id}: {nombre_tc[:60]}")
            total += 1
        else:
            print(f"  [ERROR] {nombre_tc[:55]}: {err}")

print(f"\n{'='*65}")
print(f"Total TCs hijos creados desde descripcion: {total}")
print(f"Uso: py crear_tcs_desde_descripcion.py --borrar-previos")
print(f"     (agrega --borrar-previos para eliminar los 22 TCs genéricos)")
