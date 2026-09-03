# -*- coding: utf-8 -*-
"""
agregar_test_cases_regresiones.py — Agrega (Related, sin mover ni duplicar) los
Casos de prueba de cada modulo a su Tarea/Historia de Regresion correspondiente
en la Feature 'Regresion SIIFA' [1234615].

Los Casos de prueba ya viven como hijos de las Tareas de flujo en la Feature
'[CF] Flujos criticos SIIFA' [1234617] (movidos ahi antes). Este script NO los
mueve de nuevo -- solo agrega un enlace Related desde la Regresion de cada
modulo hacia cada uno de esos Casos de prueba, para que la Regresion tenga
visibilidad directa de que debe (re)ejecutar.

Uso:
    . .\\set_env.ps1
    py agregar_test_cases_regresiones.py            # dry-run
    py agregar_test_cases_regresiones.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

FEATURE_FLUJOS = 1234617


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
        r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in lote)}&%24expand=relations&api-version={API}", headers=_h(), timeout=20)
        if r.status_code == 200:
            for w in r.json().get("value", []):
                out[w["id"]] = w
    return out


def hijos_forward(wi):
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
            if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]


def ya_related(wi, target_id):
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Related" and str(target_id) == rel["url"].split("/")[-1]:
            return True
    return False


def agregar_related(origen_id, destino_id, dry):
    wi = get_wi(origen_id)
    if not wi:
        print(f"      [ERROR] #{origen_id} no encontrado"); return False
    if ya_related(wi, destino_id):
        print(f"      #{origen_id} ya está Related con #{destino_id} — omitido")
        return True
    if dry:
        print(f"      [dry-run] Related #{origen_id} -> #{destino_id}")
        return True
    ops = [{"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Related",
        "url": f"{BASE}/_apis/wit/workItems/{destino_id}",
    }}]
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{origen_id}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    print(f"      {'[OK]' if ok else '[ERROR] ' + r.text[:200]} Related #{origen_id} -> #{destino_id}")
    return ok


# (regresion_id, [tarea_flujo_ids] de ese modulo)
MODULOS = [
    (1234867, [1234942, 1234943, 1234944, 1234946]),               # ARL MOD1
    (1234971, [1234928, 1234929, 1234930, 1234931, 1234932, 1234933, 1234935, 1234936]),  # ARL MOD2
    (1234972, [1234948, 1234949, 1234950, 1234951, 1234952]),      # EPS MOD1
    (1234973, [1234940, 1234941]),                                  # EPS MOD2
    (1234974, [1234868, 1234924, 1234925, 1234926, 1234927]),       # EPS MOD3
    (1233809, [1234937, 1234938, 1234939]),                         # EPS MOD4
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Agregar Casos de prueba (Related) a las Regresiones\n")

    todas_tareas_ids = [tid for _, tareas in MODULOS for tid in tareas]
    tarea_wis = get_varios(todas_tareas_ids)

    total_links = 0
    for regresion_id, tareas_ids in MODULOS:
        print("=" * 78)
        print(f"Regresión #{regresion_id}")
        print("=" * 78)
        casos_prueba = []
        for tid in tareas_ids:
            wi = tarea_wis.get(tid)
            if not wi:
                continue
            casos_prueba.extend(hijos_forward(wi))
        print(f"  Casos de prueba encontrados en sus {len(tareas_ids)} Tareas de flujo: {len(casos_prueba)}")
        for cp_id in casos_prueba:
            ok = agregar_related(regresion_id, cp_id, dry)
            if ok:
                total_links += 1
        print()

    print("=" * 78)
    print(f"RESUMEN — enlaces Related creados/verificados: {total_links}")
    print("=" * 78)


if __name__ == "__main__":
    main()
