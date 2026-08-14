# -*- coding: utf-8 -*-
"""ver_gherkin.py - Muestra la descripcion/Gherkin completa de TCs especificos.
Uso: py ver_gherkin.py <ID1> <ID2> ...
"""
import requests, base64, os, sys, re, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def limpiar_html(html):
    if not html: return ""
    t = re.sub(r'<br\s*/?>', '\n', html, flags=re.I)
    t = re.sub(r'</p>|</div>', '\n', t, flags=re.I)
    t = re.sub(r'<[^>]+>', '', t)
    return t.replace('&nbsp;',' ').replace('&amp;','&').replace('&lt;','<').replace('&gt;','>').replace('&quot;','"').strip()

for tid in sys.argv[1:]:
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{tid}?api-version=7.1"
    r = requests.get(url, headers=h(), timeout=15)
    if r.status_code != 200:
        print(f"\n#{tid}: ERROR {r.status_code}")
        continue
    f = r.json()["fields"]
    print(f"\n{'='*70}\n#{tid} - {f.get('System.Title','')}\n{'='*70}")
    print(limpiar_html(f.get("System.Description","")))