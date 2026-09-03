# -*- coding: utf-8 -*-
"""Ve el estado real (hijos/relaciones) de la Feature Regresion SIIFA y sus items,
para entender que patron replico el compa ahi. READ-ONLY."""
import os, base64, requests, json, io, sys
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

def get_wi(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

def get_varios(ids):
    if not ids: return []
    r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in ids)}&%24expand=relations&api-version={API}", headers=_h(), timeout=20)
    return r.json().get("value", []) if r.status_code == 200 else []

def hijos(wi):
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or []) if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]

def padre(wi):
    for r in (wi.get("relations") or []):
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            return r["url"].split("/")[-1]
    return None

print("="*70)
print("Feature [1234615] 'Regresión SIIFA' - hijos actuales")
print("="*70)
wi = get_wi(1234615)
hijos_ids = hijos(wi)
print("hijos:", hijos_ids)
for w in get_varios(hijos_ids):
    f = w["fields"]
    print(f"  [{w['id']}] {f.get('System.WorkItemType')} | {f.get('System.Title')}")
    for cid in hijos(w):
        print(f"      hijo: {cid}")

print()
print("="*70)
print("Detalle de 1234867 (Tarea creada por el compa)")
print("="*70)
wi2 = get_wi(1234867)
f2 = wi2["fields"]
print(f"Titulo: {f2.get('System.Title')} | Tipo: {f2.get('System.WorkItemType')}")
for r in (wi2.get("relations") or []):
    print(f"  rel: {r.get('rel')} -> {r['url'].split('/')[-1]}")

print()
print("="*70)
print("Padre actual de las 6 Historias 'Regresión <MODULO>' (donde viven hoy)")
print("="*70)
for hid in [1150491, 1233802, 1233806, 1233809, 1233812, 1233814]:
    w = get_wi(hid)
    if w:
        f = w["fields"]
        print(f"  [{hid}] {f.get('System.Title','')[:55]:<55} padre={padre(w)} hijos={hijos(w)}")
    else:
        print(f"  [{hid}] NO ENCONTRADO")
