"""Diagnóstico profundo: hijos de cada Proyecto y si tienen Plan de Pruebas."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

PROYECTO_IDS = [934404, 1019571, 1031484, 1078349, 1124826, 1162135, 1214886]

# Plan de Pruebas Historias creadas en el Pilar Estrategia
PILAR_PLANES = {
    934404:  (1232994, "Plan de pruebas EPS - MOD 1"),   # EPS MOD 1
    1019571: (1233020, "Plan de pruebas EPS - MOD 2"),   # EPS MOD 2
    1031484: (1232927, "Plan de pruebas ARL - MOD 1"),   # ARL MOD 1
    1078349: (1231276, "Plan de pruebas EPS - MOD 3"),   # EPS MOD 3
    1124826: (1231671, "Plan de pruebas ARL - MOD 2"),   # ARL MOD 2
    1162135: (1233036, "Plan de pruebas EPS - MOD 4"),   # EPS MOD 4
}

def get_wi(wid):
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version=7.1", headers=h, timeout=15)
    if r.status_code != 200:
        return None, r.status_code
    return r.json(), 200

print("=" * 70)
print("DIAGNÓSTICO: Proyectos y sus hijos (Plan de Pruebas?)")
print("=" * 70)

problemas = []

for pid in PROYECTO_IDS:
    wi, code = get_wi(pid)
    if wi is None:
        print(f"\n[{pid}] HTTP {code} — NO EXISTE")
        problemas.append(f"[{pid}] HTTP {code}")
        continue

    f = wi.get("fields", {})
    titulo = f.get("System.Title", "?")
    estado = f.get("System.State", "?")
    print(f"\n[{pid}] {titulo} ({estado})")

    child_ids = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
            child_ids.append(int(rel["url"].split("/")[-1]))

    print(f"  Hijos directos: {child_ids}")

    tiene_plan = False
    for cid in child_ids:
        cwi, ccode = get_wi(cid)
        if cwi is None:
            print(f"    [{cid}] HTTP {ccode}")
            continue
        cf = cwi.get("fields", {})
        ctipo = cf.get("System.WorkItemType", "?")
        ctipoh = cf.get("Custom.TipodeHistoria", "-")
        ctitulo = cf.get("System.Title", "?")[:60]
        print(f"    [{cid}] {ctipo} | TipodeHistoria={ctipoh} | {ctitulo}")
        if ctipoh == "Plan de pruebas":
            tiene_plan = True

    plan_pilar = PILAR_PLANES.get(pid)
    if tiene_plan:
        print(f"  ✓ Ya tiene Plan de Pruebas como hijo directo")
    elif plan_pilar:
        print(f"  ✗ Sin Plan de Pruebas directo → Pilar tiene [{plan_pilar[0]}] {plan_pilar[1]}")
        problemas.append(f"[{pid}] necesita vinculacion a [{plan_pilar[0]}]")
    else:
        print(f"  ✗ Sin Plan de Pruebas y sin equivalente en Pilar")
        problemas.append(f"[{pid}] sin plan de pruebas conocido")

print()
print("=" * 70)
print("PROBLEMAS ENCONTRADOS:")
for p in problemas:
    print(f"  • {p}")
