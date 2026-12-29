# -*- coding: utf-8 -*-
"""ver_tipos_ids.py - Ve el tipo + titulo de una lista de IDs, agrupados
por el ID del padre que los origino (para leer resultados de
ver_hijos_multiples.py de forma organizada).
Uso: py ver_tipos_ids.py <ID1> <ID2> ...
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

ids = sys.argv[1:]
lote = ",".join(ids)
url = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&fields=System.Title,System.WorkItemType&api-version=7.1"
r = requests.get(url, headers=h(), timeout=30)
if r.status_code != 200:
    sys.exit(f"[ERROR] {r.status_code}: {r.text[:300]}")

for it in sorted(r.json()["value"], key=lambda x: x["id"]):
    f_ = it["fields"]
    print(f"#{it['id']} [{f_.get('System.WorkItemType')}] {f_.get('System.Title')}")