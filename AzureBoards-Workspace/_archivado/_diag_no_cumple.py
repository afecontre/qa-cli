# -*- coding: utf-8 -*-
"""Inspecciona los workitems reportados como 'no_cumple' por la herramienta ALM
(Diligenciamiento / Evidencia / Redaccion). READ-ONLY."""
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
    q = "?%24expand=all&" if expand else "?"
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}{q}api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

IDS = [1038379, 1113370, 1113366, 1113358, 1033249, 1033242, 1042843]

for wid in IDS:
    wi = get_wi(wid)
    print("=" * 78)
    if not wi:
        print(f"[{wid}] NO ENCONTRADO / SIN ACCESO"); continue
    f = wi["fields"]
    print(f"[{wid}] {f.get('System.WorkItemType')} | Estado: {f.get('System.State')} | {f.get('System.Title')}")
    print(f"  Area: {f.get('System.AreaPath')}")
    print(f"  Iter: {f.get('System.IterationPath')}")
    print(f"  Tags: {f.get('System.Tags')}")
    print(f"  AssignedTo: {(f.get('System.AssignedTo') or {}).get('displayName')}")
    desc = f.get("System.Description", "") or ""
    print(f"  Description (len={len(desc)}): {desc[:300]}")
    acc = f.get("Microsoft.VSTS.Common.AcceptanceCriteria", "") or ""
    print(f"  AcceptanceCriteria (len={len(acc)}): {acc[:200]}")
    print(f"  Custom.TipodeHistoria: {f.get('Custom.TipodeHistoria')}")
    rels = wi.get("relations") or []
    adjuntos = [r for r in rels if r.get("rel") == "AttachedFile"]
    hijos = [r for r in rels if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    padres = [r for r in rels if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse"]
    print(f"  Adjuntos: {len(adjuntos)} | Hijos: {len(hijos)} | Padre: {[p['url'].split('/')[-1] for p in padres]}")
