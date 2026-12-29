"""Lee metadatos de los hijos de EPS MOD2 [1229913] y EPS MOD4 [1229900]."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

for feat_id, feat_name in [(1229913, "EPS MOD2"), (1229900, "EPS MOD4")]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{feat_id}?%24expand=relations&api-version=7.1", headers=h, timeout=15)
    wi = r.json()
    child_ids = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
            child_ids.append(int(rel["url"].split("/")[-1]))
    print(f"\n{feat_name} [{feat_id}] hijos: {child_ids}")
    for cid in child_ids:
        r2 = requests.get(f"{BASE}/_apis/wit/workitems/{cid}?api-version=7.1", headers=h, timeout=15)
        f2 = r2.json().get("fields", {})
        print(f"  [{cid}] {f2.get('System.WorkItemType','?'):<12} ITER={f2.get('System.IterationPath','?')}  AREA={f2.get('System.AreaPath','?')}")
        print(f"         Title: {f2.get('System.Title','')[:70]}")
