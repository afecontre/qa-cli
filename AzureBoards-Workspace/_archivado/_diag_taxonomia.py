# -*- coding: utf-8 -*-
"""Diagnostico READ-ONLY de la taxonomia del tablero SIIFA - Excelencia tecnica.
No modifica nada. Solo lee jerarquia para detectar duplicidad / incumplimiento.
"""
import os, base64, requests, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
if not pat:
    raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

def _h():
    tok = base64.b64encode(f":{pat}".encode()).decode()
    return {"Authorization": f"Basic {tok}"}

def get_wi(wid, expand=True):
    q = "?%24expand=relations&" if expand else "?"
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}{q}api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None

def get_varios(ids):
    if not ids: return []
    out = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        r = requests.get(f"{BASE}/_apis/wit/workitems?ids={lote}&api-version={API}", headers=_h(), timeout=20)
        if r.status_code == 200:
            out.extend(r.json().get("value", []))
    return out

def hijos(wi):
    if not wi: return []
    return [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
            if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]

def padre(wi):
    if not wi: return None
    for r in (wi.get("relations") or []):
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            return int(r["url"].split("/")[-1])
    return None

def imprimir_arbol(wid, prefijo="", visto=None):
    if visto is None: visto = set()
    if wid in visto:
        print(f"{prefijo}[{wid}] ... (ya visto, posible ciclo)")
        return
    visto.add(wid)
    wi = get_wi(wid)
    if not wi:
        print(f"{prefijo}[{wid}] NO ENCONTRADO")
        return
    f = wi["fields"]
    tipo = f.get("System.WorkItemType", "?")
    titulo = f.get("System.Title", "")
    estado = f.get("System.State", "")
    print(f"{prefijo}[{wid}] {tipo:<10} ({estado:<8}) {titulo}")
    hijos_ids = hijos(wi)
    hijos_wi = get_varios(hijos_ids) if hijos_ids else []
    hijos_wi.sort(key=lambda w: w["id"])
    for h in hijos_wi:
        imprimir_arbol(h["id"], prefijo + "  ", visto)

print("=" * 80)
print("1. Arbol completo: Epica 'Pilar Estrategia de pruebas' [1225183]")
print("=" * 80)
imprimir_arbol(1225183)

print()
print("=" * 80)
print("2. Arbol completo: Epica 'Flujos Criticos de Negocio SIIFA' [1233090]")
print("=" * 80)
imprimir_arbol(1233090)

print()
print("=" * 80)
print("3. Estado de la Epica antigua 'Entregables transversales' [1096652]")
print("   (creada por compliance_estructura.py en un intento previo)")
print("=" * 80)
imprimir_arbol(1096652)

print()
print("=" * 80)
print("4. Estado de Feature 'Regresiones' antigua [1234569] (qa_compliance.py)")
print("=" * 80)
wi_old = get_wi(1234569)
if wi_old:
    print(f"  [1234569] {wi_old['fields'].get('System.WorkItemType')} - {wi_old['fields'].get('System.Title')}")
    print(f"  Padre: {padre(wi_old)}")
    print(f"  Hijos: {hijos(wi_old)}")
else:
    print("  No encontrado")

print()
print("=" * 80)
print("5. Buscar TODAS las Epicas/Features en el proyecto con 'transversal' o 'regres' o 'flujo' en el titulo")
print("=" * 80)
q = """SELECT [System.Id],[System.Title],[System.WorkItemType],[System.State]
FROM WorkItems
WHERE [System.TeamProject] = @project
AND [System.WorkItemType] IN ('Épica','Feature')
AND ([System.Title] CONTAINS 'transversal' OR [System.Title] CONTAINS 'Regres' OR [System.Title] CONTAINS 'lujo')
ORDER BY [System.WorkItemType], [System.Id]"""
r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers={**_h(), "Content-Type":"application/json"}, json={"query": q}, timeout=20)
res = r.json() if r.status_code == 200 else {}
ids = [x["id"] for x in res.get("workItems", [])]
wis = get_varios(ids)
wis.sort(key=lambda w: (w["fields"].get("System.WorkItemType",""), w["id"]))
for w in wis:
    f = w["fields"]
    print(f"  [{w['id']}] {f.get('System.WorkItemType','?'):<10} ({f.get('System.State',''):<8}) {f.get('System.Title','')}")
