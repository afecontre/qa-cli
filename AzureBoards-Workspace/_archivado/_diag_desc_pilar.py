# -*- coding: utf-8 -*-
"""Trae Description/AcceptanceCriteria/hijos de las Features del Pilar Estrategia
de pruebas a las que estan atados los Flujos Criticos. READ-ONLY."""
import os, base64, requests, json, io, sys, re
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

def limpiar(html):
    return re.sub(r"<[^>]+>", " ", html or "").replace("&nbsp;", " ").strip()

def get_wi(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

def get_varios(ids):
    if not ids: return []
    r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids)}&api-version={API}", headers=_h(), timeout=20)
    return r.json().get("value", []) if r.status_code == 200 else []

FEATURES_PILAR = [1229897, 1229893, 1229913, 1229900, 1225184, 1229904]

for fid in FEATURES_PILAR:
    wi = get_wi(fid)
    print("=" * 78)
    if not wi:
        print(f"[{fid}] NO ENCONTRADO"); continue
    f = wi["fields"]
    print(f"[{fid}] {f.get('System.WorkItemType')} | {f.get('System.Title')}")
    desc = limpiar(f.get("System.Description",""))
    acc = limpiar(f.get("Microsoft.VSTS.Common.AcceptanceCriteria",""))
    print(f"  Description: {desc[:400] if desc else '(vacio)'}")
    print(f"  AcceptanceCriteria: {acc[:300] if acc else '(vacio)'}")
    hijos_ids = [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or []) if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    hijos = get_varios(hijos_ids)
    hijos.sort(key=lambda w: w["id"])
    print(f"  Hijos ({len(hijos)}):")
    for h in hijos:
        hf = h["fields"]
        print(f"    [{h['id']}] {hf.get('System.WorkItemType'):<10} {hf.get('System.Title','')[:60]}")
