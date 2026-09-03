# -*- coding: utf-8 -*-
"""Prueba PATCH de estado en un item de prueba para ver el error completo. READ-ONLY salvo el intento fallido esperado."""
import os, base64, requests, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

def _h(patch=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {tok}"}
    h["Content-Type"] = "application/json-patch+json" if patch else "application/json"
    return h

r = requests.patch(f"{BASE}/_apis/wit/workitems/1234609?api-version={API}",
                    headers=_h(True),
                    json=[{"op": "add", "path": "/fields/System.State", "value": "Cerrado"}],
                    timeout=20)
print(r.status_code)
print(r.text[:1500])
