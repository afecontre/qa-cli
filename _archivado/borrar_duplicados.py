# -*- coding: utf-8 -*-
"""borrar_duplicados.py - Borra work items especificos (van a la Papelera de
reciclaje de ADO, recuperables por un tiempo - NO es destruccion permanente).
Pide confirmacion explicita, uno por uno, antes de borrar cada ID.

Uso: py borrar_duplicados.py <ID1> <ID2> ...
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

for wid in sys.argv[1:]:
    url_get = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
    r = requests.get(url_get, headers=h_json(), timeout=15)
    if r.status_code != 200:
        print(f"[SKIP] #{wid}: no se pudo leer ({r.status_code})")
        continue
    f_ = r.json()["fields"]
    print(f"\n#{wid} [{f_.get('System.WorkItemType')}] {f_.get('System.Title')}")
    print(f"  Estado: {f_.get('System.State')}")

    resp = input(f"  Borrar #{wid}? Va a la Papelera de reciclaje de ADO (recuperable). (si/no): ").strip().lower()
    if resp not in ("si", "sí", "s"):
        print(f"  [OMITIDO] #{wid}")
        continue

    url_del = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
    r2 = requests.delete(url_del, headers=h_json(), timeout=15)
    if r2.status_code in (200, 204):
        print(f"  [OK] #{wid} enviado a la Papelera de reciclaje")
    else:
        print(f"  [ERROR] {r2.status_code}: {r2.text[:300]}")