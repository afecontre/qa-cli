"""Diagnóstico: qué son los IDs 934404, 1019571, ... en ADO y qué hijos tienen."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

PROJECT_IDS = [934404, 1019571, 1031484, 1078349, 1124826, 1162135, 1214886]

for wid in PROJECT_IDS:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version=7.1", headers=h, timeout=15)
    if r.status_code != 200:
        print(f"[{wid}] HTTP {r.status_code}")
        continue
    wi = r.json()
    f = wi.get("fields", {})
    tipo = f.get("System.WorkItemType", "?")
    titulo = f.get("System.Title", "?")
    tipo_hist = f.get("Custom.TipodeHistoria", "-")
    estado = f.get("System.State", "?")
    iteracion = f.get("System.IterationPath", "?")
    print(f"\n[{wid}] {tipo} | TipodeHistoria={tipo_hist} | {estado}")
    print(f"  Titulo: {titulo[:80]}")
    print(f"  Iter  : {iteracion}")
    # Hijos directos
    child_ids = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
            child_ids.append(int(rel["url"].split("/")[-1]))
    print(f"  Hijos ({len(child_ids)}): {child_ids[:8]}")
