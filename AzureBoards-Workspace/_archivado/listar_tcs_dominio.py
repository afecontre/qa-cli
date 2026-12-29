# -*- coding: utf-8 -*-
"""listar_tcs_dominio.py - Lista TCs y Features de un modulo para planificar flujos.
Uso: py listar_tcs_dominio.py <ID_proyecto>
"""
import requests, base64, os, sys, json, io

# fuerza UTF-8 en stdout para evitar UnicodeEncodeError en Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")

def headers():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def get_wis(ids, fields="System.Title,System.WorkItemType,System.State"):
    resultado = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        url = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&fields={fields}&api-version=7.1"
        r = requests.get(url, headers=headers(), timeout=30)
        if r.status_code == 200:
            resultado.extend(r.json().get("value", []))
    return resultado

if len(sys.argv) < 2:
    print("Uso: py listar_tcs_dominio.py <ID_proyecto>")
    sys.exit(1)

proyecto_id = int(sys.argv[1])
inv_file = f"inventario_completo_{proyecto_id}.json"
if not os.path.exists(inv_file):
    print(f"[ERROR] No existe {inv_file}")
    sys.exit(1)

inv = json.load(open(inv_file, encoding="utf-8"))
ids_tc  = inv["ids_por_tipo"].get("Caso de prueba", [])
ids_bug = inv["ids_por_tipo"].get("Bug", [])
ids_feat = inv["ids_por_tipo"].get("Feature", [])
ids_ht   = inv["ids_por_tipo"].get("Historia técnica", [])

print(f"\n{'='*70}")
print(f"DOMINIO #{proyecto_id} — FEATURES ({len(ids_feat)})")
print(f"{'='*70}")
for wi in get_wis(ids_feat):
    print(f"  #{wi['id']}  {wi['fields']['System.Title']}")

print(f"\n{'='*70}")
print(f"HISTORIAS TECNICAS ({len(ids_ht)})")
print(f"{'='*70}")
for wi in get_wis(ids_ht):
    print(f"  #{wi['id']}  {wi['fields']['System.Title']}")

print(f"\n{'='*70}")
print(f"CASOS DE PRUEBA ({len(ids_tc)}) + BUGS ({len(ids_bug)})")
print(f"{'='*70}")
for wi in get_wis(ids_tc + ids_bug):
    tipo = wi['fields']['System.WorkItemType']
    marca = "TC " if tipo == "Caso de prueba" else "BUG"
    print(f"  [{marca}] #{wi['id']}  {wi['fields']['System.Title']}")
