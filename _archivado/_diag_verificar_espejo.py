# -*- coding: utf-8 -*-
"""Verifica que las 26 Tareas espejo quedaron creadas con sus Casos de prueba
como hijos reales, y que las Historias originales ya no los tienen. READ-ONLY."""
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

def get_wi(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

def hijos(wi):
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
            if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]

wi_feat = get_wi(1234617)
tareas = hijos(wi_feat)
print(f"Feature [1234617] tiene {len(tareas)} hijos: {tareas}")

r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in tareas)}&%24expand=relations&api-version={API}", headers=_h(), timeout=20)
total_cp = 0
for w in r.json().get("value", []):
    f = w["fields"]
    cps = [rr["url"].split("/")[-1] for rr in (w.get("relations") or []) if rr.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    total_cp += len(cps)
    print(f"  [{w['id']}] {f.get('System.Title','')[:55]:<55} -> {len(cps)} CP: {cps}")

print(f"\nTotal Casos de prueba colgando de las Tareas de [1234617]: {total_cp}")

print()
print("Verificar que 2-3 Historias originales ya NO tienen hijos:")
for hid in [1233776, 1233099, 1233692]:
    wi = get_wi(hid)
    h = hijos(wi) if wi else None
    print(f"  Historia [{hid}]: hijos ahora = {h}")
