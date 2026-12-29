"""Lee Description y AcceptanceCriteria de las Historias de Gestion de Evidencias."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

# Gestion Evidencias ARL MOD2 [1233803]
# Estructuracion ARL MOD2 [1229892]
for wid in [1233803, 1229892]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?api-version=7.1", headers=h, timeout=15)
    f = r.json().get("fields", {})
    print(f"\n=== [{wid}] {f.get('System.Title','')} ===")
    print(f"DESC:\n{f.get('System.Description','')}\n")
    print(f"AREA: {f.get('System.AreaPath','')}")
    print(f"ITER: {f.get('System.IterationPath','')}")
