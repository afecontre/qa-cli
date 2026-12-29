"""Lee todos los hijos de EPS MOD1 [1229904] para encontrar una Historia de actividad (no Plan)."""
import os, base64, requests

pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
token = base64.b64encode(f":{pat}".encode()).decode()
h = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"

# Leer los 3 hijos que no son "Plan de pruebas"
for wid in [1233810, 1233811, 1233812]:
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?api-version=7.1", headers=h, timeout=15)
    wi = r.json()
    f = wi.get("fields", {})
    print(f"\n[{wid}] {f.get('System.Title','')}")
    print(f"  TipodeHistoria: {f.get('Custom.TipodeHistoria', 'N/A')}")
    print(f"  Description len: {len(f.get('System.Description', '') or '')}")
    print(f"  AccCriteria len: {len(f.get('Microsoft.VSTS.Common.AcceptanceCriteria', '') or '')}")
    print(f"  Custom.78e: {f.get('Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3', 'N/A')}")
    print(f"  Custom.548: {f.get('Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1', 'N/A')}")
    print(f"  Custom.9fc: {f.get('Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14', 'N/A')}")
    print(f"  Custom.reg: {f.get('Custom.Lahistoriacorrespondeauncumplimientoregulatorio', 'N/A')}")
