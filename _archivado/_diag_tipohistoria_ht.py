# -*- coding: utf-8 -*-
"""Busca el valor de Custom.TipodeHistoria en otras 'Historia tecnica' ya diligenciadas. READ-ONLY."""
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
WHERE [System.TeamProject] = @project AND [System.WorkItemType] = 'Historia técnica'
AND [System.AreaPath] UNDER 'Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA'"""
r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
res = r.json() if r.status_code == 200 else {"error": r.text[:300]}
ids = [x["id"] for x in res.get("workItems", [])][:15]
print(f"Historia tecnica encontradas: {len(res.get('workItems', []))}")
if ids:
    r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids)}&api-version={API}", headers=_h(), timeout=15)
    for w in r2.json().get("value", []):
        f = w["fields"]
        print(f"  [{w['id']}] TipodeHistoria={f.get('Custom.TipodeHistoria')} | {f.get('System.Title','')[:50]}")

# valores permitidos segun el tipo
r3 = requests.get(f"{BASE}/_apis/wit/workitemtypes/Historia%20técnica/fields/Custom.TipodeHistoria?api-version={API}", headers=_h(), timeout=15)
print()
print("Definicion campo:", r3.status_code, r3.text[:500])
