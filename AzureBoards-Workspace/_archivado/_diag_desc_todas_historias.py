# -*- coding: utf-8 -*-
"""Trae Description/AcceptanceCriteria de todas las Historias/Tareas hijas de
los 6 modulos del Pilar Estrategia. READ-ONLY."""
import os, base64, requests, json, io, sys, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

def _h():
    tok = base64.b64encode(f":{pat}".encode()).decode()
    return {"Authorization": f"Basic {tok}"}

def limpiar(html):
    return re.sub(r"<[^>]+>", " ", html or "").replace("&nbsp;", " ").strip()

def get_varios(ids):
    if not ids: return {}
    out = {}
    for i in range(0, len(ids), 50):
        lote = ids[i:i+50]
        r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in lote)}&api-version={API}", headers=_h(), timeout=20)
        if r.status_code == 200:
            for w in r.json().get("value", []):
                out[w["id"]] = w
    return out

MODULOS = {
    "EPS MOD 3 (Seg. facturas) [1229897]": [1231276, 1233804, 1233805, 1233806, 1233807],
    "ARL MOD 2 (FEV/RIPS) [1229893]": [1229892, 1231671, 1233801, 1233802, 1233803],
    "EPS MOD 2 (FEV/RIPS) [1229913]": [1233020, 1233813, 1233814, 1233990, 1233991],
    "EPS MOD 4 (Seg. pagos) [1229900]": [1233036, 1233808, 1233992, 1233993],
    "ARL MOD 1 (Contratación) [1225184]": [1096609, 1150491, 1228529, 1230318, 1230443, 1230547, 1230603, 1230611, 1232927],
    "EPS MOD 1 (Contratación) [1229904]": [1232994, 1233810, 1233811, 1233812, 1234640],
}

todos_ids = [i for ids in MODULOS.values() for i in ids]
wis = get_varios(todos_ids)

for modulo, ids in MODULOS.items():
    print("=" * 90)
    print(modulo)
    print("=" * 90)
    for wid in ids:
        w = wis.get(wid)
        if not w:
            print(f"\n  [{wid}] NO ENCONTRADO"); continue
        f = w["fields"]
        print(f"\n  [{wid}] {f.get('System.WorkItemType')} - {f.get('System.Title')}")
        desc = limpiar(f.get("System.Description",""))
        acc = limpiar(f.get("Microsoft.VSTS.Common.AcceptanceCriteria",""))
        print(f"    DESC: {desc[:350] if desc else '(vacio)'}")
        print(f"    ACC : {acc[:250] if acc else '(vacio)'}")
