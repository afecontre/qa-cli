# -*- coding: utf-8 -*-
"""ver_valores_permitidos.py - Consulta los valores permitidos (picklist) de
un campo custom para un tipo de work item, directo de la API de ADO.
Uso: py ver_valores_permitidos.py <TipoWorkItem> <NombreReferenciaCampo>
Ejemplo: py ver_valores_permitidos.py Historia Custom.TipodeHistoria
"""
import requests, base64, os, sys, json, urllib.parse
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

tipo_wi = sys.argv[1]
campo_ref = sys.argv[2]
tipo_encoded = urllib.parse.quote(tipo_wi)

url = f"{BASE}/{PROJ}/_apis/wit/workitemtypes/{tipo_encoded}/fields/{campo_ref}?api-version=7.1"
r = requests.get(url, headers=h(), timeout=15)

if r.status_code != 200:
    print(f"[ERROR] {r.status_code}: {r.text[:300]}")
    print(f"\n  Verifica el nombre exacto del tipo de work item (ej. 'Historia', 'Historia Técnica').")
    sys.exit(1)

data = r.json()
print(f"\nCampo: {data.get('referenceName')} ({data.get('name')})")
print(f"Requerido: {data.get('required')}")
valores = data.get("allowedValues", [])
if valores:
    print(f"\nValores permitidos ({len(valores)}):")
    for v in valores:
        print(f"  - {v}")
else:
    print("\n(Sin lista de valores restringida a nivel de este tipo - puede ser libre o global)")
    print("Intentando consulta global del campo...")
    url2 = f"{BASE}/{PROJ}/_apis/wit/fields/{campo_ref}?api-version=7.1"
    r2 = requests.get(url2, headers=h(), timeout=15)
    if r2.status_code == 200:
        print(json.dumps(r2.json(), indent=2, ensure_ascii=False))