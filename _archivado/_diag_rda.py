# -*- coding: utf-8 -*-
"""Ubica la Epica/Features de RDA que aparecen en la captura del usuario. READ-ONLY."""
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

def wiql(q):
    r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
    return r.json() if r.status_code == 200 else {"error": r.text[:300]}

def get_varios(ids):
    if not ids: return []
    r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids)}&api-version={API}", headers=_h(), timeout=20)
    return r.json().get("value", []) if r.status_code == 200 else []

print("="*70)
print("1. Epicas 'Flujos Criticos de Negocio' (todas, cualquier variante)")
print("="*70)
q = """SELECT [System.Id],[System.Title],[System.AreaPath] FROM WorkItems
WHERE [System.TeamProject] = @project AND [System.WorkItemType] = 'Épica'
AND [System.Title] CONTAINS 'Flujos Criticos de Negocio'"""
res = wiql(q)
ids = [x["id"] for x in res.get("workItems", [])]
for w in get_varios(ids):
    f = w["fields"]
    print(f"  [{w['id']}] ({f.get('System.State')}) area={f.get('System.AreaPath')} | {f.get('System.Title')}")

print()
print("="*70)
print("2. Features '1102-Flujos criticos -RDA' y 'Regresion 2026'")
print("="*70)
for kw in ["1102-Flujos", "Regresion 2026", "RDA"]:
    q2 = f"""SELECT [System.Id],[System.Title],[System.WorkItemType],[System.AreaPath] FROM WorkItems
    WHERE [System.TeamProject] = @project AND [System.Title] CONTAINS '{kw}'"""
    res2 = wiql(q2)
    ids2 = [x["id"] for x in res2.get("workItems", [])][:20]
    print(f"\n  '{kw}': {len(res2.get('workItems', []))} resultados")
    for w in get_varios(ids2):
        f = w["fields"]
        print(f"    [{w['id']}] {f.get('System.WorkItemType','?'):<14} ({f.get('System.State',''):<10}) area={f.get('System.AreaPath','')[:40]:<40} | {f.get('System.Title','')[:55]}")
