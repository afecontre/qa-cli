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

r = requests.get(f"{BASE}/_apis/wit/workitemtypes/Historia?api-version={API}", headers=_h(), timeout=15)
txt = json.dumps(r.json(), ensure_ascii=False)
idx = txt.find("2d56f0ee")
print("encontrado en pos", idx)
if idx >= 0:
    print(txt[max(0,idx-300):idx+500])
else:
    print("no aparece en el documento completo del tipo (longitud):", len(txt))
    # buscar 'allowedValues' en general
    for m in range(0, len(txt), 100000):
        pass
    print("Tiene 'allowedValues'?", "allowedValues" in txt)
