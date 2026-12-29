"""
Audita la estructura ADO contra el lineamiento de Excelencia Técnica.
Busca:
  - Épica 'Entregables Transversales' (o similar)
  - Features 'Flujos Críticos de Negocio', 'Planes de Prueba', 'Regresiones'
  - Plans de Prueba con naming Sprint X - Q X - Año XX
"""
import os, base64, requests, json

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h_json = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"
API  = "7.1"

def wiql(query: str):
    r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}",
                      headers=h_json, json={"query": query}, timeout=20)
    return r.json() if r.status_code == 200 else {"error": r.text[:300]}

# ── 1. Buscar Épicas con 'Transversal' en el título
print("=" * 65)
print("1. Épicas con 'Transversal' / 'Entregables Transversales'")
print("=" * 65)
q = """SELECT [System.Id],[System.Title],[System.State],[System.WorkItemType]
FROM WorkItems
WHERE [System.TeamProject] = 'Gerencia_Tecnologia'
AND [System.WorkItemType] IN ('Épica', 'Feature')
AND [System.Title] CONTAINS 'transversal'
ORDER BY [System.Id] DESC"""
res = wiql(q)
items = res.get("workItems", [])
print(f"  Encontrados: {len(items)}")
if items:
    ids = [str(x["id"]) for x in items[:20]]
    r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(ids)}&api-version={API}",
                      headers=h_json, timeout=15)
    for wi in r2.json().get("value", []):
        f = wi["fields"]
        print(f"  [{wi['id']}] {f.get('System.WorkItemType','?'):<10} {f.get('System.Title','')[:60]}")

# ── 2. Buscar Features con los nombres exactos del lineamiento
print()
print("=" * 65)
print("2. Features con nombres del lineamiento (búsqueda exacta/parcial)")
print("=" * 65)
keywords = ["Flujos Críticos de Negocio", "flujos criticos", "Planes de Prueba",
            "Regresiones", "Entregables Transversales", "entregables transversales"]
for kw in keywords:
    q = f"""SELECT [System.Id],[System.Title],[System.WorkItemType]
FROM WorkItems
WHERE [System.TeamProject] = 'Gerencia_Tecnologia'
AND [System.WorkItemType] IN ('Épica', 'Feature')
AND [System.Title] CONTAINS '{kw}'"""
    r3 = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}",
                       headers=h_json, json={"query": q}, timeout=15)
    cnt = len(r3.json().get("workItems", [])) if r3.status_code == 200 else 0
    print(f"  '{kw}': {cnt} resultados")

# ── 3. Estado actual de Plans de Prueba (naming + feature padre)
print()
print("=" * 65)
print("3. Plans de Prueba actuales — naming y ubicación")
print("=" * 65)
PLAN_IDS = [1232994, 1233020, 1232927, 1231276, 1231671, 1233036]
r4 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in PLAN_IDS)}&api-version={API}",
                  headers=h_json, timeout=15)
for wi in r4.json().get("value", []):
    f = wi["fields"]
    titulo = f.get("System.Title", "")
    iteracion = f.get("System.IterationPath", "").split("\\")[-1]
    estado = f.get("System.State", "")
    # Chequeo naming: debería ser "Sprint X - Q X - Año XX"
    naming_ok = "Sprint" in titulo and " - Q" in titulo
    print(f"  [{wi['id']}] {estado:<12} naming={'✓' if naming_ok else '✗':<3} | {titulo[:58]}")
    if not naming_ok:
        print(f"    ⚠ Debería ser: 'Sprint 1 - Q3 - 2026'  |  Iter: {iteracion}")

# ── 4. Regresiones actuales
print()
print("=" * 65)
print("4. Regresiones actuales — naming y sprint")
print("=" * 65)
q5 = """SELECT [System.Id],[System.Title],[System.IterationPath],[System.State]
FROM WorkItems
WHERE [System.TeamProject] = 'Gerencia_Tecnologia'
AND [System.WorkItemType] = 'Historia'
AND [System.Title] CONTAINS 'Regres'
AND [System.IterationPath] UNDER 'Gerencia_Tecnologia\\2026 [11 días hábiles]'
ORDER BY [System.Id] DESC"""
r5 = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}",
                   headers=h_json, json={"query": q5}, timeout=15)
reg_items = r5.json().get("workItems", []) if r5.status_code == 200 else []
print(f"  Regresiones 2026: {len(reg_items)}")
if reg_items:
    ids5 = [str(x["id"]) for x in reg_items[:10]]
    r5b = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(ids5)}&api-version={API}",
                       headers=h_json, timeout=15)
    for wi in r5b.json().get("value", []):
        f = wi["fields"]
        iter_s = f.get("System.IterationPath", "").split("\\")[-1]
        print(f"  [{wi['id']}] {f.get('System.State',''):<12} | {iter_s:<18} | {f.get('System.Title','')[:48]}")
