# -*- coding: utf-8 -*-
"""ver_hijos_multiples.py - Ve los hijos directos de varios work items a la
vez, sin depender de escapes complicados en PowerShell.
Uso: py ver_hijos_multiples.py <ID1> <ID2> ...
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

for wid in sys.argv[1:]:
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h(), timeout=15)
    if r.status_code != 200:
        print(f"{wid} -> [ERROR] {r.status_code}: {r.text[:150]}")
        continue
    hijos = [rel["url"].rsplit("/", 1)[-1] for rel in r.json().get("relations", [])
             if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    print(f"{wid} -> hijos: {hijos}")