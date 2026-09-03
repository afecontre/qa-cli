# -*- coding: utf-8 -*-
"""Restaura desde la papelera de reciclaje las 26 Historias 'Flujo critico - ...'
que fueron borradas por accidente. No se toca nada mas (los Casos de prueba y
las Tareas espejo en 1234617 se quedan donde estan, esto solo trae de vuelta
las Historias originales para no perder la trazabilidad Flujo <-> HU)."""
import os, base64, requests, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

def _h():
    tok = base64.b64encode(f":{pat}".encode()).decode()
    return {"Authorization": f"Basic {tok}", "Content-Type": "application/json"}

IDS_FC = [1233098, 1233776, 1233777, 1233778, 1233779, 1233099, 1233100, 1233394,
          1233400, 1233404, 1233409, 1233411, 1233413, 1233358, 1233780, 1233781,
          1233682, 1233683, 1233684, 1233685, 1233686, 1233687, 1233688, 1233689,
          1233690, 1233691, 1233692]

ok, err = 0, 0
for wid in IDS_FC:
    r = requests.patch(f"{BASE}/_apis/wit/recyclebin/{wid}?api-version={API}",
                       headers=_h(), json={"isDeleted": False}, timeout=20)
    if r.status_code in (200, 201):
        print(f"  [OK] restaurado #{wid}")
        ok += 1
    else:
        print(f"  [ERROR] #{wid}: {r.status_code} {r.text[:200]}")
        err += 1

print(f"\nRestaurados: {ok}/{len(IDS_FC)}  Errores: {err}")
