# -*- coding: utf-8 -*-
"""Verifica si hay evidencia como Hyperlink/comentario en vez de adjunto directo. READ-ONLY."""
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

for wid in [1113370, 1113366, 1113358, 1033249, 1033242, 1042843]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=all&api-version={API}", headers=_h(), timeout=15)
    wi = r.json()
    rels = wi.get("relations") or []
    print(f"[{wid}] relations: {[(r.get('rel')) for r in rels]}")
    rc = requests.get(f"{BASE}/_apis/wit/workitems/{wid}/comments?api-version=7.1-preview.4", headers=_h(), timeout=15)
    if rc.status_code == 200:
        coms = rc.json().get("comments", [])
        print(f"   comentarios: {len(coms)}")
        for c in coms[:3]:
            print("    -", (c.get("text") or "")[:150])
    else:
        print("   comentarios: no disponible", rc.status_code)
