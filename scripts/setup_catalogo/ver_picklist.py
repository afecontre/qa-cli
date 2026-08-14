# -*- coding: utf-8 -*-
"""ver_picklist.py - Consulta la lista completa de valores de un picklist
por su ID (a nivel de organizacion, no de proyecto).
Uso: py ver_picklist.py <picklistId>
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG = CONFIG["organization"]
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

picklist_id = sys.argv[1]
url = f"https://dev.azure.com/{ORG}/_apis/work/processes/lists/{picklist_id}?api-version=7.1"
r = requests.get(url, headers=h(), timeout=15)

if r.status_code != 200:
    print(f"[ERROR] {r.status_code}: {r.text[:300]}")
    sys.exit(1)

data = r.json()
print(f"\nPicklist: {data.get('name')}")
print(f"Tipo de dato: {data.get('type')}")
print(f"\nValores ({len(data.get('items', []))}):")
for v in data.get("items", []):
    print(f"  - {v}")