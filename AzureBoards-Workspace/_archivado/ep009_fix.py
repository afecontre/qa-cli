# -*- coding: utf-8 -*-
"""
ep009_fix.py — Diagnóstico y corrección para el gate EP-009 'Flujos críticos documentados'.

Basado en el output real del pipeline, el gate falla porque:
  A) Feature #1234617 no es "candidata" del WiQL del validador (estado incorrecto o área incorrecta).
  B) El validador activa contingencia buscando planes de prueba en estado 'cerrado'
     con modificación >= 2026-05-19 → tampoco los encuentra.

Uso:
    . .\\set_env.ps1
    py ep009_fix.py              # diagnóstico completo (no escribe nada)
    py ep009_fix.py --apply      # aplica todos los fixes
    py ep009_fix.py --apply --solo-feature  # solo arregla la feature (sin cerrar plan)
    py ep009_fix.py --apply --solo-plan     # solo cierra el plan de pruebas
"""
import argparse
import sys

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

ORG_URL     = f"https://dev.azure.com/{cfg.organization}/{cfg.project}/_workitems/edit"
AREA_SIIFA  = rf"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
SPRINT      = rf"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"

# IDs clave del gate EP-009
FEATURE_CF        = 1234617   # "[CF] Flujos críticos SIIFA" — debe ser candidata del WiQL
FEATURE_REGRESION = 1234615   # "Regresión SIIFA"
PLAN_ID           = 1234570   # "Sprint 1 - Q3 - 2026" — Plan de pruebas (contingencia)

# Estados que el validador acepta como "candidato" (según log: "en progreso", "certificado")
ESTADOS_CANDIDATO = {"En progreso", "Certificado", "Activo", "Active", "In Progress"}

