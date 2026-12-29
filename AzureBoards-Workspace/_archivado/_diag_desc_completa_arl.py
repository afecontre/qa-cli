# -*- coding: utf-8 -*-
"""Texto completo sin truncar de las Historias/Tareas de Documentacion Gherkin
de ARL MOD1 y ARL MOD2. READ-ONLY."""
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

for wid in [1230318, 1233801]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(), timeout=15)
    wi = r.json()
    f = wi.get("fields", {})
    print("=" * 80)
    print(f"[{wid}] {f.get('System.Title')}")
    print("-" * 80)
    print("DESCRIPTION:")
    print(limpiar(f.get("System.Description","")))
    print("-" * 80)
    print("ACCEPTANCE CRITERIA:")
    print(limpiar(f.get("Microsoft.VSTS.Common.AcceptanceCriteria","")))
