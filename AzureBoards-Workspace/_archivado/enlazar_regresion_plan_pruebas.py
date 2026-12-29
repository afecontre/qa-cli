# -*- coding: utf-8 -*-
"""
enlazar_regresion_plan_pruebas.py — El gate 'Regression Tests' (Validar
EjecRegresion, EP-010) exige, segun su propio lineamiento (criterio 1.3),
que las Tareas de Regresion esten "vinculadas a la Planeacion de pruebas".
Se verifico que ninguna de las 6 Tareas de Regresion bajo la Feature
'Regresion SIIFA' [1234615] tiene ese link Related hacia su Historia
'Plan de pruebas <modulo>' correspondiente (si tienen Related hacia sus
Flujos Criticos, pero no hacia el Plan de pruebas).

Este script agrega ese Related faltante (bidireccional, ADO lo maneja solo
con un PATCH por lado en la practica basta un lado para que se vea en ambos)
y de paso transiciona la Feature 'Flujos Criticos de Negocio SIIFA'
[1234617] a 'En progreso' (Feature si puede transicionar via API, a
diferencia de Historia). No se fabrica contenido, solo se conectan
work items reales ya existentes.

Uso:
    . .\\set_env.ps1
    py enlazar_regresion_plan_pruebas.py            # dry-run
    py enlazar_regresion_plan_pruebas.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()


def _h(patch=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {tok}"}
    if patch:
        h["Content-Type"] = "application/json-patch+json"
    return h


PARES_REGRESION_PLAN = [
    (1234867, "Regresión [ARL - MOD 1 - FASE 1 Contratación]", 1232927, "Plan de pruebas ARL - MOD 1 - FASE 1 (Contratación)"),
    (1234971, "Regresión [ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)]", 1231671, "Plan de pruebas ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)"),
    (1234972, "Regresión [EPS - MOD 1 - FASE 1 (Contratación)]", 1232994, "Plan de pruebas EPS - MOD 1 - FASE 1 (Contratación)"),
    (1234973, "Regresión [EPS - MOD 2 - FASE 1 (FEV/RIPS)]", 1233020, "Plan de pruebas EPS - MOD 2 - FASE 1 (FEV/RIPS)"),
    (1234974, "Regresión [EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a facturas)]", 1231276, "Plan de pruebas EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a facturas)"),
    (1235289, "Regresión EPS + PRESTACIÓN - MOD 4 - FASE 1 (Seguimiento a Pagos)", 1233036, "Plan de pruebas EPS + PRESTACIÓN - MOD 4 - FASE 1 (Seguimiento a Pagos)"),
]

FEATURE_FLUJOS_CRITICOS = 1234617


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Enlazar Regresión <-> Plan de pruebas + estado Flujos Críticos\n")

    for tarea_id, tarea_nombre, plan_id, plan_nombre in PARES_REGRESION_PLAN:
        print("=" * 70)
        print(f"#{tarea_id} ({tarea_nombre}) <-Related-> #{plan_id} ({plan_nombre})")
        if dry:
            print("  [dry-run] no se enlaza")
            continue
        ops = [
            {
                "op": "add",
                "path": "/relations/-",
                "value": {
                    "rel": "System.LinkTypes.Related",
                    "url": f"{BASE}/_apis/wit/workItems/{plan_id}",
                    "attributes": {"comment": "Vínculo con la Planeación de pruebas del mismo módulo (criterio 1.3 del lineamiento de Regresión)"},
                },
            }
        ]
        r = requests.patch(f"{BASE}/_apis/wit/workitems/{tarea_id}?api-version={API}", headers=_h(True), json=ops, timeout=20)
        ok = r.status_code in (200, 201)
        print(f"  {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")

    print("\n" + "=" * 70)
    print(f"Feature #{FEATURE_FLUJOS_CRITICOS} 'Flujos Críticos de Negocio SIIFA' -> Estado 'En progreso'")
    if dry:
        print("  [dry-run] no se cambia estado")
    else:
        ops2 = [{"op": "add", "path": "/fields/System.State", "value": "En progreso"}]
        r2 = requests.patch(f"{BASE}/_apis/wit/workitems/{FEATURE_FLUJOS_CRITICOS}?api-version={API}", headers=_h(True), json=ops2, timeout=20)
        ok2 = r2.status_code in (200, 201)
        print(f"  {'[OK]' if ok2 else '[ERROR] ' + r2.text[:250]}")


if __name__ == "__main__":
    main()
