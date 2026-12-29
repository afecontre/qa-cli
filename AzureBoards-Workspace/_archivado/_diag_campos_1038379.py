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

r = requests.get(f"{BASE}/_apis/wit/workitems/1038379?api-version={API}", headers=_h(), timeout=15)
wi = r.json()
print("Campos vacios/None de #1038379:")
for k, v in wi["fields"].items():
    if v in (None, "", []):
        print(f"  {k} = {v!r}")
print()
print("Campos con valor:")
for k, v in wi["fields"].items():
    if v not in (None, "", []) and (k.startswith("Custom.") or k in ("System.Tags","System.AssignedTo")):
        print(f"  {k} = {str(v)[:120]}")

# Comparar contra otra Historia tecnica cerrada SIN reporte de incumplimiento (ej hermano 1042843 es hijo de esta)
print()
print("Hijos de 1038379:")
r2 = requests.get(f"{BASE}/_apis/wit/workitems/1038379?%24expand=relations&api-version={API}", headers=_h(), timeout=15)
for rel in (r2.json().get("relations") or []):
    if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
        print("  hijo:", rel["url"].split("/")[-1])
