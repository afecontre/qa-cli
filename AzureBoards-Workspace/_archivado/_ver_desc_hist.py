"""Lee Description y AcceptanceCriteria de las Historias de referencia."""
import os, base64, requests, json

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

for wid, label in [(1233810, "Estructuracion-EPS-MOD1"), (1233813, "Gestion-Evidencias?")]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?api-version=7.1", headers=h, timeout=15)
    wi = r.json()
    f = wi.get("fields", {})
    print(f"\n=== [{wid}] {f.get('System.Title','')} ===")
    print(f"DESC:\n{f.get('System.Description','')}\n")
    print(f"ACC:\n{f.get('Microsoft.VSTS.Common.AcceptanceCriteria','')}\n")

# Tambien buscar la de Gestion de Evidencias en EPS MOD1
# Los hijos son 1232994, 1233810, 1233812, 1233811 — ninguno es Gestion de Evidencias
# Buscar en ARL MOD2 [1229893]
r2 = requests.get(f"{BASE}/_apis/wit/workitems/1229893?%24expand=relations&api-version=7.1", headers=h, timeout=15)
wi2 = r2.json()
child_ids = []
for rel in (wi2.get("relations") or []):
    if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
        child_ids.append(int(rel["url"].split("/")[-1]))
print(f"\nHijos de ARL MOD2 [1229893]: {child_ids}")
for cid in child_ids:
    r3 = requests.get(f"{BASE}/_apis/wit/workitems/{cid}?api-version=7.1", headers=h, timeout=15)
    f3 = r3.json().get("fields", {})
    print(f"  [{cid}] {f3.get('System.Title','')}")
