# -*- coding: utf-8 -*-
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

q = """SELECT [System.Id],[System.Title],[System.State] FROM WorkItems
WHERE [System.TeamProject] = @project AND [System.WorkItemType] = 'Historia'
AND [System.State] <> 'New'"""
r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
res = r.json() if r.status_code == 200 else {"error": r.text[:300]}
ids = [x["id"] for x in res.get("workItems", [])]
print(f"Historias con estado <> New en TODO el proyecto: {len(ids)}")
if ids:
    r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids[:80])}&api-version={API}", headers=_h(), timeout=15)
    estados = {}
    for w in r2.json().get("value", []):
        f = w["fields"]
        estados.setdefault(f.get("System.State"), 0)
        estados[f.get("System.State")] += 1
    print(estados)
    # mostrar un ejemplo de cada estado
    ejemplos = {}
    for w in r2.json().get("value", []):
        f = w["fields"]
        est = f.get("System.State")
        if est not in ejemplos:
            ejemplos[est] = w["id"]
    for est, wid in ejemplos.items():
        print(f"  ejemplo estado '{est}': #{wid}")
