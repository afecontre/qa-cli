"""_analizar_gaps.py - Lee Features y HUs de MOD 3 y MOD 4 para detectar flujos faltantes."""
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

def wiql(q):
    r = requests.post(f"{BASE}/{PROJ}/_apis/wit/wiql?api-version=7.1",
                      headers=hdr(), json={"query": q}, timeout=20)
    return [i["id"] for i in r.json().get("workItems", [])]

def batch(ids, fields=None):
    if not ids: return []
    fields = fields or ["System.Id","System.Title","System.WorkItemType","System.Parent",
                        "System.Description","System.AreaPath","System.IterationPath"]
    r = requests.post(f"{BASE}/{PROJ}/_apis/wit/workitemsbatch?api-version=7.1",
                      headers=hdr(), json={"ids": ids[:200], "fields": fields}, timeout=20)
    return r.json().get("value", [])

MODULOS = {
    1078349: ("EPS MOD 3 - Seguimiento Facturas", 1233091),
    1162135: ("EPS MOD 4 - Seguimiento Pagos",    1233357),
}
FEAT_IDS_MOD3 = [1078353, 1078355, 1078357, 1078358, 1078360, 1078363, 1078365, 1097728, 1217564]

for proyecto_id, (nombre, feature_flujos_id) in MODULOS.items():
    print(f"\n{'='*70}")
    print(f"MÓDULO: {nombre} (#{proyecto_id})")
    print(f"Feature Flujos Críticos actual: #{feature_flujos_id}")
    print(f"{'='*70}")

    # Features del proyecto
    ids_feat = wiql(f"""SELECT [System.Id] FROM WorkItems
        WHERE [System.TeamProject] = '{PROJ}'
        AND [System.Parent] IN (
            SELECT [System.Id] FROM WorkItems
            WHERE [System.Id] IN (
                SELECT [System.Id] FROM WorkItems
                WHERE [System.TeamProject] = '{PROJ}'
                AND [System.WorkItemType] = 'Épica'
                AND [System.Parent] = {proyecto_id}
            )
        )
        AND [System.WorkItemType] = 'Feature'""")
    # Más simple: buscar Features cuyo parent es cualquier épica del proyecto
    ids_feat2 = wiql(f"""SELECT [System.Id] FROM WorkItems
        WHERE [System.TeamProject] = '{PROJ}'
        AND [System.WorkItemType] = 'Feature'
        AND [System.AreaPath] UNDER '{PROJ}'
        AND [System.Parent] IN (
            SELECT [System.Id] FROM WorkItems
            WHERE [System.Id] = {proyecto_id}
        )""")
    # Usamos directamente los conocidos para MOD 3
    if proyecto_id == 1078349:
        ids_feat = FEAT_IDS_MOD3
    else:
        ids_feat = wiql(f"""SELECT [System.Id] FROM WorkItems
            WHERE [System.TeamProject] = '{PROJ}'
            AND [System.WorkItemType] = 'Feature'
            AND [System.Id] IN (
                SELECT [System.Id] FROM WorkItems
                WHERE [System.Parent] IN (
                    SELECT [System.Id] FROM WorkItems
                    WHERE [System.Parent] = {proyecto_id}
                    AND [System.WorkItemType] = 'Épica'
                )
            )""")

    features = batch(ids_feat)
    print(f"\nFEATURES ({len(features)}):")
    for f in sorted(features, key=lambda x: x["id"]):
        print(f"  #{f['id']}: {f['fields']['System.Title']}")

    # HUs del proyecto
    ids_hu = wiql(f"""SELECT [System.Id] FROM WorkItems
        WHERE [System.TeamProject] = '{PROJ}'
        AND [System.WorkItemType] = 'Historia'
        AND [System.AreaPath] UNDER '{PROJ}'
        AND [System.Id] IN (
            SELECT [System.Id] FROM WorkItems WHERE [System.Parent] = {proyecto_id}
        )""")
    # Buscar HUs en la jerarquía del proyecto
    ids_hu = wiql(f"""SELECT [System.Id] FROM WorkItems
        WHERE [System.TeamProject] = '{PROJ}'
        AND [System.WorkItemType] = 'Historia'
        AND [System.Tags] CONTAINS '{proyecto_id}' OR
        [System.AreaPath] CONTAINS '{proyecto_id}'""")

    # Directo: HTs del proyecto (más relevantes para flujos)
    ids_ht = wiql(f"""SELECT [System.Id] FROM WorkItems
        WHERE [System.TeamProject] = '{PROJ}'
        AND [System.WorkItemType] IN GROUP 'Microsoft.RequirementCategory'
        AND [System.IterationPath] UNDER '{PROJ}'
        ORDER BY [System.Id]""")

    # Obtener las HUs de una forma más directa
    print(f"\nHUs (Historias):")
    ids_hu_direct = wiql(f"""SELECT [System.Id] FROM WorkItems
        WHERE [System.TeamProject] = '{PROJ}'
        AND [System.WorkItemType] = 'Historia'
        AND [System.Parent] IN ({','.join(str(x) for x in ids_feat)})
        ORDER BY [System.Id]""") if ids_feat else []
    wis_hu = batch(ids_hu_direct)
    for wi in sorted(wis_hu, key=lambda x: x["id"]):
        print(f"  #{wi['id']}: {wi['fields']['System.Title'][:70]}")

print("\nListo. Usa estos datos para decidir flujos críticos adicionales.")
