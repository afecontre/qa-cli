# -*- coding: utf-8 -*-
"""Verifica que los relations padre-hijo de las Tareas nuevas quedaron bien. READ-ONLY."""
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

for wid in [1234875, 1234876, 1234617, 1234615]:
    wi = get_wi(wid)
    print("=" * 70)
    if not wi:
        print(f"[{wid}] NO ENCONTRADO"); continue
    f = wi["fields"]
    print(f"[{wid}] {f.get('System.WorkItemType')} | Estado: {f.get('System.State')} | {f.get('System.Title')}")
    print(f"  Area: {f.get('System.AreaPath')}")
    print(f"  Iter: {f.get('System.IterationPath')}")
    for rel in (wi.get("relations") or []):
        print(f"  rel: {rel.get('rel')} -> {rel.get('url').split('/')[-1]}")
