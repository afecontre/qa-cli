# -*- coding: utf-8 -*-
"""
compliance_estructura.py — Crea la jerarquía requerida por el lineamiento de Excelencia Técnica.

Cambios (todos ADITIVOS — no se renombra ni elimina nada):
  1. [1096652] Entregables transversales  → Sprint 1 Q3 2026 + APM 1270
  2. [1096655] Flujos Críticos de Negocio → lo hace hijo de [1096652]
  3. Nueva Feature "Planes de Prueba"     → hijo de [1096652]
  4. Nueva Feature "Regresiones"          → hijo de [1096652]
  5. Nueva Historia "Sprint 1 - Q3 - 2026" → hijo de la Feature "Planes de Prueba"
     (Plan unificado del sprint activo — tipo Plan de pruebas)

Lo que NO hace este script (requiere acción manual o evidencia física):
  - No ejecuta ni cierra Regresiones
  - No adjunta evidencias (screenshots/videos)
  - No renombra items existentes

Uso:
    . .\\set_env.ps1
    py compliance_estructura.py [--dry-run]
"""
import argparse, os, requests, base64

BASE    = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"
API     = "7.1"
AREA    = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
SPRINT  = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"
APM     = 1270.0

ID_ENTREGABLES    = 1096652   # Épica "Entregables transversales"
ID_FLUJOS_CRITICOS = 1096655  # Épica "Flujos Críticos de Negocio" (sin SIIFA)

_PLAN_DESC = (
    "<p><strong>ALCANCE</strong>: Plan de pruebas unificado para el Sprint 1 Q3 2026. "
    "Cubre los módulos: EPS MOD 1 (Contratación), EPS MOD 2 (FEV/RIPS), "
    "EPS MOD 3 (Seguimiento a Facturas), EPS MOD 4 (Seguimiento a Pagos), "
    "ARL MOD 1 (Contratación), ARL MOD 2 (FEV/RIPS).</p>"
    "<p><strong>HISTORIAS PROBADAS</strong>: Ver links adjuntos en este item.</p>"
    "<p><strong>TIPOS DE PRUEBA</strong>: Estáticas, Integración, Regresión, E2E.</p>"
)
_PLAN_ACC = (
    "<div>Este Plan de Pruebas del sprint debe:<br><ol>"
    "<li>Estar asociado al Sprint 1 Q3 2026.</li>"
    "<li>Tener enlazadas todas las Historias probadas en el sprint (#ID).</li>"
    "<li>Incluir la matriz de tipos de prueba por historia.</li>"
    "<li>Contar con al menos 1 Regresión vinculada y ejecutada.</li>"
    "</ol></div>"
)

def _tok(pat): return base64.b64encode(f":{pat}".encode()).decode()
def _h(pat, patch=False):
    return {"Authorization": f"Basic {_tok(pat)}",
            "Content-Type": "application/json-patch+json" if patch else "application/json"}

def get_wi(pat, wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}",
                     headers=_h(pat), timeout=15)
    return r.json() if r.status_code == 200 else None

def patch_wi(pat, wid, ops):
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}",
                       headers=_h(pat, True), json=ops, timeout=20)
    return r.status_code in (200, 201), r.text[:250]

