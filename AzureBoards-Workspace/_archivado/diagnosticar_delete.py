# -*- coding: utf-8 -*-
"""diagnosticar_delete.py - Intenta borrar UN work item y muestra la
respuesta COMPLETA (status + headers + body), para diagnosticar por que
un DELETE "exitoso" no lo esta borrando de verdad.
Uso: py diagnosticar_delete.py <ID>
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def token():
    return base64.b64encode(f":{PAT}".encode()).decode()

wid = sys.argv[1]

print("=== Estado ANTES del delete ===")
r0 = requests.get(f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
                  headers={"Authorization": f"Basic {token()}"}, timeout=15)
print(f"GET status: {r0.status_code}")

print("\n=== Intentando DELETE (sin Content-Type, solo Authorization) ===")
url_del = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
r1 = requests.delete(url_del, headers={"Authorization": f"Basic {token()}"}, timeout=15)
print(f"DELETE status: {r1.status_code}")
print(f"DELETE headers: {dict(r1.headers)}")
print(f"DELETE body:\n{r1.text[:1000]}")

print("\n=== Estado DESPUES del delete (GET normal) ===")
r2 = requests.get(f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
                  headers={"Authorization": f"Basic {token()}"}, timeout=15)
print(f"GET status: {r2.status_code}")
if r2.status_code == 200:
    print(f"Sigue existiendo. Estado: {r2.json()['fields'].get('System.State')}")

print("\n=== Buscando en la Papelera de reciclaje ===")
url_bin = f"{BASE}/{PROJ}/_apis/wit/recyclebin/{wid}?api-version=7.1"
r3 = requests.get(url_bin, headers={"Authorization": f"Basic {token()}"}, timeout=15)
print(f"Recycle bin status: {r3.status_code}")
print(f"Recycle bin body:\n{r3.text[:500]}")