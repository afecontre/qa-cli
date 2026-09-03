# -*- coding: utf-8 -*-
"""Prueba candidatos de 'Estado Resolucion' contra un item real hasta encontrar el valido.
Los intentos que fallan (400) no modifican nada."""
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

CANDIDATOS = ["Resuelto", "Completado", "Duplicado", "Obsoleto", "Rechazado",
              "Como se diseñó", "No aplica", "Diferido", "Cumplido", "Finalizado",
              "Cerrado", "Solucionado", "No Reproducible", "Aprobado"]

wid = 1234609
for val in CANDIDATOS:
    ops = [
        {"op": "add", "path": "/fields/System.State", "value": "Cerrado"},
        {"op": "add", "path": "/fields/Custom.2d56f0ee-ac95-4e05-893f-1b44cea1352d", "value": val},
    ]
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        print(f"OK con '{val}'")
        break
    else:
        msg = r.text
        # ver si el error sigue siendo por ese campo o ya es otro
        corto = "invalidListValue" in msg and "2d56f0ee" in msg
        print(f"  '{val}': {'sigue invalido' if corto else 'ERROR DISTINTO -> ' + msg[:200]}")
