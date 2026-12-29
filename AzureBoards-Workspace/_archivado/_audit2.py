"""Detalle de los items clave del lineamiento."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"
API  = "7.1"

def wi_det(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}",
                     headers=h, timeout=15)
    return r.json() if r.status_code == 200 else None

# 1. Épica Entregables transversales [1096652]
print("=== [1096652] Entregables transversales ===")
wi = wi_det(1096652)
if wi:
    f = wi["fields"]
    apm = f.get("Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "?")
    area = f.get("System.AreaPath", "")
    print(f"  APM: {apm}  | Area: {area}")
    print(f"  State: {f.get('System.State')} | Iter: {f.get('System.IterationPath','').split(chr(92))[-1]}")
    child_ids = [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
                 if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    print(f"  Hijos ({len(child_ids)}): {child_ids}")
    # Leer hijos
    if child_ids:
        r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in child_ids[:15])}&api-version={API}",
                          headers=h, timeout=15)
        for w2 in r2.json().get("value", []):
            f2 = w2["fields"]
            print(f"    [{w2['id']}] {f2.get('System.WorkItemType','?'):<10} {f2.get('System.Title','')[:55]}")

# 2. Buscar Features "Flujos Críticos de Negocio" 
print()
q = """SELECT [System.Id],[System.Title],[System.WorkItemType],[System.AreaPath]
FROM WorkItems WHERE [System.TeamProject] = 'Gerencia_Tecnologia'
AND [System.WorkItemType] IN ('Épica', 'Feature')
AND [System.Title] CONTAINS 'Flujos Críticos de Negocio'
ORDER BY [System.Id] DESC"""
r3 = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}", headers=h, json={"query": q}, timeout=15)
items = r3.json().get("workItems", [])
print(f"=== Features 'Flujos Críticos de Negocio' ({len(items)} encontradas) ===")
if items:
    ids = [str(x["id"]) for x in items]
    r3b = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(ids)}&api-version={API}",
                       headers=h, timeout=15)
    for wi3 in r3b.json().get("value", []):
        f3 = wi3["fields"]
        apm3 = f3.get("Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "?")
        print(f"  [{wi3['id']}] {f3.get('System.WorkItemType','?'):<10} APM={apm3} | {f3.get('System.Title','')[:55]}")

# 3. Estado de las Regresiones - tienen evidencia?
print()
print("=== Regresiones Sprint 1 Q3 2026 — tienen evidencia adjunta? ===")
REG_IDS = [1233814, 1233812, 1233809, 1233806, 1233802]
r4 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in REG_IDS)}&api-version={API}",
                  headers=h, timeout=15)
for wi4 in r4.json().get("value", []):
    f4 = wi4["fields"]
    desc_len = len(f4.get("System.Description", "") or "")
    state = f4.get("System.State", "?")
    print(f"  [{wi4['id']}] {state:<10} desc={desc_len:>4}b | {f4.get('System.Title','')[:45]}")
    # Tiene adjuntos?
    wi4_rel = wi_det(wi4["id"])
    adjuntos = [r for r in (wi4_rel.get("relations") or []) if "AttachedFile" in r.get("rel", "")]
    print(f"    Adjuntos: {len(adjuntos)} | Estado: {'🔴 Falta evidencia' if not adjuntos else '✅ Tiene adjuntos'}")
