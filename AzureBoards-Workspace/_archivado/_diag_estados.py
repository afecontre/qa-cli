# -*- coding: utf-8 -*-
"""Lista los estados validos del tipo 'Historia' en este proceso. READ-ONLY."""
import os, base64, requests, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

def _h():
    tok = base64.b64encode(f":{pat}".encode()).decode()
    return {"Authorization": f"Basic {tok}"}

# Vía process de trabajo del proyecto
r = requests.get(f"https://dev.azure.com/{ORG}/{PROJ}/_apis/wit/workitemtypes/Historia/states?api-version={API}",
                  headers=_h(), timeout=15)
print(r.status_code)
print(json.dumps(r.json(), indent=2, ensure_ascii=False)[:2000] if r.status_code == 200 else r.text[:500])
