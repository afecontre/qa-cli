# -*- coding: utf-8 -*-
"""
convertir_related_a_testedby.py — Reemplaza, en las 6 Regresiones, el enlace
generico 'Related' hacia cada Caso de prueba por el enlace nativo de Azure
Test Plans 'Tested By' (Microsoft.VSTS.Common.TestedBy-Forward). No toca para
nada las Tareas de flujo en [1234617] ni mueve ningun Caso de prueba -- solo
cambia el TIPO de enlace ya puesto en las Regresiones.

Uso:
    . .\\set_env.ps1
    py convertir_related_a_testedby.py            # dry-run
    py convertir_related_a_testedby.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

REL_TESTEDBY = "Microsoft.VSTS.Common.TestedBy-Forward"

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


def get_wi(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None


def convertir(regresion_id, cp_id, dry):
    wi = get_wi(regresion_id)
    if not wi:
        print(f"    [ERROR] #{regresion_id} no encontrado"); return False

    idx_related = None
    ya_tested_by = False
    for i, rel in enumerate(wi.get("relations") or []):
        target = rel["url"].split("/")[-1]
        if str(target) == str(cp_id):
            if rel.get("rel") == "System.LinkTypes.Related":
                idx_related = i
            elif rel.get("rel") == REL_TESTEDBY:
                ya_tested_by = True

    if ya_tested_by and idx_related is None:
        print(f"    #{regresion_id} -> #{cp_id}: ya es Tested By — omitido")
        return True

    if dry:
        print(f"    [dry-run] #{regresion_id}: quitar Related(#{cp_id}) idx={idx_related}, agregar Tested By")
        return True

    if idx_related is not None:
        r1 = requests.patch(f"{BASE}/_apis/wit/workitems/{regresion_id}?api-version={API}",
                            headers=_h(True), json=[{"op": "remove", "path": f"/relations/{idx_related}"}], timeout=20)
        if r1.status_code not in (200, 201):
            print(f"    [ERROR quitando Related] #{regresion_id}->#{cp_id}: {r1.text[:200]}")
            return False

    if not ya_tested_by:
        r2 = requests.patch(f"{BASE}/_apis/wit/workitems/{regresion_id}?api-version={API}",
                            headers=_h(True), json=[{"op": "add", "path": "/relations/-", "value": {
                                "rel": REL_TESTEDBY,
                                "url": f"{BASE}/_apis/wit/workItems/{cp_id}",
                            }}], timeout=20)
        ok = r2.status_code in (200, 201)
        print(f"    {'[OK]' if ok else '[ERROR] ' + r2.text[:200]} #{regresion_id} Tested By -> #{cp_id}")
        return ok
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Convertir Related -> Tested By en las Regresiones\n")

    total = 0
    for regresion_id, cps in REGRESIONES.items():
        print("=" * 70)
        print(f"Regresión #{regresion_id} — {len(cps)} Casos de prueba")
        print("=" * 70)
        for cp_id in cps:
            ok = convertir(regresion_id, cp_id, dry)
            if ok:
                total += 1

    print()
    print(f"Total procesados: {total}")


if __name__ == "__main__":
    main()
