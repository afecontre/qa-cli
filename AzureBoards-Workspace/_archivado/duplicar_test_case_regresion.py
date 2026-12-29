# -*- coding: utf-8 -*-
"""
duplicar_test_case_regresion.py — Crea, bajo cada Regresion, una COPIA real de
cada Caso de prueba de su modulo (siguiendo el patron original de
qa_compliance.py: "REGRESION - Copia del flujo critico [#ID]..."). Asi Sura
tiene evidencia separada y auditable por actividad (Flujo != Regresion), cada
una con su propio Caso de prueba que se cierra con su propia evidencia.

No toca ni mueve los Casos de prueba originales (siguen bajo sus Tareas de
flujo en [1234617]). Cada copia queda:
  - hija (Hierarchy) de la Regresion de su modulo
  - Related -> el Caso de prueba original (trazabilidad hacia el flujo fuente)

Es idempotente: si ya existe una copia Related al mismo original bajo esa
Regresion, se omite.

Uso:
    . .\\set_env.ps1
    py duplicar_test_case_regresion.py            # dry-run
    py duplicar_test_case_regresion.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys
from urllib.parse import quote

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

CAMPOS_CUSTOM = [
    "Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390",  # Tipo de ejecucion
    "Custom.Prioridaddecaso",
    "Custom.Fase",
    "Custom.Niveldeprueba",
]

# (regresion_id, [caso_de_prueba_ids])
REGRESIONES = {
    1234867: [1233711, 1233733, 1233710, 1233734, 1233712, 1233713, 1233736, 1233735,
              1233737, 1233738, 1233739, 1233715, 1233714, 1233716, 1233741, 1233717, 1233740],
    1234971: [1233755, 1233756, 1233758, 1233759, 1233757, 1233762, 1233761, 1233760,
              1233765, 1233763, 1233764, 1233766, 1233767, 1233768, 1233770, 1233769,
              1233773, 1233772, 1233771],
    1234972: [1233718, 1233719, 1233742, 1233743, 1233745, 1233744, 1233720, 1233721,
              1233722, 1233748, 1233746, 1233723, 1233747, 1233751, 1233750, 1233725,
              1233724, 1233749, 1233753, 1233752, 1233726, 1233727],
    1234973: [1233707, 1233728, 1233729, 1233706, 1233732, 1233730, 1233708, 1233709, 1233731],
    1234974: [1233754, 1233782, 1233783, 1233784, 1233786, 1233785, 1233787, 1233788,
              1233789, 1233790, 1233791, 1233793, 1233792],
    1233809: [1233774, 1233775, 1233794, 1233795, 1233796, 1233797, 1233799, 1233798],
}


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


def ya_copiado(regresion_wi, original_id, hijos_wis):
    for hid in hijos_forward(regresion_wi):
        h = hijos_wis.get(hid)
        if not h:
            continue
        for rel in (h.get("relations") or []):
            if rel.get("rel") == "System.LinkTypes.Related" and str(original_id) == rel["url"].split("/")[-1]:
                return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Duplicar Casos de prueba bajo cada Regresión\n")

    todos_originales_ids = [cid for cids in REGRESIONES.values() for cid in cids]
    originales = get_varios(todos_originales_ids)

    regresion_wis = get_varios(list(REGRESIONES.keys()))
    # hijos actuales de cada regresion, para chequear idempotencia
    todos_hijos_ids = []
    for rid in REGRESIONES:
        todos_hijos_ids.extend(hijos_forward(regresion_wis.get(rid, {})))
    hijos_wis = get_varios(todos_hijos_ids)

    total_creados, total_omitidos, total_errores = 0, 0, 0

    for regresion_id, cp_ids in REGRESIONES.items():
        reg_wi = regresion_wis.get(regresion_id)
        reg_f = reg_wi["fields"] if reg_wi else {}
        area = reg_f.get("System.AreaPath")
        iter_path = reg_f.get("System.IterationPath")

        print("=" * 78)
        print(f"Regresión #{regresion_id}  ({len(cp_ids)} Casos de prueba a copiar)")
        print("=" * 78)

        for original_id in cp_ids:
            orig = originales.get(original_id)
            if not orig:
                print(f"  [ERROR] original #{original_id} no encontrado")
                total_errores += 1
                continue

            if ya_copiado(reg_wi, original_id, hijos_wis):
                print(f"  #{original_id} '{orig['fields'].get('System.Title','')[:45]}' — ya copiado, omitido")
                total_omitidos += 1
                continue

            of = orig["fields"]
            titulo = of.get("System.Title", "")
            desc_orig = of.get("System.Description", "") or ""
            desc_nueva = (f"<p><strong>REGRESIÓN</strong> — Copia del Caso de prueba de flujo crítico "
                          f"[#{original_id}] para validación de regresión.</p>{desc_orig}")

            print(f"  Copiando #{original_id} '{titulo[:50]}' -> Regresión #{regresion_id}")

            if dry:
                print(f"    [dry-run] crearía Caso de prueba '{titulo[:50]}'")
                total_creados += 1
                continue

            ops = [
                {"op": "add", "path": "/fields/System.Title", "value": titulo},
                {"op": "add", "path": "/fields/System.AreaPath", "value": area},
                {"op": "add", "path": "/fields/System.IterationPath", "value": iter_path},
                {"op": "add", "path": "/fields/System.Description", "value": desc_nueva},
                {"op": "add", "path": "/relations/-", "value": {
                    "rel": "System.LinkTypes.Hierarchy-Reverse",
                    "url": f"{BASE}/_apis/wit/workItems/{regresion_id}",
                }},
                {"op": "add", "path": "/relations/-", "value": {
                    "rel": "System.LinkTypes.Related",
                    "url": f"{BASE}/_apis/wit/workItems/{original_id}",
                }},
            ]
            for campo in CAMPOS_CUSTOM:
                if of.get(campo) is not None:
                    ops.append({"op": "add", "path": f"/fields/{campo}", "value": of.get(campo)})

            r = requests.post(f"{BASE}/_apis/wit/workitems/${quote('Caso de prueba')}?api-version={API}",
                              headers=_h(True), json=ops, timeout=20)
            if r.status_code in (200, 201):
                new_id = r.json().get("id")
                print(f"    [OK] creado #{new_id}")
                total_creados += 1
            else:
                print(f"    [ERROR] {r.text[:250]}")
                total_errores += 1

    print()
    print("=" * 78)
    print(f"RESUMEN — creados: {total_creados} | ya existían: {total_omitidos} | errores: {total_errores}")
    print("=" * 78)


if __name__ == "__main__":
    main()
