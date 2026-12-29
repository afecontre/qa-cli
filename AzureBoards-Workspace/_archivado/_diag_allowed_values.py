# -*- coding: utf-8 -*-
"""Valores permitidos de 'Estado Resolucion' para el tipo Historia. READ-ONLY."""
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

r = requests.get(f"{BASE}/_apis/wit/workitemtypes/Historia/fields/Custom.2d56f0ee-ac95-4e05-893f-1b44cea1352d?api-version={API}",
                  headers=_h(), timeout=15)
print(r.status_code)
print(json.dumps(r.json(), indent=2, ensure_ascii=False) if r.status_code == 200 else r.text[:800])
