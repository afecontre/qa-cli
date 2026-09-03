"""Verifica el estado exacto de [1096652] y [1096655] antes de tocar nada."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

for wid in [1096652, 1096655, 1233090]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version=7.1",
                     headers=h, timeout=15)
    if r.status_code != 200:
        print(f"[{wid}] HTTP {r.status_code}"); continue
    wi = r.json(); f = wi["fields"]
    print(f"\n[{wid}] {f.get('System.WorkItemType','?')}: {f.get('System.Title','')}")
    print(f"  AreaPath : {f.get('System.AreaPath','')}")
    print(f"  Iter     : {f.get('System.IterationPath','')}")
    print(f"  State    : {f.get('System.State','')}")
    print(f"  APM      : {f.get('Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14','N/A')}")
    rels = wi.get("relations") or []
    padre = [r2 for r2 in rels if r2.get("rel") == "System.LinkTypes.Hierarchy-Reverse"]
    hijos = [r2 for r2 in rels if r2.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    print(f"  Padre    : {[r2['url'].split('/')[-1] for r2 in padre]}")
    print(f"  Hijos    : {[r2['url'].split('/')[-1] for r2 in hijos[:5]]}")
