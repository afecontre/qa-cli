# -*- coding: utf-8 -*-
"""ver_clasificacion_tcs.py - Trae Nivel de Prueba y Tipo de Ejecucion REALES
(campos de ADO) de una lista de TCs, para armar la tabla ESTRATEGIA del
Plan de Pruebas sin adivinar Manual/Automatizada.
Uso: py ver_clasificacion_tcs.py <ID1> <ID2> ...
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

CAMPO_TIPO_EJECUCION = "Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390"
CAMPO_NIVEL_PRUEBA = "Custom.Niveldeprueba"

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

ids = sys.argv[1:]
lote = ",".join(ids)
fields = f"System.Title,System.State,{CAMPO_NIVEL_PRUEBA},{CAMPO_TIPO_EJECUCION}"
url = (f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}"
       f"&fields={fields}&api-version=7.1")
r = requests.get(url, headers=h(), timeout=30)
if r.status_code != 200:
    print(f"[ERROR] {r.status_code}: {r.text[:200]}")
    sys.exit(1)

items = r.json().get("value", [])
resumen = {"Manual": [], "Automatizada": [], "(sin clasificar)": []}

print(f"\n{'ID':<10}{'Nivel Prueba':<20}{'Tipo Ejecucion':<18}{'Titulo':<50}")
print("-" * 98)
for it in items:
    f_ = it["fields"]
    nivel = f_.get(CAMPO_NIVEL_PRUEBA, "-")
    ejec = f_.get(CAMPO_TIPO_EJECUCION, "(sin clasificar)")
    titulo = f_.get("System.Title", "")[:48]
    print(f"{it['id']:<10}{nivel:<20}{ejec:<18}{titulo:<50}")
    resumen.setdefault(ejec, []).append(it["id"])

print(f"\n{'='*40}\nRESUMEN\n{'='*40}")
for k, v in resumen.items():
    if v:
        print(f"  {k}: {len(v)} -> {v}")