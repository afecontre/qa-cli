# -*- coding: utf-8 -*-
"""Dump completo de fields de un item plantilla, para clonar su esquema. READ-ONLY."""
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

for wid in [1233803, 1233812]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(), timeout=15)
    wi = r.json()
    print("=" * 70)
    print(f"[{wid}] campos completos:")
    for k, v in wi["fields"].items():
        if k.startswith("System.") or k.startswith("Microsoft.VSTS") or k.startswith("Custom."):
            vs = str(v)
            print(f"  {k} = {vs[:200]}")
