"""_ver_campos_ht.py - Muestra campos del tipo Historia técnica."""
import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
with open("config.json", encoding="utf-8-sig") as f: C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
PAT = os.environ.get("AZURE_DEVOPS_PAT","")
t = base64.b64encode(f":{PAT}".encode()).decode()
h = {"Authorization": f"Basic {t}"}

for tipo in ["Historia t%C3%A9cnica", "Historia"]:
    url = f"https://dev.azure.com/{ORG}/{PROJ}/_apis/wit/workitemtypes/{tipo}/fields?api-version=7.1"
    r = requests.get(url, headers=h, timeout=20)
    print(f"\n=== Tipo: {tipo} (status={r.status_code}) ===")
    for field in r.json().get("value", []):
        req = field.get("required", False)
        name = field.get("name", "")
        ref = field.get("referenceName", "")
        vals = field.get("allowedValues", [])
        if req or "Custom" in ref:
            print(f"  {'[REQ]' if req else '[   ]'} {ref}: {name}  {vals[:3] if vals else ''}")
