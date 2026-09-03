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

def get_wi(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

def hijos(wi):
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or []) if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]

total = 0
for rid in [1234867, 1234971, 1234972, 1234973, 1234974, 1233809]:
    wi = get_wi(rid)
    h = hijos(wi)
    print(f"Regresión #{rid}: {len(h)} hijos")
    total += len(h)
print(f"\nTotal hijos entre las 6 regresiones: {total}")
