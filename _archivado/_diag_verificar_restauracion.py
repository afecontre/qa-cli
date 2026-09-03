# -*- coding: utf-8 -*-
"""Verifica que las Historias restauradas quedaron con su Feature padre original
intacta. READ-ONLY."""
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

IDS = [1233098, 1233776, 1233099, 1233682, 1233692]
r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in IDS)}&%24expand=relations&api-version={API}", headers=_h(), timeout=20)
print("status:", r.status_code)
if r.status_code != 200:
    print(r.text[:500])
for w in r.json().get("value", []):
    f = w["fields"]
    padre = next((rr["url"].split("/")[-1] for rr in (w.get("relations") or []) if rr.get("rel") == "System.LinkTypes.Hierarchy-Reverse"), None)
    print(f"[{w['id']}] Estado={f.get('System.State')} | Padre={padre} | {f.get('System.Title','')[:50]}")
