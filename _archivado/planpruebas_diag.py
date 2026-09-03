# -*- coding: utf-8 -*-
"""
planpruebas_diag.py — Diagnóstico del gate 'Validar PlanPruebas'.

El validador dice: "NO se logro hallar un workitem de referencia para la
revision de Plan de Pruebas."

Este script busca qué WIs/Test Plans existen y qué le falta al gate.

Uso:
    . .\\set_env.ps1
    py planpruebas_diag.py              # diagnóstico completo (no escribe nada)
    py planpruebas_diag.py --apply      # aplica el fix (vincula Plan al Proyecto SIIFA)
"""
import argparse
import sys

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

AREA_SIIFA  = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
SPRINT      = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"

# IDs de los Proyectos SIIFA que evalúa el validador (del log del pipeline)
PROYECTOS_SIIFA = [1162135, 1124826, 1078349]

# Plan de pruebas conocido (Historia, no Test Plan)
PLAN_HISTORIA_ID = 1234570  # "Sprint 1 - Q3 - 2026"


# ── Helpers ──────────────────────────────────────────────────────────────────

def _wiql(query):
    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/wiql?api-version=7.1"
    r = ado._req("POST", url, headers=ado._headers(), json={"query": query}, timeout=20)
    if r.status_code != 200:
        print(f"  [ERROR WiQL] {r.text[:250]}")
        return []
    return [x["id"] for x in r.json().get("workItems", [])]


