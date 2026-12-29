# -*- coding: utf-8 -*-
"""ver_titulos_historias.py - Imprime SOLO titulo + ID de las Historias y
Historias tecnicas de un modulo, directo por consola (nada de archivos,
para evitar los problemas de transmision de hoy).
Uso: py ver_titulos_historias.py <ID_proyecto>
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

def obtener_varios(ids):
    if not ids:
        return []
    todos = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        url = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&fields=System.Title,System.WorkItemType&api-version=7.1"
        r = requests.get(url, headers=h(), timeout=30)
        if r.status_code == 200:
            todos.extend(r.json().get("value", []))
    return todos

proyecto_id = sys.argv[1]
inv_path = f"inventario_completo_{proyecto_id}.json"
if not os.path.exists(inv_path):
    sys.exit(f"[ERROR] No existe {inv_path}. Corre antes ver_inventario_completo.py {proyecto_id}")

with open(inv_path, encoding="utf-8") as f:
    inv = json.load(f)

ids = inv["ids_por_tipo"].get("Historia", []) + inv["ids_por_tipo"].get("Historia técnica", [])
items = obtener_varios(ids)

print(f"\n{'='*70}\nTitulos de Historia/HT en #{proyecto_id} ({len(items)})\n{'='*70}")
for it in sorted(items, key=lambda x: x["id"]):
    f_ = it["fields"]
    print(f"#{it['id']} [{f_.get('System.WorkItemType')}] {f_.get('System.Title')}")