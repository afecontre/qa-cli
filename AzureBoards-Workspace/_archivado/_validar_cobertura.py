"""_validar_cobertura.py - Valida cobertura de los 6 proyectos en la estructura ADO."""
import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT  = os.environ.get("AZURE_DEVOPS_PAT", "")

def hdr():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def wiql_flat(query):
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/wiql?api-version=7.1",
        headers=hdr(), json={"query": query}, timeout=20
    )
    return [i["id"] for i in r.json().get("workItems", [])]

def batch(ids, fields=None):
    if not ids:
        return []
    fields = fields or ["System.Id","System.Title","System.WorkItemType","System.Parent"]
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/workitemsbatch?api-version=7.1",
        headers=hdr(),
        json={"ids": ids[:200], "fields": fields}, timeout=20
    )
    return r.json().get("value", [])

def hijos_de(parent_id, tipo=None):
    """Retorna work items cuyo padre directo es parent_id."""
    q = f"""SELECT [System.Id] FROM WorkItems
            WHERE [System.TeamProject] = '{PROJ}'
            AND [System.Parent] = {parent_id}"""
    if tipo:
        q += f" AND [System.WorkItemType] = '{tipo}'"
    return wiql_flat(q)

# ── Épica: Flujos Críticos de Negocio SIIFA ──────────────────────────────────
EPICA_FLUJOS = 1233090
EPICA_PILAR  = 1225183

# Features conocidas (creadas en sesión anterior)
FEATURES_FLUJOS = {
    1233091: "Seguimiento Facturas",
    1233092: "FEV/RIPS",
    1233357: "Seguimiento Pagos",
    1233697: "EPS MOD2 (FEV/RIPS)",
    1233699: "Contratación ARL",
    1233700: "Contratación EPS",
}

MAPEO_PROYECTO = {
    1031484: ("ARL + MOD 1 (Contratacion)",      1233699),
    1124826: ("ARL + POLIZA MOD 2 (FEV/RIPS)",   1233092),
    934404:  ("EPS MOD 1 (Contratacion)",         1233700),
    1019571: ("EPS MOD 2 (FEV/RIPS)",             1233697),
    1078349: ("EPS MOD 3 (Seg. Facturas)",        1233091),
    1162135: ("EPS MOD 4 (Seg. Pagos)",           1233357),
}

INVENTARIOS = {
    1031484: (15, 18, 71),
    1124826: (11, 27, 116),
    934404:  (4,  38, 84),
    1019571: (1,  3,  11),
    1078349: (12, 57, 147),
    1162135: (6,  9,  49),
}

print("\n" + "="*70)
print("ÉPICA: Flujos Críticos de Negocio SIIFA (#1233090)")
print("="*70)

total_flujos = 0
flujos_por_feature = {}
for fid, fnombre in FEATURES_FLUJOS.items():
    ids_h = hijos_de(fid, "Historia")
    wis   = batch(ids_h) if ids_h else []
    flujos_por_feature[fid] = wis
    total_flujos += len(wis)
    print(f"\n  Feature #{fid}: {fnombre} ({len(wis)} flujos)")
    for wi in sorted(wis, key=lambda x: x["id"]):
        # contar TCs hijos del flujo
        tcs_ids = hijos_de(wi["id"], "Caso de prueba")
        print(f"    #{wi['id']}: {wi['fields']['System.Title'][:60]}  [{len(tcs_ids)} TCs hijos]")

print(f"\n  → {len(FEATURES_FLUJOS)} Features | {total_flujos} Flujos | TCs hijos = ver detalle")

# ── Épica: Pilar Estrategia de pruebas ───────────────────────────────────────
print("\n" + "="*70)
print("ÉPICA: Pilar Estrategia de pruebas (#1225183)")
print("="*70)

ids_pilar_feat = hijos_de(EPICA_PILAR)
wis_pilar = batch(ids_pilar_feat) if ids_pilar_feat else []
for wi in sorted(wis_pilar, key=lambda x: x["id"]):
    tipo = wi["fields"]["System.WorkItemType"]
    print(f"  [{tipo:<20}] #{wi['id']}: {wi['fields']['System.Title'][:60]}")
    if tipo == "Feature":
        for hid in hijos_de(wi["id"]):
            hw = batch([hid])
            if hw:
                print(f"      Historia #{hid}: {hw[0]['fields']['System.Title'][:55]}")

print(f"\n  → {len(wis_pilar)} items directos bajo Pilar Estrategia")

# ── Reporte de cobertura ─────────────────────────────────────────────────────
print("\n" + "="*70)
print("REPORTE DE COBERTURA — 6 Proyectos vs Flujos Críticos")
print("="*70)
print(f"\n  {'Proyecto':<10} {'Módulo':<38} {'Feature':<25} {'Flujos':>6} {'HU':>4} {'HT':>4} {'TC':>5} {'Estado'}")
print(f"  {'-'*105}")

gaps = []
for pid, (nombre, feat_id) in MAPEO_PROYECTO.items():
    feat_nombre = FEATURES_FLUJOS.get(feat_id, "?")
    flujos_wi   = flujos_por_feature.get(feat_id, [])
    hu, ht, tc  = INVENTARIOS.get(pid, (0, 0, 0))
    n_flujos    = len(flujos_wi)

    if n_flujos == 0:
        estado = "⚠ SIN FLUJOS"
        gaps.append((pid, nombre, feat_nombre))
    else:
        estado = "✓ OK"

    print(f"  {pid:<10} {nombre:<38} #{feat_id} {feat_nombre:<20} {n_flujos:>6} {hu:>4} {ht:>4} {tc:>5}  {estado}")

