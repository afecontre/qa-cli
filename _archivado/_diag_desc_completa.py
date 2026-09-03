# -*- coding: utf-8 -*-
"""Dump completo (sin truncar) de Description para evaluar si se puede reformatear
a Gherkin sin inventar contenido. READ-ONLY."""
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
    return re.sub(r"<[^>]+>", "\n", html or "").replace("&nbsp;", " ")

for wid in [1113370, 1113366, 1113358, 1033249, 1033016, 1033017]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(), timeout=15)
    wi = r.json()
    f = wi.get("fields", {})
    print("=" * 78)
    print(f"[{wid}] {f.get('System.WorkItemType')} | {f.get('System.Title')}")
    print(limpiar(f.get("System.Description", "")))
