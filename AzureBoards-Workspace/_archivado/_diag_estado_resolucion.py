# -*- coding: utf-8 -*-
"""Busca el valor valido de 'Estado Resolucion' viendo una Historia ya Cerrada. READ-ONLY."""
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

q = """SELECT [System.Id],[System.Title] FROM WorkItems
WHERE [System.TeamProject] = @project AND [System.WorkItemType] = 'Historia'
AND [System.State] = 'Cerrado'"""
r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
res = r.json() if r.status_code == 200 else {}
ids = [x["id"] for x in res.get("workItems", [])][:5]
print(f"Historias Cerrado encontradas: {len(res.get('workItems', []))} (mostrando hasta 5)")
if ids:
    r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids)}&api-version={API}", headers=_h(), timeout=15)
    for w in r2.json().get("value", []):
        f = w["fields"]
        print(f"  [{w['id']}] {f.get('System.Title','')[:50]}")
        print(f"    Estado Resolucion = {f.get('Custom.2d56f0ee-ac95-4e05-893f-1b44cea1352d')}")
else:
    print("  ninguna — consultar los valores permitidos del campo directamente")
    r3 = requests.get(f"{BASE}/_apis/wit/fields/Custom.2d56f0ee-ac95-4e05-893f-1b44cea1352d?api-version={API}", headers=_h(), timeout=15)
    print(r3.status_code, r3.text[:800])
