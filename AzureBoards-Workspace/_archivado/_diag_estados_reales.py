# -*- coding: utf-8 -*-
"""Ve que estados usan realmente las Historias de esta area (no el catalogo generico del tipo)."""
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
WHERE [System.TeamProject] = @project
AND [System.AreaPath] UNDER 'Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA'
AND [System.State] <> 'New'
ORDER BY [System.State]"""
r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
res = r.json() if r.status_code == 200 else {"error": r.text[:300]}
ids = [x["id"] for x in res.get("workItems", [])]
print(f"Items con estado <> New en el area SIIFA: {len(ids)}")
if ids:
    r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids[:50])}&api-version={API}", headers=_h(), timeout=15)
    estados = {}
    for w in r2.json().get("value", []):
        f = w["fields"]
        estados.setdefault(f.get("System.State"), []).append((w["id"], f.get("System.WorkItemType"), f.get("System.Title","")[:40]))
    for est, items in estados.items():
        print(f"\n  Estado '{est}' ({len(items)} items):")
        for i, t, ti in items[:5]:
            print(f"    [{i}] {t}: {ti}")
