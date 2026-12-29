"""Lee los hijos de EPS MOD1 [1229904] para encontrar una Historia de referencia."""
import os, base64, requests, json

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}

BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

# Obtener hijos de EPS MOD1 [1229904]
r = requests.get(f"{BASE}/_apis/wit/workitems/1229904?$expand=relations&api-version=7.1", headers=h, timeout=15)
wi = r.json()

# Filtrar hijos directos
child_ids = []
for rel in (wi.get("relations") or []):
    if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
        child_ids.append(rel["url"].split("/")[-1])

print(f"Hijos de EPS MOD1 [1229904]: {child_ids}")

if child_ids:
    # Leer el primero
    r2 = requests.get(f"{BASE}/_apis/wit/workitems/{child_ids[0]}?api-version=7.1", headers=h, timeout=15)
    wi2 = r2.json()
    print(f"\nCampos del hijo [{child_ids[0]}]:")
    for k, v in wi2.get("fields", {}).items():
        if v:
            print(f"  {k}: {str(v)[:80]}")