def _hijos(wi):
    return [
        int(r["url"].split("/")[-1])
        for r in (wi.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"
    ]


def _padres(wi):
    return [
        int(r["url"].split("/")[-1])
        for r in (wi.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse"
    ]


def _patch(wid, ops, dry, label=""):
    if dry:
        print(f"    [dry-run] PATCH #{wid} — {label}")
        return True
    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workitems/{wid}?api-version=7.1"
    r = ado._req("PATCH", url, headers=ado._headers(patch=True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    print(f"    {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")
    return ok


# ── 1. Buscar Test Plans (Azure Test Plans nativo) ───────────────────────────

def diagnosticar_test_plans():
    """Consulta la API nativa de Azure Test Plans."""
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO 1 — Azure Test Plans (API /testplan/plans)")
    print("=" * 70)

    url = (
        f"https://dev.azure.com/{cfg.organization}/{cfg.project}"
        f"/_apis/testplan/plans?api-version=7.1-preview.1"
    )
    r = ado._req("GET", url, headers=ado._headers(), timeout=20)
    if r.status_code != 200:
        print(f"  [ERROR] {r.status_code} — {r.text[:250]}")
        return []

    planes = r.json().get("value", [])
    if not planes:
        print("  ⚠️  Sin Test Plans en el proyecto")
        return []

    print(f"  Total Test Plans encontrados: {len(planes)}")
    print()

    relevantes = []
    for p in planes:
        pid     = p.get("id")
        nombre  = p.get("name", "")
        estado  = p.get("state", "")
        area    = p.get("areaPath", "")
        iter_   = p.get("iteration", "")
        en_siifa = "siifa" in (area + iter_ + nombre).lower() or "regulat" in area.lower()

        marca = "✅ SIIFA" if en_siifa else "   "
        print(f"  {marca} Plan #{pid:<7} [{estado:<10}] área={area}")
        print(f"          nombre: {nombre}")
        print(f"          iter  : {iter_}")
        print()

        if en_siifa:
            relevantes.append(p)

    if not relevantes:
        print("  ❌ Ningún Test Plan en el área/iteración SIIFA")
    else:
        print(f"  ✅ Test Plans SIIFA encontrados: {[p['id'] for p in relevantes]}")

    return relevantes


# ── 2. WIs con "plan" en el título — WiQL ────────────────────────────────────

def diagnosticar_wi_plan():
    """Busca WIs con 'plan' en título bajo el área SIIFA."""
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO 2 — Work Items con 'plan' en título (área SIIFA)")
    print("=" * 70)

    query = f"""SELECT [System.Id], [System.Title], [System.State],
                       [System.WorkItemType], [System.AreaPath]
        FROM WorkItems
        WHERE [System.AreaPath] UNDER '{AREA_SIIFA}'
          AND [System.Title] CONTAINS 'plan'
          AND [System.State] <> 'Eliminado'
        ORDER BY [System.Id] DESC"""

    ids = _wiql(query)
    if not ids:
        print("  ⚠️  Ningún WI con 'plan' en título bajo SIIFA")

        # Buscar más amplio (todo el proyecto)
        query2 = """SELECT [System.Id], [System.Title], [System.State],
                           [System.WorkItemType], [System.AreaPath]
            FROM WorkItems
            WHERE [System.Title] CONTAINS 'plan de prueba'
              AND [System.State] <> 'Eliminado'
            ORDER BY [System.Id] DESC"""
        ids2 = _wiql(query2)
        if ids2:
            print(f"\n  → Pero sí existen {len(ids2)} WIs con 'plan de prueba' en TODO el proyecto:")
            wis2 = ado.get_varios(ids2[:20], relations=False)
            for w in wis2:
                print(f"    #{w['id']:<10} [{w['fields'].get('System.WorkItemType',''):<15}] "
                      f"[{w['fields'].get('System.State',''):<16}]  "
                      f"{w['fields'].get('System.Title','')[:60]}")
                print(f"                Área: {w['fields'].get('System.AreaPath','')}")
        return []

    wis = ado.get_varios(ids, relations=True)
    for w in wis:
        tipo   = w["fields"].get("System.WorkItemType", "")
        estado = w["fields"].get("System.State", "")
        area   = w["fields"].get("System.AreaPath", "")
        titulo = w["fields"].get("System.Title", "")
        padres_list = _padres(w)

        print(f"  #{w['id']:<10} [{tipo:<15}] [{estado:<16}]")
        print(f"             Título : {titulo[:65]}")
        print(f"             Área   : {area}")
        print(f"             Padres : {padres_list}")
        print()

    return wis


# ── 3. Estado actual del Plan Historia #1234570 ──────────────────────────────

def diagnosticar_plan_historia():
    """Muestra el estado del plan Historia que maneja qa_compliance.py."""
    print("\n" + "=" * 70)
    print(f"DIAGNÓSTICO 3 — Historia Plan #{PLAN_HISTORIA_ID} ('Sprint 1 - Q3 - 2026')")
    print("=" * 70)

    wi = ado.get_wi(PLAN_HISTORIA_ID, relations=True)
    if not wi:
        print(f"  [ERROR] #{PLAN_HISTORIA_ID} no encontrada")
        return None

    fields = wi["fields"]
    tipo   = fields.get("System.WorkItemType", "")
    titulo = fields.get("System.Title", "")
    estado = fields.get("System.State", "")
    area   = fields.get("System.AreaPath", "")
    iter_  = fields.get("System.IterationPath", "")
    modif  = (fields.get("System.ChangedDate") or "")[:10]
    padres_list = _padres(wi)
    hijos_list  = _hijos(wi)

    print(f"  Tipo      : {tipo}")
    print(f"  Título    : {titulo}")
    print(f"  Estado    : {estado}")
    print(f"  Área      : {area}")
    print(f"  Iteración : {iter_}")
    print(f"  Modificado: {modif}")
    print(f"  Padres    : {padres_list}")
    print(f"  Hijos     : {len(hijos_list)}")

    area_ok  = "siifa" in area.lower() or "regulat" in area.lower()
    iter_ok  = "sprint 1 q3" in iter_.lower() or "2026" in iter_
    en_proy  = any(p in padres_list for p in PROYECTOS_SIIFA)

    print()
    print(f"  Área SIIFA     : {'✅' if area_ok else '❌ necesita ser bajo SIIFA'}")
    print(f"  Iteración OK   : {'✅' if iter_ok else '❌ ' + iter_}")
    print(f"  En Proyectos   : {'✅ ' + str([p for p in PROYECTOS_SIIFA if p in padres_list]) if en_proy else '❌ no es hijo de ningún Proyecto SIIFA'}")
    print(f"  Estado para CF : {'✅ (no necesita cerrado para PlanPruebas)' if estado != 'Cerrado' else '✅ Cerrado'}")

    return wi


# ── 4. Hijos de los Proyectos SIIFA ──────────────────────────────────────────

def diagnosticar_hijos_proyectos():
    """Muestra los hijos directos de cada Proyecto SIIFA."""
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO 4 — Hijos directos de cada Proyecto SIIFA")
    print("=" * 70)

    for pid in PROYECTOS_SIIFA:
        wi = ado.get_wi(pid, relations=True)
        if not wi:
            print(f"\n  #{pid} — [ERROR: no encontrado]")
            continue

        fields  = wi["fields"]
        titulo  = fields.get("System.Title", "")
        estado  = fields.get("System.State", "")
        hijos   = _hijos(wi)

        print(f"\n  Proyecto #{pid} — {titulo[:60]}")
        print(f"           Estado : {estado}")
        print(f"           Hijos  : {len(hijos)}")

        if not hijos:
            print("    ⚠️  Sin hijos")
            continue

        hijos_wis = ado.get_varios(hijos[:30], relations=False)
        tiene_plan = False
        for h in hijos_wis:
            h_tipo   = h["fields"].get("System.WorkItemType", "")
            h_estado = h["fields"].get("System.State", "")
            h_titulo = h["fields"].get("System.Title", "")[:60]
            es_plan  = "plan" in h_titulo.lower()
            marca    = "📋 PLAN" if es_plan else "   "
            print(f"    → #{h['id']:<9} [{h_tipo:<15}] [{h_estado:<16}] {marca} {h_titulo}")
            if es_plan:
                tiene_plan = True

        if not tiene_plan:
            print(f"    ❌ Sin hijos con 'plan' en el título")


# ── Fix: vincular Plan Historia al Proyecto + corregir área ─────────────────

def fix_plan_pruebas(dry):
    print("\n" + "=" * 70)
    print("FIX — Plan Historia al Proyecto SIIFA + ajustar área/iteración")
    print("=" * 70)

    wi = ado.get_wi(PLAN_HISTORIA_ID, relations=True)
    if not wi:
        print(f"  [ERROR] #{PLAN_HISTORIA_ID} no encontrada")
        return False

    fields  = wi["fields"]
    estado  = fields.get("System.State", "")
    area    = fields.get("System.AreaPath", "")
    iter_   = fields.get("System.IterationPath", "")
    padres_list = _padres(wi)

    ops = []
    issues = []

    # Área debe estar bajo SIIFA
    if not ("siifa" in area.lower() or "regulat" in area.lower()):
        issues.append(f"área '{area}' → SIIFA")
        ops.append({"op": "add", "path": "/fields/System.AreaPath", "value": AREA_SIIFA})

    # Iteración debe ser el sprint activo
    if not ("sprint 1 q3" in iter_.lower()):
        issues.append(f"iteración '{iter_}' → Sprint Q3")
        ops.append({"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT})

    if ops:
        for i in issues:
            print(f"  ⚠️  {i}")
        _patch(PLAN_HISTORIA_ID, ops, dry, "; ".join(issues))
    else:
        print(f"  ✅ Área e iteración correctas")

    # Vincular como hijo del Proyecto SIIFA principal
    proy_primario = PROYECTOS_SIIFA[1]  # 1124826 — más específico del sprint activo
    if proy_primario not in padres_list:
        print(f"\n  Vinculando #{PLAN_HISTORIA_ID} → hijo de Proyecto #{proy_primario}")
        _patch(PLAN_HISTORIA_ID, [{
            "op": "add",
            "path": "/relations/-",
            "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workItems/{proy_primario}",
            },
        }], dry, f"padre = #{proy_primario}")
    else:
        print(f"  ✅ #{PLAN_HISTORIA_ID} ya es hijo de #{proy_primario}")

    return True


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Diagnóstico y fix del gate 'Validar PlanPruebas'")
    ap.add_argument("--apply", action="store_true",
                    help="Aplica los fixes (vincula Plan al Proyecto, ajusta área)")
    args = ap.parse_args()
    dry = not args.apply

    modo = "[DRY-RUN — no escribe nada]" if dry else "[APLICANDO CAMBIOS]"
    print(f"\n{'='*70}")
    print(f"  PlanPruebas Diag — Gate 'Validar PlanPruebas' — {modo}")
    print(f"{'='*70}")

    diagnosticar_test_plans()
    diagnosticar_wi_plan()
    diagnosticar_plan_historia()
    diagnosticar_hijos_proyectos()

    if args.apply:
        fix_plan_pruebas(dry=False)
        print("\n  → Vuelve a correr el pipeline para validar el gate PlanPruebas.")
    else:
        print("\n  → Revisa el output y luego corre: py planpruebas_diag.py --apply")
    print()


if __name__ == "__main__":
    main()