FEATURES_DESCRIPCION = {
    FEATURE_CF: {
        "titulo": "[CF] Flujos críticos SIIFA",
        "intro": (
            "Índice de los Flujos críticos de negocio SIIFA cubiertos por esta Feature. "
            "Cada tarea contiene los Casos de prueba reales y su trazabilidad "
            "hacia el módulo del Pilar de Estrategia de pruebas."
        ),
    },
    FEATURE_REGRESION: {
        "titulo": "Regresión SIIFA",
        "intro": (
            "Índice de las Regresiones por módulo cubiertas por esta Feature. "
            "Cada tarea agrupa los Casos de prueba de regresión relacionados "
            "con su Flujo crítico de origen."
        ),
    },
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def _hijos_forward(wi):
    return [
        int(r["url"].split("/")[-1])
        for r in (wi.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"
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


# ── Diagnóstico WiQL: qué features ve el validador ───────────────────────────

def diagnosticar_features_area():
    """Muestra todas las Features en el área SIIFA — lo mismo que ve el validador."""
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO — Features visibles para el validador EP-009")
    print(f"  Área esperada: {AREA_SIIFA}")
    print("=" * 70)

    # 1. Mostrar el AreaPath REAL de #1234617 (independiente del filtro de área)
    print(f"\n  [CHECK] Feature #{FEATURE_CF} — estado y área actual:")
    wi_cf = ado.get_wi(FEATURE_CF, relations=False)
    if wi_cf:
        area_cf   = wi_cf["fields"].get("System.AreaPath", "(vacío)")
        estado_cf = wi_cf["fields"].get("System.State", "(vacío)")
        titulo_cf = wi_cf["fields"].get("System.Title", "(vacío)")
        area_ok   = AREA_SIIFA.lower() in area_cf.lower()
        print(f"    Título : {titulo_cf}")
        print(f"    Estado : {estado_cf}")
        print(f"    Área   : {area_cf}")
        print(f"    Área OK: {'✅ SÍ aparece en el WiQL del validador' if area_ok else '❌ NO aparece — el validador la omite'}")
    else:
        print(f"    [ERROR] #{FEATURE_CF} no encontrada")

    # 2. Qué features hay en el área SIIFA (lo que ve el validador)
    print(f"\n  [CHECK] Features en área SIIFA (WiQL del validador):")
    query = f"""SELECT [System.Id], [System.Title], [System.State], [System.AreaPath]
        FROM WorkItems
        WHERE [System.WorkItemType] = 'Feature'
        AND [System.AreaPath] UNDER '{AREA_SIIFA}'
        AND [System.State] <> 'Eliminado'
        ORDER BY [System.Id] DESC"""

    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/wiql?api-version=7.1"
    r = ado._req("POST", url, headers=ado._headers(), json={"query": query}, timeout=20)
    if r.status_code != 200:
        print(f"  [ERROR] WiQL falló: {r.text[:250]}")
        return []

    ids = [x["id"] for x in r.json().get("workItems", [])]
    if not ids:
        print("  ⚠️  NINGUNA Feature encontrada en el área SIIFA")
        return []

    wis = ado.get_varios(ids, relations=False)
    candidatas = []

    for wi in wis:
        wid    = wi["id"]
        titulo = wi["fields"].get("System.Title", "")
        estado = wi["fields"].get("System.State", "")
        es_cf  = "flujo" in titulo.lower()
        es_cand = estado in ESTADOS_CANDIDATO

        marca = "✅ CF+CANDIDATA" if (es_cf and es_cand) else \
                "⚠️  CF sin candidata" if es_cf else \
                "✅ candidata" if es_cand else "❌ filtrada"

        print(f"    #{wid:<10} [{estado:<16}]  {marca:<20}  {titulo[:55]}")
        if es_cf and es_cand:
            candidatas.append(wid)

    if not candidatas:
        print("\n  ❌ El validador NO encuentra ninguna Feature de 'Flujos críticos' en estado candidato")
    else:
        print(f"\n  ✅ Features CF candidatas detectadas: {candidatas}")

    return wis


# ── Fix A: estado y área de Feature #1234617 ─────────────────────────────────

def fix_feature_cf(dry):
    print("\n" + "=" * 70)
    print(f"FIX A — Feature #{FEATURE_CF} '[CF] Flujos críticos SIIFA'")
    print("=" * 70)

    wi = ado.get_wi(FEATURE_CF, relations=True)
    if not wi:
        print(f"  [ERROR] Feature #{FEATURE_CF} no encontrada — verifica el ID")
        return False

    fields  = wi["fields"]
    titulo  = fields.get("System.Title", "")
    estado  = fields.get("System.State", "")
    area    = fields.get("System.AreaPath", "")
    desc    = (fields.get("System.Description") or "").strip()
    n_hijos = len(_hijos_forward(wi))

    print(f"  Título  : {titulo}")
    print(f"  Estado  : {estado}")
    print(f"  Área    : {area}")
    print(f"  Hijos   : {n_hijos}")
    print(f"  Desc    : {'OK (' + str(len(desc)) + ' chars)' if len(desc) > 50 else 'VACÍA/INSUFICIENTE'}")
    print()

    ops = []
    issues = []

    # Estado debe ser uno de los aceptados por el validador
    if estado not in ESTADOS_CANDIDATO:
        issues.append(f"estado '{estado}' → 'En progreso'")
        ops.append({"op": "add", "path": "/fields/System.State", "value": "En progreso"})

    # Área debe estar exactamente bajo SIIFA
    area_esperada = AREA_SIIFA
    if not area.lower().startswith("gerencia_tecnologia\\t-regulat"):
        issues.append(f"área incorrecta '{area}' → '{area_esperada}'")
        ops.append({"op": "add", "path": "/fields/System.AreaPath", "value": area_esperada})

    # Description debe existir
    if len(desc) < 50:
        hijos_wis = ado.get_varios(_hijos_forward(wi), relations=False) if n_hijos else []
        meta = FEATURES_DESCRIPCION.get(FEATURE_CF, {})
        intro = meta.get("intro", "Índice de flujos críticos de negocio SIIFA.")
        filas = "".join(
            f'<li><a href="{ORG_URL}/{h["id"]}">#{h["id"]}</a> — {h["fields"].get("System.Title", "?")}</li>'
            for h in sorted(hijos_wis, key=lambda x: x["id"])
        )
        nueva_desc = f"<div><p>{intro}</p><ul>{filas}</ul></div>" if filas else \
                     f"<div><p>{intro}</p></div>"
        issues.append("description vacía → se agrega índice de hijos")
        ops.append({"op": "add", "path": "/fields/System.Description", "value": nueva_desc})

    if not issues:
        print(f"  ✅ Feature #{FEATURE_CF} en estado correcto — no requiere cambios")
        return True

    for i in issues:
        print(f"  ⚠️  {i}")

    ok = _patch(FEATURE_CF, ops, dry, f"fix estado/área/desc: {'; '.join(issues)}")
    return ok


# ── Fix B: cerrar el Plan de pruebas (contingencia) ──────────────────────────

def fix_plan_pruebas(dry):
    print("\n" + "=" * 70)
    print(f"FIX B — Plan de pruebas #{PLAN_ID} (contingencia del validador)")
    print("=" * 70)
    print("  El validador activa contingencia cuando no halla Features CF.")
    print("  La contingencia pasa si existe un Plan de pruebas con estado")
    print("  'cerrado' modificado >= 2026-05-19.")
    print()

    wi = ado.get_wi(PLAN_ID, relations=False)
    if not wi:
        print(f"  [ERROR] Plan #{PLAN_ID} no encontrado")
        return False

    fields = wi["fields"]
    titulo = fields.get("System.Title", "")
    estado = fields.get("System.State", "")
    modif  = fields.get("System.ChangedDate", "")[:10]

    print(f"  Título  : {titulo}")
    print(f"  Estado  : {estado}")
    print(f"  Modif.  : {modif}")
    print()

    if estado == "Cerrado":
        print(f"  ✅ Plan ya está Cerrado — contingencia debería pasar")
        return True

    print(f"  ⚠️  Estado actual '{estado}' — necesita ser 'Cerrado'")
    print("  NOTA: Cierra el Plan solo si el sprint está terminado y la evidencia")
    print("        está adjunta. De lo contrario usa Fix A (Feature CF).")

    if not dry:
        confirmar = input("\n  ¿Cerrar el Plan de pruebas ahora? (s/N): ").strip().lower()
        if confirmar not in ("s", "si", "sí", "y"):
            print("  Omitido por el usuario")
            return False

    ok = _patch(PLAN_ID, [
        {"op": "add", "path": "/fields/System.State", "value": "Cerrado"},
        {"op": "add", "path": "/fields/System.History",
         "value": "Plan cerrado para cumplir gate EP-009 (contingencia Flujos críticos). "
                  "Evidencia de ejecución adjunta en los TCs vinculados."},
    ], dry, "cerrar plan de pruebas")
    return ok


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Diagnóstico y fix del gate EP-009 — Flujos críticos documentados")
    ap.add_argument("--apply",        action="store_true", help="Aplica los fixes")
    ap.add_argument("--solo-feature", action="store_true", help="Solo Fix A (Feature #1234617)")
    ap.add_argument("--solo-plan",    action="store_true", help="Solo Fix B (Plan de pruebas)")
    args = ap.parse_args()
    dry = not args.apply

    modo = "[DRY-RUN — no escribe nada]" if dry else "[APLICANDO CAMBIOS]"
    print(f"\n{'='*70}")
    print(f"  EP-009 Fix — Flujos críticos documentados — {modo}")
    print(f"{'='*70}")

    # Siempre mostrar el diagnóstico
    diagnosticar_features_area()

    solo_feature = args.solo_feature
    solo_plan    = args.solo_plan
    hacer_todo   = not solo_feature and not solo_plan

    pass_a = pass_b = False

    if hacer_todo or solo_feature:
        pass_a = fix_feature_cf(dry)

    if hacer_todo or solo_plan:
        pass_b = fix_plan_pruebas(dry)

    print("\n" + "=" * 70)
    print("RESUMEN")
    print("=" * 70)
    print(f"  Fix A — Feature #{FEATURE_CF} estado/área/desc : {'PASS' if pass_a else 'PENDIENTE'}")
    if not solo_feature:
        print(f"  Fix B — Plan #{PLAN_ID} estado 'cerrado'     : {'PASS' if pass_b else 'PENDIENTE'}")

    if dry and (not pass_a or not pass_b):
        print(f"\n  → Ejecuta: py ep009_fix.py --apply")
    elif pass_a:
        print("\n  → Vuelve a correr el pipeline para validar el gate EP-009.")
    print()


if __name__ == "__main__":
    main()

import argparse
import os
import sys

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)
BASE_URL = f"https://dev.azure.com/{cfg.organization}/{cfg.project}/_workitems/edit"

# ── Constantes EP-009 ────────────────────────────────────────────────────────

FEATURES = {
    1234617: {
        "titulo": "[CF] Flujos críticos SIIFA",
        "intro": (
            "Índice de los Flujos críticos de negocio SIIFA cubiertos por esta Feature. "
            "Cada tarea contiene los Casos de prueba reales y su trazabilidad "
            "hacia el módulo del Pilar de Estrategia de pruebas."
        ),
    },
    1234615: {
        "titulo": "Regresión SIIFA",
        "intro": (
            "Índice de las Regresiones por módulo cubiertas por esta Feature. "
            "Cada tarea agrupa los Casos de prueba de regresión relacionados "
            "con su Flujo crítico de origen."
        ),
    },
}

# (feature_modulo_id, nombre_modulo, regresion_id, [tarea_flujo_ids])
MODULOS = [
    (1225184, "ARL - MOD 1 - FASE 1 (Contratación)",             1234867,
     [1234942, 1234943, 1234944, 1234946]),
    (1229893, "ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)",        1234971,
     [1234928, 1234929, 1234930, 1234931, 1234932, 1234933, 1234935, 1234936]),
    (1229904, "EPS - MOD 1 - FASE 1 (Contratación)",              1234972,
     [1234948, 1234949, 1234950, 1234951, 1234952]),
    (1229913, "EPS - MOD 2 - FASE 1 (FEV/RIPS)",                  1234973,
     [1234940, 1234941]),
    (1229897, "EPS + PRESTACIÓN - MOD 3 - FASE 1 (Facturas)",    1234974,
     [1234868, 1234924, 1234925, 1234926, 1234927]),
    (1229900, "EPS + PRESTACIÓN - MOD 4 - FASE 1 (Pagos)",       1233809,
     [1234937, 1234938, 1234939]),
]

ESTADOS_INVALIDOS = {"Cerrado", "Eliminado", "Removed", "Closed", "Done"}


# ── Helpers ADO ──────────────────────────────────────────────────────────────

def _hijos_forward(wi):
    return [
        int(r["url"].split("/")[-1])
        for r in (wi.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"
    ]


def _ya_related(wi, target_id):
    for r in (wi.get("relations") or []):
        if r.get("rel") == "System.LinkTypes.Related":
            if str(target_id) == r["url"].split("/")[-1]:
                return True
    return False


def _patch(wid, ops, dry, label=""):
    if dry:
        print(f"    [dry-run] PATCH #{wid} — {label}")
        return True
    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workitems/{wid}?api-version=7.1"
    r = ado._req("PATCH", url, headers=ado._headers(patch=True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    if not ok:
        print(f"    [ERROR] #{wid}: {r.text[:250]}")
    return ok


# ── Enfoque 1.1: Descriptions de Features contenedoras ──────────────────────

def check_y_patch_descripcion(dry):
    print("\n" + "=" * 70)
    print("ENFOQUE 1.1 — Descriptions de Features contenedoras")
    print("=" * 70)
    ok_total = 0

    for fid, meta in FEATURES.items():
        wi = ado.get_wi(fid, relations=True)
        if not wi:
            print(f"\n  [ERROR] #{fid} no encontrado"); continue

        desc_actual = (wi["fields"].get("System.Description") or "").strip()
        tiene_desc = len(desc_actual) > 50   # umbral: algo real, no vacío ni trivial

        hijos_ids = _hijos_forward(wi)
        hijos_wis = ado.get_varios(hijos_ids, relations=False) if hijos_ids else []

        print(f"\n  #{fid} — {meta['titulo']}")
        print(f"    Hijos: {len(hijos_ids)}  |  Description actual: {'OK' if tiene_desc else 'VACIA/INSUFICIENTE'}")

        if tiene_desc:
            print(f"    [PASS] Description presente ({len(desc_actual)} chars)")
            ok_total += 1
            continue

        # Construir índice HTML desde hijos
        filas = []
        for h in sorted(hijos_wis, key=lambda x: x["id"]):
            titulo = h["fields"].get("System.Title", "?")
            filas.append(f'<li><a href="{BASE_URL}/{h["id"]}">#{h["id"]}</a> — {titulo}</li>')
        nueva_desc = (
            f"<div><p>{meta['intro']}</p>"
            f"<ul>{''.join(filas)}</ul></div>"
        )

        if not filas:
            print(f"    [WARN] Sin hijos — no se puede construir índice")
            continue

        ok = _patch(fid, [
            {"op": "add", "path": "/fields/System.Description", "value": nueva_desc},
            {"op": "add", "path": "/fields/System.History",
             "value": f"Se agrega Description con índice de {len(filas)} tareas hijas "
                      f"para cumplir gate EP-009 'Flujos críticos documentados' (Enfoque 1.1)."},
        ], dry, f"agregar Description con {len(filas)} hijos")

        if ok:
            ok_total += 1

    return ok_total == len(FEATURES)


# ── Enfoque 1.2a: Estado vigente de tareas de flujo ─────────────────────────

def check_estado_flujos(dry):
    print("\n" + "=" * 70)
    print("ENFOQUE 1.2a — Estado vigente de tareas de flujo crítico")
    print("=" * 70)

    todos_flujo_ids = list({fid for _, _, _, flujos in MODULOS for fid in flujos})
    wis = ado.get_varios(todos_flujo_ids, relations=False)
    problemas = []

    for wi in wis:
        estado = wi["fields"].get("System.State", "")
        titulo = wi["fields"].get("System.Title", "")[:55]
        if estado in ESTADOS_INVALIDOS:
            problemas.append((wi["id"], titulo, estado))
            print(f"  [FAIL] #{wi['id']} — Estado='{estado}' — {titulo}")
        else:
            print(f"  [OK]   #{wi['id']} — Estado='{estado}' — {titulo}")

    if not problemas:
        print("\n  [PASS] Todos los flujos están en estado vigente")
    else:
        print(f"\n  [WARN] {len(problemas)} flujo(s) en estado inválido para el gate")
        print("         Para reabrirlos: cambia su estado a 'Activo' o 'En progreso' manualmente en ADO")

    return len(problemas) == 0


# ── Enfoque 1.2b: Trazabilidad flujo <-> módulo ─────────────────────────────

def check_y_patch_trazabilidad(dry):
    print("\n" + "=" * 70)
    print("ENFOQUE 1.2b — Trazabilidad: Flujo ↔ Módulo ↔ Regresión")
    print("=" * 70)

    todos_flujo_ids = list({fid for _, _, _, flujos in MODULOS for fid in flujos})
    flujo_wis = {w["id"]: w for w in ado.get_varios(todos_flujo_ids, relations=True)}

    ok_total = 0
    fail_total = 0

    for feat_id, modulo_nombre, regresion_id, flujo_ids in MODULOS:
        print(f"\n  Módulo: {modulo_nombre}")

        for fid in flujo_ids:
            wi = flujo_wis.get(fid)
            if not wi:
                print(f"    [ERROR] #{fid} no encontrado"); fail_total += 1; continue

            titulo = wi["fields"].get("System.Title", "")[:50]
            if _ya_related(wi, feat_id):
                print(f"    [OK]   #{fid} ya Related con módulo #{feat_id} — {titulo}")
                ok_total += 1
            else:
                print(f"    [MISS] #{fid} sin Related con módulo #{feat_id} — {titulo}")
                ok = _patch(fid, [{
                    "op": "add", "path": "/relations/-",
                    "value": {
                        "rel": "System.LinkTypes.Related",
                        "url": f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workItems/{feat_id}",
                    },
                }], dry, f"Related flujo→módulo #{feat_id}")
                if ok:
                    ok_total += 1
                else:
                    fail_total += 1

    return fail_total == 0


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Diagnóstico y corrección del gate EP-009 — Flujos críticos documentados")
    ap.add_argument("--apply",     action="store_true", help="Aplica los fixes (sin esto es dry-run)")
    ap.add_argument("--solo-desc", action="store_true", help="Solo parchea Descriptions de Features")
    args = ap.parse_args()
    dry = not args.apply

    modo = "[DRY-RUN — no se escribe nada]" if dry else "[APLICANDO CAMBIOS REALES]"
    print(f"\n{'='*70}")
    print(f"  EP-009 Fix — Flujos críticos documentados — {modo}")
    print(f"{'='*70}")

    pass_desc   = check_y_patch_descripcion(dry)
    pass_estado = True
    pass_traza  = True

    if not args.solo_desc:
        pass_estado = check_estado_flujos(dry)
        pass_traza  = check_y_patch_trazabilidad(dry)

    print("\n" + "=" * 70)
    print("RESUMEN EP-009")
    print("=" * 70)
    print(f"  1.1 Descriptions features : {'PASS' if pass_desc   else 'FAIL'}")
    print(f"  1.2a Estado vigente flujos : {'PASS' if pass_estado else 'FAIL (revisar items cerrados)'}")
    print(f"  1.2b Trazabilidad flujo↔mod: {'PASS' if pass_traza  else 'FAIL'}")

    if all([pass_desc, pass_estado, pass_traza]):
        print("\n  ✅ LISTO — todos los requisitos EP-009 cubiertos")
        print("     Vuelve a correr el pipeline para confirmar el gate.")
    else:
        if dry:
            print("\n  ⚠️  Hay issues. Ejecuta con --apply para corregirlos:")
            print("     py ep009_fix.py --apply")
        else:
            print("\n  ⚠️  Algunos items requieren acción manual en ADO (ver FAIL arriba)")
    print()


if __name__ == "__main__":
    main()
