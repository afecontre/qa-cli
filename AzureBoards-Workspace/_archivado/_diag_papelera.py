# -*- coding: utf-8 -*-
"""Revisa la papelera de reciclaje de Azure DevOps para ver si las Historias
de Flujos Criticos borradas todavia se pueden restaurar. READ-ONLY."""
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
    return {"Authorization": f"Basic {tok}"}

IDS_FC = [1233098, 1233776, 1233777, 1233778, 1233779, 1233099, 1233100, 1233394,
          1233400, 1233404, 1233409, 1233411, 1233413, 1233358, 1233780, 1233781,
          1233682, 1233683, 1233684, 1233685, 1233686, 1233687, 1233688, 1233689,
          1233690, 1233691, 1233692]

for wid in IDS_FC:
    r = requests.get(f"{BASE}/_apis/wit/recyclebin/{wid}?api-version={API}", headers=_h(), timeout=15)
    if r.status_code == 200:
        item = r.json()
        print(f"  [EN PAPELERA] [{wid}] {json.dumps(item, ensure_ascii=False)[:300]}")
    elif r.status_code == 404:
        print(f"  [{wid}] no esta en la papelera (sigue activo o nunca se borro)")
    else:
        print(f"  [{wid}] status {r.status_code}: {r.text[:150]}")
