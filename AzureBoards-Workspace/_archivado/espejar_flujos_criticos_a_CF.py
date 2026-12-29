# -*- coding: utf-8 -*-
"""
espejar_flujos_criticos_a_CF.py — Replica a escala el patron que ya se hizo a mano
para la Historia 1233098: por cada Historia bajo la Epica 'Flujos Criticos de
Negocio SIIFA' [1233090], crea una Tarea espejo (mismo titulo) bajo la Feature
'[CF] Flujos criticos SIIFA' [1234617], y MUEVE (re-parenta, no duplica) los
Casos de prueba de esa Historia para que queden colgados de la Tarea nueva.

Es idempotente: si ya existe una Tarea con el mismo titulo bajo 1234617 (como
1233098 -> 1234868, hecho a mano), se omite esa Historia.

La Historia original queda intacta (solo pierde sus Casos de prueba como hijos
directos; sigue existiendo bajo su Feature FC de siempre).

Uso:
    . .\\set_env.ps1
    py espejar_flujos_criticos_a_CF.py            # dry-run, no escribe nada
    py espejar_flujos_criticos_a_CF.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys
from urllib.parse import quote

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"

EPICA_FC = 1233090
FEATURE_DESTINO = 1234617  # [CF] Flujos criticos SIIFA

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
        return []
    out = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i + 200])
        r = requests.get(f"{BASE}/_apis/wit/workitems?ids={lote}&%24expand=relations&api-version={API}", headers=_h(), timeout=20)
        if r.status_code == 200:
            out.extend(r.json().get("value", []))
    return out


def hijos_forward(wi):
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
            if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]


def patch_wi(wid, ops, dry, label=""):
    if dry:
        print(f"      [dry-run] PATCH #{wid}: {json.dumps(ops, ensure_ascii=False)[:180]}")
        return True
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    if not ok:
        print(f"      [ERROR] #{wid} {label}: {r.text[:250]}")
    return ok


def crear_tarea_espejo(titulo, iter_path, dry):
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA},
        {"op": "add", "path": "/fields/System.IterationPath", "value": iter_path},
        {"op": "add", "path": "/fields/Custom.Tipodetarea", "value": "Tarea"},
        {"op": "add", "path": "/fields/System.Description", "value": (
            f"<div>Tarea espejo de la Historia \"{titulo}\" (Épica 'Flujos Críticos de Negocio SIIFA'). "
            "Agrupa aquí, bajo el Pilar de Estrategia de Pruebas, los Casos de prueba de ese flujo crítico.</div>")},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/_apis/wit/workItems/{FEATURE_DESTINO}",
        }},
    ]
    if dry:
        print(f"    [dry-run] CREATE Tarea '{titulo}' hijo de [{FEATURE_DESTINO}]")
        return -1
    r = requests.post(f"{BASE}/_apis/wit/workitems/${quote('Tarea')}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        return r.json().get("id")
    print(f"    [ERROR creando Tarea] {r.text[:300]}")
    return None


def mover_caso_prueba(cp_id, historia_id, tarea_id, dry):
    wi = get_wi(cp_id)
    if not wi:
        print(f"      [ERROR] Caso de prueba #{cp_id} no encontrado"); return False
    idx = None
    for i, r in enumerate(wi.get("relations") or []):
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            idx = i
            break
    ops = []
    if idx is not None:
        ops.append({"op": "remove", "path": f"/relations/{idx}"})
    ops2 = [{"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"{BASE}/_apis/wit/workItems/{tarea_id}",
    }}]
    if dry:
        print(f"      [dry-run] mover Caso de prueba #{cp_id}: quitar padre [{historia_id}] -> nuevo padre [{tarea_id}]")
        return True
    if ops:
        ok1 = patch_wi(cp_id, ops, dry, "quitar padre")
        if not ok1:
            return False
    return patch_wi(cp_id, ops2, dry, "agregar padre")


def titulo_existente_en(padre_id, titulo):
    wi = get_wi(padre_id)
    if not wi:
        return False
    hijos = hijos_forward(wi)
    if not hijos:
        return False
    for w in get_varios(hijos):
        if w["fields"].get("System.Title") == titulo:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Espejar Historias de Flujos Criticos -> Tareas en [CF] Flujos criticos SIIFA\n")

    wi_epica = get_wi(EPICA_FC)
    features_ids = hijos_forward(wi_epica)
    features = get_varios(features_ids)
    features.sort(key=lambda w: w["id"])

    total_historias = 0
    total_tareas_creadas = 0
    total_tc_movidos = 0
    total_omitidas = 0

    for feat in features:
        feat_id = feat["id"]
        feat_titulo = feat["fields"].get("System.Title", "")
        historias_ids = hijos_forward(feat)
        if not historias_ids:
            continue
        historias = get_varios(historias_ids)
        historias.sort(key=lambda w: w["id"])
        print("=" * 78)
        print(f"Feature [{feat_id}] {feat_titulo}")
        print("=" * 78)

        for hist in historias:
            if hist["fields"].get("System.WorkItemType") != "Historia":
                continue
            hist_id = hist["id"]
            titulo = hist["fields"].get("System.Title", "")
            iter_path = hist["fields"].get("System.IterationPath", "") or AREA
            total_historias += 1

            if titulo_existente_en(FEATURE_DESTINO, titulo):
                print(f"\n  Historia [{hist_id}] '{titulo[:55]}' — ya tiene Tarea espejo, omitida")
                total_omitidas += 1
                continue

            casos_ids = [cid for cid in hijos_forward(hist)]
            print(f"\n  Historia [{hist_id}] '{titulo[:55]}' — {len(casos_ids)} Caso(s) de prueba")

            tarea_id = crear_tarea_espejo(titulo, iter_path, dry)
            if tarea_id is None:
                continue
            total_tareas_creadas += 1

            for cp_id in casos_ids:
                ok = mover_caso_prueba(cp_id, hist_id, tarea_id if tarea_id != -1 else "NUEVA", dry)
                if ok:
                    total_tc_movidos += 1

    print()
    print("=" * 78)
    print("RESUMEN")
    print("=" * 78)
    print(f"  Historias evaluadas          : {total_historias}")
    print(f"  Ya tenían Tarea espejo (omit): {total_omitidas}")
    print(f"  Tareas espejo creadas         : {total_tareas_creadas}")
    print(f"  Casos de prueba movidos       : {total_tc_movidos}")


if __name__ == "__main__":
    main()
