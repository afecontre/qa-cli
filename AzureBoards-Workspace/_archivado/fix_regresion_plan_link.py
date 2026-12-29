# -*- coding: utf-8 -*-
"""
fix_regresion_plan_link.py — Agrega el vínculo Related faltante entre la
Tarea de Regresión #1234971 y su Plan de pruebas #1231671.

Gate que falla: "Plan de pruebas asociado a Regresión"
WI afectado   : #1234971 — [Regresión Sprint 4 Q 2] ARL + PÓLIZA - MOD 2

Uso:
    . .\set_env.ps1
    py fix_regresion_plan_link.py            # dry-run (solo diagnostica)
    py fix_regresion_plan_link.py --apply    # aplica el vínculo
"""
import argparse
import os
import sys

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

TAREA_ID = 1234971   # Regresión ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)
PLAN_ID  = 1231671   # Plan de pruebas ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)
BASE_URL = f"https://dev.azure.com/{cfg.organization}/{cfg.project}"


def _get_wi(wid):
    return ado.get_wi(wid, relations=True)


def ya_linked(wi, target_id):
    for rel in wi.get("relations") or []:
        if rel.get("rel") == "System.LinkTypes.Related" and str(target_id) in rel.get("url", ""):
            return True
    return False


def agregar_link(dry):
    wi = _get_wi(TAREA_ID)
    if not wi:
        print(f"[ERROR] No se pudo obtener #{TAREA_ID}")
        sys.exit(1)

    titulo = wi["fields"].get("System.Title", "")
    estado = wi["fields"].get("System.State", "")
    print(f"\n#{TAREA_ID} — {titulo}")
    print(f"  Estado : {estado}")

    if ya_linked(wi, PLAN_ID):
        print(f"  ✅ Ya tiene Related con #{PLAN_ID} (tarea→plan) — verificando reverso...")
    else:
        print(f"  ❌ SIN vínculo Related hacia #{PLAN_ID}")

    # Obtener título del plan para confirmar
    plan = _get_wi(PLAN_ID)
    plan_titulo = plan["fields"].get("System.Title", "?") if plan else "?"
    print(f"\n  Target : #{PLAN_ID} — {plan_titulo}")

    if dry:
        print(f"\n  [dry-run] Se agregaría: Related #{TAREA_ID} -> #{PLAN_ID} (tarea)")
        print(f"  [dry-run] Se agregaría: Related #{PLAN_ID} -> #{TAREA_ID} (plan, reverso explícito)")
        print("  Ejecuta con --apply para aplicar el cambio.")
        return

    comment = "Vínculo plan↔regresión (gate Plan de pruebas asociado a Regresión)"
    errores = []

    # Patch tarea → plan
    for origen, destino, lado in [(TAREA_ID, PLAN_ID, "tarea→plan"), (PLAN_ID, TAREA_ID, "plan→tarea")]:
        wi_origen = _get_wi(origen)
        if ya_linked(wi_origen, destino):
            print(f"  ✅ #{origen} ya tiene Related con #{destino} ({lado}) — omitido")
            continue
        ops = [{"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Related",
            "url": f"{BASE_URL}/_apis/wit/workItems/{destino}",
            "attributes": {"comment": comment},
        }}]
        url = f"{BASE_URL}/_apis/wit/workitems/{origen}?api-version=7.1"
        r = ado._req("PATCH", url, headers=ado._headers(patch=True), json=ops, timeout=20)
        if r.status_code in (200, 201):
            print(f"  ✅ [OK] Related #{origen} -> #{destino} ({lado})")
        else:
            msg = f"[ERROR] {lado} {r.status_code}: {r.text[:200]}"
            print(f"  {msg}")
            errores.append(msg)

    if not errores:
        print(f"\n  🔗 {BASE_URL}/_workitems/edit/{TAREA_ID}")
    else:
        print(f"\n  ⚠️  {len(errores)} error(es) — revisa el output")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fix: Related faltante Regresión #1234971 ↔ Plan #1231671")
    ap.add_argument("--apply", action="store_true", help="Aplica el vínculo (sin este flag es dry-run)")
    args = ap.parse_args()

    pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
    if not pat:
        sys.exit("ERROR: ejecuta primero . .\\set_env.ps1")

    agregar_link(dry=not args.apply)
