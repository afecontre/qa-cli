# -*- coding: utf-8 -*-
"""corregir_titulo_plan.py - Renombra un Plan de Pruebas ya creado para
incluir el nombre del modulo (Feature padre), sin borrar ni recrear nada.
Uso: py corregir_titulo_plan.py <ID_work_item> "<Titulo nuevo>"
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

wid = sys.argv[1]
nuevo_titulo = sys.argv[2]

url = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
ops = [{"op": "add", "path": "/fields/System.Title", "value": nuevo_titulo}]

print(f"Work item: #{wid}")
print(f"Nuevo titulo: {nuevo_titulo}")
if input("Confirmar renombrar? (si/no): ").strip().lower() not in ("si", "sí", "s"):
    print("[CANCELADO]")
    sys.exit(0)

r = requests.patch(url, headers=h_patch(), json=ops, timeout=15)
if r.status_code in (200, 201):
    print(f"[OK] Titulo actualizado: #{wid}")
else:
    print(f"[ERROR] {r.status_code}: {r.text[:400]}")