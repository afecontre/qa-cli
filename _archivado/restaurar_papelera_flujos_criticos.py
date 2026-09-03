# -*- coding: utf-8 -*-
"""
restaurar_papelera_flujos_criticos.py — Restaura de la papelera de reciclaje
7 work items borrados por Andres Ricardo Bolivar Zamudio (14 y 18 de agosto
2026) que parecen ser la causa de que el gate 'Critical Flows' del pipeline
ya no encuentre nada documentado:

  - Epica  #1233090 "Flujos Criticos de Negocio SIIFA"        (borrado 14-ago)
  - Historia #1233098 "Flujo critico - Ciclo devolucion factura" (borrado 14-ago)
  - Historia #1233811 "Documentacion... Gherkin - EPS MOD 1"   (borrado 18-ago)
  - Historia #1233813 "Documentacion... Gherkin - EPS MOD 2"   (borrado 18-ago)
  - Historia #1233805 "Documentacion... Gherkin - EPS MOD 3"   (borrado 18-ago)
  - Historia #1233808 "Documentacion... Gherkin - EPS MOD 4"   (borrado 18-ago)
  - Feature  #1225184 "ARL - MOD 1 - FASE 1 (Contratacion)"     (borrado 18-ago)

No se fabrica ni modifica contenido, solo se revierte el borrado (isDeleted=false).

Uso:
    . .\\set_env.ps1
    py restaurar_papelera_flujos_criticos.py            # dry-run
    py restaurar_papelera_flujos_criticos.py --apply    # aplica de verdad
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
        h["Content-Type"] = "application/json"
    return h


IDS = [1233090, 1233098, 1233811, 1233813, 1233805, 1233808, 1225184]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Restaurar work items de la papelera\n")

    for wid in IDS:
        r = requests.get(f"{BASE}/_apis/wit/recyclebin/{wid}?api-version={API}", headers=_h(), timeout=15)
        if r.status_code != 200:
            print(f"#{wid}  [SKIP] no esta en la papelera ({r.status_code})")
            continue
        info = r.json()
        print(f"#{wid}  {info.get('type')} {info.get('name')!r}  borrado={info.get('deletedDate')}")
        if dry:
            print("  [dry-run] no se restaura")
            continue
        r2 = requests.patch(
            f"{BASE}/_apis/wit/recyclebin/{wid}?api-version={API}",
            headers=_h(True),
            json={"isDeleted": False},
            timeout=20,
        )
        ok = r2.status_code in (200, 201)
        print(f"  {'[OK] restaurado' if ok else '[ERROR] ' + r2.text[:250]}")


if __name__ == "__main__":
    main()
