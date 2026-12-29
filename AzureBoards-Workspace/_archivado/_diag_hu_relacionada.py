# -*- coding: utf-8 -*-
"""Busca si las Historias 'Flujo critico' tienen referencia explicita a que HU
del proyecto (ARL/EPS) estan atadas -- en Description o en relations Related.
READ-ONLY."""
import os, base64, requests, json, io, sys, re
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

def limpiar(html):
    return re.sub(r"<[^>]+>", " ", html or "").replace("&nbsp;", " ")

IDS = [1233098, 1233776, 1233777, 1233778, 1233779]  # Feature 1233091

for wid in IDS:
    r = requests.get(f"{BASE}/_apis/wit/recyclebin/{wid}?api-version={API}", headers=_h(), timeout=15)
    data = r.json()
    wi = data.get("resource", {})
    f = wi.get("fields", {})
    print("="*70)
    print(f"[{wid}] {f.get('System.Title')}")
    print(f"  Tags: {f.get('System.Tags')}")
    rels = wi.get("relations") or []
    related = [rr["url"].split("/")[-1] for rr in rels if rr.get("rel") == "System.LinkTypes.Related"]
    print(f"  Related -> {related}")
    desc = limpiar(f.get("System.Description",""))
    print(f"  Desc (primeros 500): {desc[:500]}")
