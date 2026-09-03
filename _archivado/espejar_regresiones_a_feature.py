# -*- coding: utf-8 -*-
"""
espejar_regresiones_a_feature.py — Completa el patron que el compa ya empezo a
mano con la Tarea 'Regresión [ARL - MOD 1 - FASE 1 Contratación]' [1234867]
bajo la Feature 'Regresión SIIFA' [1234615]: crea la Tarea espejo equivalente
para las otras 4 Historias de regresion por modulo que aun no la tienen
(ARL MOD2, EPS MOD1, EPS MOD2, EPS MOD3).

Ninguna de esas Historias tiene todavia un Caso de prueba real como hijo (son
de planificacion), asi que aqui NO hay nada que mover -- solo se crea el
contenedor Tarea, igual que hizo el compa para ARL MOD1, listo para cuando se
asocien Casos de prueba de regresion.

Es idempotente (si la Tarea con ese titulo ya existe bajo 1234615, se omite).

Uso:
    . .\\set_env.ps1
    py espejar_regresiones_a_feature.py            # dry-run
    py espejar_regresiones_a_feature.py --apply    # aplica de verdad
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
FEATURE_DESTINO = 1234615  # Regresión SIIFA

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


def hijos_forward(wi):
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
            if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]


def titulo_existente_en(padre_id, titulo):
    wi = get_wi(padre_id)
    if not wi:
        return False
    hijos = hijos_forward(wi)
    if not hijos:
        return False
    r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in hijos)}&api-version={API}", headers=_h(), timeout=15)
    return any(w["fields"].get("System.Title") == titulo for w in r.json().get("value", []))


# (historia_id, nombre_modulo_para_el_titulo)
MODULOS = [
    (1233802, "ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)"),
    (1233812, "EPS - MOD 1 - FASE 1 (Contratación)"),
    (1233814, "EPS - MOD 2 - FASE 1 (FEV/RIPS)"),
    (1233806, "EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a facturas)"),
]


def crear_tarea_espejo(historia_id, modulo, iter_path, dry):
    titulo = f"Regresión [{modulo}]"
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA},
        {"op": "add", "path": "/fields/System.IterationPath", "value": iter_path},
        {"op": "add", "path": "/fields/Custom.Tipodetarea", "value": "Tarea"},
        {"op": "add", "path": "/fields/System.Description", "value": (
            f"<div>Tarea espejo de la Historia #{historia_id} \"Regresión {modulo}\" "
            "(planificación de regresión por módulo). Aquí se colgarán los Casos de "
            "prueba de regresión de este módulo cuando se ejecuten.</div>")},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/_apis/wit/workItems/{FEATURE_DESTINO}",
        }},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Related",
            "url": f"{BASE}/_apis/wit/workItems/{historia_id}",
        }},
    ]
    if dry:
        print(f"    [dry-run] CREATE Tarea '{titulo}' hijo de [{FEATURE_DESTINO}], Related -> #{historia_id}")
        return -1
    r = requests.post(f"{BASE}/_apis/wit/workitems/${quote('Tarea')}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        return r.json().get("id")
    print(f"    [ERROR] {r.text[:300]}")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Espejar Regresiones por módulo -> Tareas en 'Regresión SIIFA'\n")

    for hist_id, modulo in MODULOS:
        wi = get_wi(hist_id, expand=False)
        iter_path = wi["fields"].get("System.IterationPath") if wi else AREA
        titulo = f"Regresión [{modulo}]"
        print("=" * 70)
        if titulo_existente_en(FEATURE_DESTINO, titulo):
            print(f"'{titulo}' ya existe bajo [{FEATURE_DESTINO}] — omitido")
            continue
        print(f"Historia origen #{hist_id} — crear Tarea espejo:")
        new_id = crear_tarea_espejo(hist_id, modulo, iter_path, dry)
        if not dry:
            print(f"  {'[OK] ID #' + str(new_id) if new_id else '[ERROR]'}")


if __name__ == "__main__":
    main()
