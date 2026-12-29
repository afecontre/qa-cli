# -*- coding: utf-8 -*-
"""ver_html_crudo.py - Muestra el HTML SIN convertir de un work item.
Uso: py ver_html_crudo.py <ID>
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

wid = sys.argv[1]
url = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
r = requests.get(url, headers=h(), timeout=15)
if r.status_code != 200:
    print(f"[ERROR] {r.status_code}: {r.text[:200]}")
    sys.exit(1)

f_ = r.json()["fields"]
out_path = f"html_crudo_{wid}.html"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(f"<!-- Tipo: {f_.get('System.WorkItemType')} -->\n")
    f.write(f"<!-- Titulo: {f_.get('System.Title')} -->\n\n")
    f.write("<h2>System.Description</h2>\n")
    f.write(f_.get("System.Description", "(vacio)") + "\n\n")
    if "Microsoft.VSTS.TCM.Steps" in f_:
        f.write("<h2>TCM.Steps</h2>\n")
        f.write(f_["Microsoft.VSTS.TCM.Steps"] + "\n")

print(f"[OK] Guardado en {out_path}")
print(f"     Abrelo con: code {out_path}")