print(f"\n{'='*70}")
if gaps:
    print(f"⚠ GAPS: {len(gaps)} módulo(s) sin flujos críticos creados:")
    for pid, nombre, feat in gaps:
        print(f"  - #{pid} {nombre} → Feature: {feat}")
else:
    print("✓ COBERTURA COMPLETA: todos los módulos tienen flujos críticos")

import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT  = os.environ.get("AZURE_DEVOPS_PAT", "")

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def wiql(query):
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/wiql?api-version=7.1",
        headers=h(), json={"query": query}, timeout=20
    )
    return [i["id"] for i in r.json().get("workItems", [])]

def get_wi_batch(ids):
    if not ids:
        return []
    body = {"ids": ids[:200], "fields": [
        "System.Id", "System.Title", "System.WorkItemType", "System.Parent"
    ]}
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/workitemsbatch?api-version=7.1",
        headers=h(), json=body, timeout=20
    )
    return r.json().get("value", [])

# ── 1. Obtener árbol bajo Flujos Críticos de Negocio SIIFA (#1233090) ──────────
print("\n" + "="*70)
print("ÉPICA: Flujos Críticos de Negocio SIIFA (#1233090)")
print("="*70)

q_flujos = """
SELECT [System.Id], [System.Title], [System.WorkItemType]
FROM WorkItemLinks
WHERE [Source].[System.Id] = 1233090
AND [System.Links.LinkType] = 'System.LinkTypes.Hierarchy-Forward'
AND [Target].[System.WorkItemType] IN ('Feature', 'Historia')
MODE (Recursive)
"""
ids_bajo_flujos = wiql(q_flujos)
items_flujos = get_wi_batch(ids_bajo_flujos) if ids_bajo_flujos else []

features = [wi for wi in items_flujos if wi["fields"]["System.WorkItemType"] == "Feature"]
historias = [wi for wi in items_flujos if wi["fields"]["System.WorkItemType"] == "Historia"]

for feat in sorted(features, key=lambda x: x["id"]):
    fid = feat["id"]
    ftit = feat["fields"]["System.Title"]
    hijos_flujo = [wi for wi in historias if wi["fields"].get("System.Parent") == fid]
    print(f"\n  Feature #{fid}: {ftit}")
    for h_wi in sorted(hijos_flujo, key=lambda x: x["id"]):
        print(f"    Historia #{h_wi['id']}: {h_wi['fields']['System.Title'][:65]}")

print(f"\n  → {len(features)} Features | {len(historias)} Flujos Historia")

# ── 2. Obtener árbol bajo Pilar Estrategia de pruebas (#1225183) ───────────────
print("\n" + "="*70)
print("ÉPICA: Pilar Estrategia de pruebas (#1225183)")
print("="*70)

q_pilar = """
SELECT [System.Id], [System.Title], [System.WorkItemType]
FROM WorkItemLinks
WHERE [Source].[System.Id] = 1225183
AND [System.Links.LinkType] = 'System.LinkTypes.Hierarchy-Forward'
MODE (Recursive)
"""
ids_pilar = wiql(q_pilar)
items_pilar = get_wi_batch(ids_pilar) if ids_pilar else []

for wi in sorted(items_pilar, key=lambda x: x["id"]):
    tipo = wi["fields"]["System.WorkItemType"]
    print(f"  [{tipo:<20}] #{wi['id']}: {wi['fields']['System.Title'][:60]}")

print(f"\n  → {len(items_pilar)} items bajo Pilar Estrategia")

# ── 3. Mapeo proyectos → cobertura esperada ────────────────────────────────────
print("\n" + "="*70)
print("MAPEO: Proyecto → Feature de Flujos Críticos")
print("="*70)

MAPEO = {
    1031484: ("ARL + MOD 1 (Contratacion)",     "Contratación ARL",    1233699),
    1124826: ("ARL + POLIZA MOD 2 (FEV/RIPS)",  "FEV/RIPS",            1233092),
    934404:  ("EPS MOD 1 (Contratacion)",        "Contratación EPS",    1233700),
    1019571: ("EPS MOD 2 (FEV/RIPS)",            "EPS MOD2 (FEV/RIPS)", 1233697),
    1078349: ("EPS MOD 3 (Seg. Facturas)",       "Seguimiento Facturas", 1233091),
    1162135: ("EPS MOD 4 (Seg. Pagos)",          "Seguimiento Pagos",   1233357),
}

feat_ids_existentes = {f["id"] for f in features}

print(f"\n  {'Proyecto':<10} {'Nombre módulo':<35} {'Feature objetivo':<25} {'Estado'}")
print(f"  {'-'*90}")
pendientes = []
for pid, (nombre, feat_nombre, feat_id) in MAPEO.items():
    estado = "✓ CUBIERTO" if feat_id in feat_ids_existentes else "✗ SIN FEATURE"
    flujos_en_feat = [wi for wi in historias
                      if wi["fields"].get("System.Parent") == feat_id]
    detalle = f"({len(flujos_en_feat)} flujos)" if flujos_en_feat else "(0 flujos)"
    print(f"  {pid:<10} {nombre:<35} #{feat_id} {feat_nombre:<20} {estado} {detalle}")
    if feat_id not in feat_ids_existentes:
        pendientes.append((pid, nombre, feat_nombre, feat_id))

if pendientes:
    print(f"\n  ⚠ GAPS encontrados: {len(pendientes)} módulos sin Feature")
else:
    print(f"\n  ✓ Todos los módulos tienen Feature en Flujos Críticos")
