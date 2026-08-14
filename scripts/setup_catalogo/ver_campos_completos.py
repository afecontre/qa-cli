# -*- coding: utf-8 -*-
"""ver_campos_completos.py - Vuelca TODOS los campos de un work item con su
nombre de referencia exacto (necesario para crear items nuevos por API).
Uso: py ver_campos_completos.py <ID>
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

data = r.json()
fields = data["fields"]

out_path = f"campos_completos_{wid}.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(fields, f, indent=2, ensure_ascii=False, default=str)

print(f"[OK] Guardado en {out_path}\n")
print("=" * 70)
print("CAMPOS CUSTOM (los que probablemente necesitas para crear items nuevos):")
print("=" * 70)
for ref, val in sorted(fields.items()):
    if ref.startswith("Custom.") or "APM" in str(val) or ref in (
        "System.Title", "System.AreaPath", "System.IterationPath",
        "System.WorkItemType", "System.State"):
        val_corto = str(val)[:80]
        print(f"  {ref:55} = {val_corto}")

print(f"\n[Ver todos los {len(fields)} campos en: {out_path}]")