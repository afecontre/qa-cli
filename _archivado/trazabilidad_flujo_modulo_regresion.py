# -*- coding: utf-8 -*-
"""
trazabilidad_flujo_modulo_regresion.py — Completa la trazabilidad de doble via
Flujo Critico <-> Modulo <-> Regresion sobre lo que ya se armo en:
  - Feature [1234617] "[CF] Flujos criticos SIIFA" (28 Tareas espejo de flujo)
  - Feature [1234615] "Regresion SIIFA" (5 Tareas + 1 Historia de regresion, una por modulo)

Para cada modulo:
  a) Cada Tarea de flujo -> Related al Feature del modulo (Pilar Estrategia).
  b) La Tarea/Historia de Regresion del modulo -> Related a cada Tarea de flujo
     de ese mismo modulo.
  c) Se actualiza la Description de la Regresion con el listado explicito de
     flujos que cubre (mismo patron que las Historias de Documentacion Gherkin).

Todo es aditivo (solo agrega relations Related y actualiza Description); no
se borra ni se mueve nada.

Uso:
    . .\\set_env.ps1
    py trazabilidad_flujo_modulo_regresion.py            # dry-run
    py trazabilidad_flujo_modulo_regresion.py --apply    # aplica de verdad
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
    h["Content-Type"] = "application/json-patch+json" if patch else "application/json"
    return h


def get_wi(wid, expand=True):
    q = "?%24expand=relations&" if expand else "?"
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}{q}api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None


def get_varios(ids):
    if not ids:
        return {}
    out = {}
    for i in range(0, len(ids), 50):
        lote = ids[i:i + 50]
        r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in lote)}&api-version={API}", headers=_h(), timeout=20)
        if r.status_code == 200:
            for w in r.json().get("value", []):
                out[w["id"]] = w
    return out


def ya_related(wi, target_id):
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Related" and str(target_id) == rel["url"].split("/")[-1]:
            return True
    return False


def agregar_related(origen_id, destino_id, dry, label=""):
    wi = get_wi(origen_id)
    if not wi:
        print(f"      [ERROR] #{origen_id} no encontrado"); return False
    if ya_related(wi, destino_id):
        print(f"      #{origen_id} ya está Related con #{destino_id} — omitido")
        return True
    if dry:
        print(f"      [dry-run] Related #{origen_id} <-> #{destino_id} {label}")
        return True
    ops = [{"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Related",
        "url": f"{BASE}/_apis/wit/workItems/{destino_id}",
    }}]
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{origen_id}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    print(f"      {'[OK]' if ok else '[ERROR] ' + r.text[:200]} Related #{origen_id} <-> #{destino_id}")
    return ok


def actualizar_desc_regresion(wid, modulo_nombre, flujos_info, dry):
    wi = get_wi(wid, expand=False)
    if not wi:
        print(f"    [ERROR] #{wid} no encontrado"); return
    desc_actual = wi["fields"].get("System.Description", "") or ""
    lista_html = "".join(f"<li>#{fid} — {ftitulo}</li>" for fid, ftitulo in flujos_info)
    bloque_trazabilidad = (
        f"<p><strong>Trazabilidad — Flujos críticos cubiertos por esta regresión "
        f"({modulo_nombre}):</strong></p><ul>{lista_html}</ul>"
    )
    if "Trazabilidad — Flujos críticos cubiertos" in desc_actual:
        print(f"    #{wid} ya tiene bloque de trazabilidad — omitido")
        return
    nueva_desc = desc_actual + bloque_trazabilidad
    print(f"    #{wid} — agregar bloque de trazabilidad ({len(flujos_info)} flujos)")
    if dry:
        print(f"      [dry-run] no se escribe")
        return
    ops = [{"op": "add", "path": "/fields/System.Description", "value": nueva_desc}]
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    print(f"      {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")


# (modulo_feature_id, modulo_nombre, regresion_item_id, [tarea_flujo_ids])
MODULOS = [
    (1225184, "ARL - MOD 1 - FASE 1 (Contratación)", 1234867,
     [1234942, 1234943, 1234944, 1234946]),
    (1229893, "ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)", 1234971,
     [1234928, 1234929, 1234930, 1234931, 1234932, 1234933, 1234935, 1234936]),
    (1229904, "EPS - MOD 1 - FASE 1 (Contratación)", 1234972,
     [1234948, 1234949, 1234950, 1234951, 1234952]),
    (1229913, "EPS - MOD 2 - FASE 1 (FEV/RIPS)", 1234973,
     [1234940, 1234941]),
    (1229897, "EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a facturas)", 1234974,
     [1234868, 1234924, 1234925, 1234926, 1234927]),
    (1229900, "EPS + PRESTACIÓN - MOD 4 - FASE 1 (Seguimiento a Pagos)", 1233809,
     [1234937, 1234938, 1234939]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Trazabilidad Flujo <-> Módulo <-> Regresión\n")

    todos_flujo_ids = [fid for _, _, _, flujos in MODULOS for fid in flujos]
    flujo_wis = get_varios(todos_flujo_ids)

    for feat_id, modulo_nombre, regresion_id, flujo_ids in MODULOS:
        print("=" * 78)
        print(f"Módulo: {modulo_nombre}  [{feat_id}]  —  Regresión: #{regresion_id}")
        print("=" * 78)

        print("  (a) Flujo -> Related -> Módulo (Feature)")
        for fid in flujo_ids:
            agregar_related(fid, feat_id, dry, "(flujo -> módulo)")

        print("  (b) Regresión -> Related -> cada Flujo")
        for fid in flujo_ids:
            agregar_related(regresion_id, fid, dry, "(regresión -> flujo)")

        print("  (c) Actualizar Description de la Regresión con trazabilidad")
        flujos_info = [(fid, flujo_wis[fid]["fields"].get("System.Title", "")) for fid in flujo_ids if fid in flujo_wis]
        actualizar_desc_regresion(regresion_id, modulo_nombre, flujos_info, dry)
        print()

    print("=" * 78)
    print("Excluido de este script: Tarea 'Flujo Crítico E2E SIIFA' [1234875]")
    print("(transversal, no pertenece a un único módulo — ya está Related a #1233098/#1233754)")
    print("=" * 78)


if __name__ == "__main__":
    main()
