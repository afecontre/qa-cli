# -*- coding: utf-8 -*-
"""Prueba la transicion de estado paso a paso (posible workflow con pasos obligatorios).
Los intentos fallidos (400) no modifican nada."""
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

wid = 1234609
for val in ["Certificado", "En progreso", "Disponible pruebas", "En pruebas", "Planeado"]:
    ops = [{"op": "add", "path": "/fields/System.State", "value": val}]
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    print(f"{val}: {r.status_code}")
    if r.status_code not in (200, 201):
        print("  ", r.text[:400])
