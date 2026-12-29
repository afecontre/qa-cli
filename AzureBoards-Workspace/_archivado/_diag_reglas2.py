# -*- coding: utf-8 -*-
import os, base64, requests, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

def _h():
    tok = base64.b64encode(f":{pat}".encode()).decode()
    return {"Authorization": f"Basic {tok}"}

r = requests.get(f"{BASE}/_apis/wit/workitemtypes/Historia/fields?api-version={API}", headers=_h(), timeout=15)
print(r.status_code)
data = r.json()
for fld in data.get("value", []):
    if "2d56f0ee" in fld.get("referenceName","") or "esoluci" in fld.get("name","").lower():
        print(json.dumps(fld, indent=2, ensure_ascii=False))
