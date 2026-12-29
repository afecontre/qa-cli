# -*- coding: utf-8 -*-
"""
regression_fix.py — Diagnóstico y corrección del gate 'Regression Tests'.

El validador:
  1. Toma los work items vinculados a los builds (H.Release).
  2. Busca sus Features padre.
  3. Valida que esas Features tengan Historias de Regresión NO cerradas.

Si encuentra 0 Features con regresión → no_cumple.

Uso:
    . .\\set_env.ps1
    py regression_fix.py              # diagnóstico (no escribe nada)
    py regression_fix.py --apply      # vincula Feature de Regresión a los Proyectos
"""
import argparse
import sys

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

# Proyectos SIIFA que el validador procesa (extraídos del log del pipeline)
PROYECTOS_SIIFA = [1162135, 1124826, 1078349]

# Feature de Regresión existente en ADO
FEATURE_REGRESION_ID = 1234615   # "Regresión SIIFA" — en progreso, visible en SIIFA area

# Feature de Regresiones (creada por qa_compliance.py)
FEATURE_REGRESIONES_ID = 1234569  # "Regresiones"

AREA_SIIFA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"


# ── Helpers ──────────────────────────────────────────────────────────────────

def _hijos(wi):
    return [
        int(r["url"].split("/")[-1])
        for r in (wi.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"
    ]

def _ya_hijo_de(wi_hijo, parent_id):
    for r in (wi_hijo.get("relations") or []):
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            if str(parent_id) == r["url"].split("/")[-1]:
                return True
    return False

def _patch(wid, ops, dry, label=""):
    if dry:
        print(f"    [dry-run] PATCH #{wid} — {label}")
        return True
    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workitems/{wid}?api-version=7.1"
    r = ado._req("PATCH", url, headers=ado._headers(patch=True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    print(f"    {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")
    return ok


# ── Diagnóstico de los Proyectos ─────────────────────────────────────────────

def diagnosticar_proyectos():
    print("\n" + "=" * 70)
    print("DIAGNÓSTICO — Proyectos SIIFA que evalúa el validador")
    print("=" * 70)

    for pid in PROYECTOS_SIIFA:
        wi = ado.get_wi(pid, relations=True)
        if not wi:
            print(f"\n  #{pid} — [ERROR: no encontrado]")
            continue

        fields = wi["fields"]
        titulo  = fields.get("System.Title", "")
        tipo    = fields.get("System.WorkItemType", "")
        estado  = fields.get("System.State", "")
        area    = fields.get("System.AreaPath", "")
        iter_   = fields.get("System.IterationPath", "")
        hijos   = _hijos(wi)

        print(f"\n  #{pid} [{tipo}] — {titulo}")
        print(f"    Estado    : {estado}")
        print(f"    Área      : {area}")
        print(f"    Iteración : {iter_}")
        print(f"    Hijos     : {len(hijos)}")

        if not hijos:
            print("    ⚠️  Sin hijos — el validador no encontrará Features de regresión aquí")
            continue

        hijos_wis = ado.get_varios(hijos[:20], relations=False)
        features_reg = []
        for h in hijos_wis:
            h_tipo   = h["fields"].get("System.WorkItemType", "")
            h_estado = h["fields"].get("System.State", "")
            h_titulo = h["fields"].get("System.Title", "")[:55]
            es_reg   = "regres" in h_titulo.lower()
            marca    = "🔴 CERRADO" if h_estado == "Cerrado" else ("✅ regresión" if es_reg else "   ")
            print(f"    → #{h['id']:<10} [{h_tipo:<10}] [{h_estado:<16}] {marca} {h_titulo}")
            if h_tipo == "Feature" and es_reg and h_estado != "Cerrado":
                features_reg.append(h["id"])

        if not features_reg:
            print(f"    ❌ Sin Features de Regresión activas — el validador rechaza este Proyecto")
        else:
            print(f"    ✅ Features de Regresión OK: {features_reg}")


# ── Diagnóstico de la Feature de Regresión ───────────────────────────────────

def diagnosticar_feature_regresion():
    print("\n" + "=" * 70)
    print(f"DIAGNÓSTICO — Feature #{FEATURE_REGRESION_ID} 'Regresión SIIFA'")
    print("=" * 70)

    wi = ado.get_wi(FEATURE_REGRESION_ID, relations=True)
    if not wi:
        print(f"  [ERROR] #{FEATURE_REGRESION_ID} no encontrada")
        return None

    fields  = wi["fields"]
    titulo  = fields.get("System.Title", "")
    estado  = fields.get("System.State", "")
    area    = fields.get("System.AreaPath", "")
    hijos   = _hijos(wi)

    print(f"  Título : {titulo}")
    print(f"  Estado : {estado}")
    print(f"  Área   : {area}")
    print(f"  Hijos  : {len(hijos)}")

    # Verificar si ya está vinculada a algún Proyecto
    padres_actuales = [
        int(r["url"].split("/")[-1])
        for r in (wi.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse"
    ]
    print(f"  Padre(s) actuales: {padres_actuales}")

    en_proyectos = [p for p in PROYECTOS_SIIFA if p in padres_actuales]
    falta_en    = [p for p in PROYECTOS_SIIFA if p not in padres_actuales]

    if en_proyectos:
        print(f"  ✅ Ya es hija de Proyecto(s): {en_proyectos}")
    if falta_en:
        print(f"  ❌ No es hija de: {falta_en} — el validador no la ve en esos Proyectos")

    return wi, falta_en


# ── Fix: vincular Feature de Regresión a los Proyectos ───────────────────────

def fix_vincular_regresion_a_proyectos(dry):
    print("\n" + "=" * 70)
    print("FIX — Vincular Feature de Regresión a los Proyectos SIIFA")
    print("=" * 70)
    print("  El validador busca Features de Regresión DENTRO de los Proyectos.")
    print(f"  Se va a vincular #{FEATURE_REGRESION_ID} como hija de cada Proyecto SIIFA.")
    print()

    wi_reg = ado.get_wi(FEATURE_REGRESION_ID, relations=True)
    if not wi_reg:
        print(f"  [ERROR] #{FEATURE_REGRESION_ID} no encontrada"); return False

    padres_actuales = [
        int(r["url"].split("/")[-1])
        for r in (wi_reg.get("relations") or [])
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse"
    ]

    ok_total = 0
    for pid in PROYECTOS_SIIFA:
        wi_p = ado.get_wi(pid, relations=False)
        if not wi_p:
            print(f"  [ERROR] Proyecto #{pid} no encontrado"); continue

        titulo_p = wi_p["fields"].get("System.Title", "")

        if pid in padres_actuales:
            print(f"  [OK] #{FEATURE_REGRESION_ID} ya es hija de #{pid} — {titulo_p[:50]}")
            ok_total += 1
            continue

        print(f"  Vinculando #{FEATURE_REGRESION_ID} → hijo de Proyecto #{pid} ({titulo_p[:45]})")
        ok = _patch(FEATURE_REGRESION_ID, [{
            "op": "add",
            "path": "/relations/-",
            "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workItems/{pid}",
            },
        }], dry, f"padre = #{pid}")
        if ok:
            ok_total += 1

    return ok_total > 0


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Diagnóstico y fix del gate Regression Tests")
    ap.add_argument("--apply", action="store_true", help="Aplica los fixes")
    args = ap.parse_args()
    dry = not args.apply

    modo = "[DRY-RUN]" if dry else "[APLICANDO CAMBIOS]"
    print(f"\n{'='*70}")
    print(f"  Regression Fix — Gate 'Regression Tests' — {modo}")
    print(f"{'='*70}")

    diagnosticar_proyectos()
    resultado = diagnosticar_feature_regresion()

    if resultado:
        _, falta_en = resultado
        if falta_en:
            print(f"\n  → Feature #{FEATURE_REGRESION_ID} falta en Proyectos: {falta_en}")
            fix_vincular_regresion_a_proyectos(dry)
        else:
            print(f"\n  ✅ Feature ya vinculada a todos los Proyectos")
            print("     Si el gate sigue fallando, el problema puede ser otro campo o criterio.")
            print("     Comparte el output completo del diagnóstico para analizar.")

    if dry:
        print(f"\n  → Para aplicar: py regression_fix.py --apply")
    else:
        print(f"\n  → Vuelve a correr el pipeline para validar el gate Regression Tests.")
    print()


if __name__ == "__main__":
    main()
