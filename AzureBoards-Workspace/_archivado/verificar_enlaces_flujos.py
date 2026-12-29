# -*- coding: utf-8 -*-
"""verificar_enlaces_flujos.py - Verifica cuantos enlaces Related (TCs/bugs)
tiene CADA uno de los Flujos Criticos ya creados, con certeza real (no
confiando en lo que reporto el script de creacion).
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

FLUJOS = [
    # Facturas (10 originales)
    1233098, 1233099, 1233100, 1233358, 1233394,
    1233400, 1233404, 1233409, 1233411, 1233413,
    # EPS MOD2 (2)
    1233682, 1233683,
    # Contratación ARL (4)
    1233684, 1233685, 1233686, 1233687,
    # Contratación EPS (5)
    1233688, 1233689, 1233690, 1233691, 1233692,
]

print(f"\n{'='*70}\nVERIFICACION DE ENLACES - 21 Flujos Criticos\n{'='*70}")
total_general = 0
for wid in FLUJOS:
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h(), timeout=15)
    if r.status_code != 200:
        print(f"#{wid} -> [ERROR] {r.status_code}")
        continue
    d = r.json()
    titulo = d["fields"].get("System.Title", "")
    related = [rel for rel in d.get("relations", []) if rel.get("rel") == "System.LinkTypes.Related"]
    total_general += len(related)
    marca = "OK" if related else "SIN ENLACES - REVISAR"
    print(f"#{wid} [{marca}] {len(related)} enlaces - {titulo[:60]}")

print(f"\nTOTAL de enlaces TC/bug en los 21 flujos: {total_general}")