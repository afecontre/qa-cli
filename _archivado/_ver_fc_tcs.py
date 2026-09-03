"""Lee los TCs hijos de cada FC Feature para ver qué copiar en Regresiones."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

# FC Features (hijos de [1233090] Flujos Críticos de Negocio SIIFA)
FC_FEATURES = {
    1233091: "FC - Cargue/devoluciones/glosas",
    1233092: "FC - Descarga FEV/RIPS",
    1233357: "FC - Pagos y conciliación",
    1233697: "FC - Radicación y consulta",
    1233699: "FC - Contratos ARL",
    1233700: "FC - Contratos EPS",
}

for fc_id, fc_name in FC_FEATURES.items():
    r = requests.get(f"{BASE}/_apis/wit/workitems/{fc_id}?%24expand=relations&api-version=7.1",
                     headers=h, timeout=15)
    if r.status_code != 200:
        print(f"[{fc_id}] ERROR {r.status_code}"); continue
    wi = r.json()
    child_ids = [int(rel["url"].split("/")[-1])
                 for rel in (wi.get("relations") or [])
                 if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    print(f"\n[{fc_id}] {fc_name} — {len(child_ids)} hijos: {child_ids}")
    if child_ids:
        r2 = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(x) for x in child_ids[:10])}"
                          f"&api-version=7.1", headers=h, timeout=15)
        for c in r2.json().get("value", []):
            f2 = c["fields"]
            print(f"  [{c['id']}] {f2.get('System.WorkItemType','?'):<16} "
                  f"{f2.get('System.State','?'):<10} {f2.get('System.Title','')[:55]}")
