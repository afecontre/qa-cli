# -*- coding: utf-8 -*-
"""Diagnostico READ-ONLY complementario: detalle de campos/relations necesarios
para armar el script de correccion de taxonomia. No modifica nada."""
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

def get_wi(wid, expand=True):
    q = "?%24expand=relations&" if expand else "?"
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}{q}api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

IDS = [1096609, 1234615, 1234616, 1234617, 1234569, 1234568, 1096655, 1096652,
       1230318, 1150491, 1233812, 1233803]

for wid in IDS:
    wi = get_wi(wid)
    print("=" * 70)
    if not wi:
        print(f"[{wid}] NO ENCONTRADO")
        continue
    f = wi["fields"]
    print(f"[{wid}] {f.get('System.WorkItemType')} | {f.get('System.State')} | {f.get('System.Title')}")
    print(f"  Area: {f.get('System.AreaPath')}")
    print(f"  Iter: {f.get('System.IterationPath')}")
    print(f"  Tags: {f.get('System.Tags')}")
    for rel in (wi.get("relations") or []):
        print(f"  rel[{(wi.get('relations') or []).index(rel)}]: {rel.get('rel')} -> {rel.get('url')}")

print("=" * 70)
print("Buscar Riesgo duplicado sin '- Copy' (mismo texto base)")
q = """SELECT [System.Id],[System.Title],[System.State] FROM WorkItems
WHERE [System.TeamProject] = @project AND [System.WorkItemType] = 'Riesgo'
AND [System.Title] CONTAINS 'Demoras en ejecución interna'"""
r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
res = r.json() if r.status_code == 200 else {}
ids = [x["id"] for x in res.get("workItems", [])]
if ids:
    r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids)}&api-version={API}", headers=_h(), timeout=15)
    for w in r2.json().get("value", []):
        ff = w["fields"]
        print(f"  [{w['id']}] ({ff.get('System.State')}) {ff.get('System.Title')}")
else:
    print("  ninguno encontrado")