def create_wi(pat, tipo, ops):
    """tipo: 'Feature', 'Historia', 'Épica'"""
    from urllib.parse import quote
    r = requests.post(f"{BASE}/_apis/wit/workitems/${quote(tipo)}?api-version={API}",
                      headers=_h(pat, True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        return r.json().get("id"), ""
    return None, r.text[:300]

def ya_tiene_hijo(wi, hijo_id):
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
            if str(hijo_id) in rel.get("url", ""):
                return True
    return False

def ya_tiene_padre(wi):
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            return True
    return False

def _rel_padre(pat, padre_id):
    """Operación JSON Patch para agregar como hijo de padre_id."""
    return {"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"{BASE}/_apis/wit/workItems/{padre_id}",
    }}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    dry = args.dry_run

    pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
    if not pat:
        raise SystemExit("ERROR: . .\\set_env.ps1 primero")

    print(f"\n{'[DRY-RUN] ' if dry else ''}Compliance Excelencia Técnica — Estructura\n")

    # ── 1. Actualizar [1096652] Entregables transversales ────────────
    print("=" * 65)
    print(f"1. Actualizar [1096652] Entregables transversales")
    print("=" * 65)
    wi_et = get_wi(pat, ID_ENTREGABLES)
    if not wi_et:
        print("  ERROR al leer [1096652]"); return

    iter_actual = wi_et["fields"].get("System.IterationPath", "")
    apm_actual  = wi_et["fields"].get("Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14")
    print(f"  Sprint actual : {iter_actual}")
    print(f"  APM actual    : {apm_actual}")

    ops1 = []
    if iter_actual != SPRINT:
        ops1.append({"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT})
        print(f"  → cambiar Sprint a: Sprint 1 Q3 2026")
    if apm_actual != APM:
        ops1.append({"op": "add", "path": "/fields/Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "value": APM})
        print(f"  → agregar APM = {APM}")
    if ops1 and not dry:
        ok, err = patch_wi(pat, ID_ENTREGABLES, ops1)
        print(f"  {'[OK]' if ok else '[ERROR] ' + err}")
    elif ops1 and dry:
        print(f"  [dry-run OK]")
    else:
        print(f"  ya correcto — omitido")

    # ── 2. Vincular [1096655] como hijo de [1096652] ─────────────────
    print()
    print("=" * 65)
    print(f"2. Flujos Críticos de Negocio [1096655] → hijo de [1096652]")
    print("=" * 65)
    wi_fc = get_wi(pat, ID_FLUJOS_CRITICOS)
    if not wi_fc:
        print("  ERROR al leer [1096655]")
    elif ya_tiene_padre(wi_fc):
        padre_url = next((r["url"] for r in (wi_fc.get("relations") or [])
                          if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse"), "?")
        padre_id  = padre_url.split("/")[-1]
        if padre_id == str(ID_ENTREGABLES):
            print(f"  ya es hijo de [1096652] — omitido")
        else:
            print(f"  YA tiene padre [{padre_id}] — NO se toca (acción manual si es necesario)")
    else:
        print(f"  sin padre → agregando como hijo de [1096652]")
        if not dry:
            ok, err = patch_wi(pat, ID_FLUJOS_CRITICOS,
                               [{"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT},
                                _rel_padre(pat, ID_ENTREGABLES)])
            print(f"  {'[OK]' if ok else '[ERROR] ' + err}")
        else:
            print(f"  [dry-run OK]")

    # ── 3 & 4. Crear Features "Planes de Prueba" y "Regresiones" ─────
    print()
    print("=" * 65)
    print("3 & 4. Crear Features hijo de [1096652]")
    print("=" * 65)

    # Verificar si ya existen buscando en los hijos actuales de [1096652]
    wi_et_actual = get_wi(pat, ID_ENTREGABLES)  # refrescar
    hijos_et = [int(r["url"].split("/")[-1])
                for r in (wi_et_actual.get("relations") or [])
                if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]

    feat_ids = {}
    if hijos_et:
        rh = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in hijos_et)}"
                          f"&api-version={API}", headers=_h(pat), timeout=15)
        for w in rh.json().get("value", []):
            t = w["fields"].get("System.Title", "")
            feat_ids[t] = w["id"]

    for feat_nombre in ["Planes de Prueba", "Regresiones"]:
        if feat_nombre in feat_ids:
            print(f"  Feature '{feat_nombre}' ya existe [{feat_ids[feat_nombre]}] — omitido")
            continue
        print(f"  Crear Feature '{feat_nombre}' ...")
        if dry:
            print(f"    [dry-run] crearía Feature: '{feat_nombre}'")
            feat_ids[feat_nombre] = -1
            continue
        ops_f = [
            {"op": "add", "path": "/fields/System.Title",         "value": feat_nombre},
            {"op": "add", "path": "/fields/System.AreaPath",      "value": AREA},
            {"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT},
            _rel_padre(pat, ID_ENTREGABLES),
        ]
        new_id, err = create_wi(pat, "Feature", ops_f)
        if new_id:
            feat_ids[feat_nombre] = new_id
            print(f"    [OK] ID #{new_id}")
        else:
            print(f"    [ERROR] {err}")

    # ── 5. Crear Historia "Sprint 1 - Q3 - 2026" bajo "Planes de Prueba" ──
    print()
    print("=" * 65)
    print("5. Historia Plan 'Sprint 1 - Q3 - 2026' bajo Feature Planes de Prueba")
    print("=" * 65)
    planes_id = feat_ids.get("Planes de Prueba", -1)
    if planes_id == -1 and not dry:
        print("  Feature 'Planes de Prueba' no disponible — omitido")
    else:
        plan_titulo = "Sprint 1 - Q3 - 2026"
        # Verificar si ya existe
        if planes_id != -1:
            wi_planes = get_wi(pat, planes_id)
            hijos_plan = [int(r["url"].split("/")[-1])
                          for r in (wi_planes.get("relations") or [])
                          if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
            if hijos_plan:
                rp = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in hijos_plan)}"
                                  f"&api-version={API}", headers=_h(pat), timeout=15)
                ya_existe = any(w["fields"].get("System.Title", "") == plan_titulo
                                for w in rp.json().get("value", []))
                if ya_existe:
                    print(f"  Historia '{plan_titulo}' ya existe — omitido")
                    planes_id = -2  # señal para no crear
        if planes_id not in (-1, -2):
            print(f"  Crear Historia '{plan_titulo}' bajo Feature [{planes_id}]...")
            if dry:
                print(f"  [dry-run OK]")
            else:
                ops_h = [
                    {"op": "add", "path": "/fields/System.Title",         "value": plan_titulo},
                    {"op": "add", "path": "/fields/System.AreaPath",      "value": AREA},
                    {"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT},
                    {"op": "add", "path": "/fields/System.Description",   "value": _PLAN_DESC},
                    {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": _PLAN_ACC},
                    {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Plan de pruebas"},
                    {"op": "add", "path": "/fields/Custom.Lahistoriacorrespondeauncumplimientoregulatorio", "value": "No"},
                    {"op": "add", "path": "/fields/Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3", "value": "No"},
                    {"op": "add", "path": "/fields/Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1", "value": "No"},
                    {"op": "add", "path": "/fields/Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "value": APM},
                    _rel_padre(pat, planes_id),
                ]
                new_id, err = create_wi(pat, "Historia", ops_h)
                if new_id:
                    print(f"  [OK] ID #{new_id}")
                else:
                    print(f"  [ERROR] {err}")
        elif planes_id == -1 and dry:
            print(f"  [dry-run] crearía Historia '{plan_titulo}' bajo Feature Planes de Prueba")

    # ── Resumen ──────────────────────────────────────────────────────
    print()
    print("=" * 65)
    print("PENDIENTE — Requiere acción manual del equipo QA")
    print("=" * 65)
    print("""
  REGRESIONES (Módulo 1.4):
    Por cada módulo, copiar escenarios de los Flujos Críticos y:
    1. Crear item hijo de la Feature 'Regresiones' → renombrar con el sprint
    2. Ejecutar la prueba (manual / automatizada)
    3. Cerrar el item como 'Done'/'Cerrado'
    4. Adjuntar evidencia: screenshot o video

  EVIDENCIAS EN TCs:
    Los TCs ejecutados con adjuntos pueden usarse como evidencia de las Regresiones.
    Vincular vía Related Work link o copiar los adjuntos al item de Regresión.

  GHERKIN — Verificar tiempos verbales en los TCs de Flujos Críticos:
    • Dado   → pasado  ("Dado que el sistema procesó...")
    • Cuando → presente ("Cuando el usuario selecciona...")
    • Entonces → futuro ("Entonces el sistema mostrará...")
    + Agregar tags: @front, @back, @microservicios, @salud, etc.

  PIPELINE:
    Resolver ID 1214886 (ver fix_ep001 en _archivado/)
""")

if __name__ == "__main__":
    main()
