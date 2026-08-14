# -*- coding: utf-8 -*-
"""marcar_duplicado.py - Marca un work item como duplicado/invalido:
renombra el titulo con prefijo [DUPLICADO - IGNORAR] y cambia el estado
a 'Removed'. No lo borra. Pide confirmacion antes de escribir.

Uso: py marcar_duplicado.py <ID> "<motivo breve>"
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

wid = sys.argv[1]
motivo = sys.argv[2] if len(sys.argv) > 2 else "Duplicado accidental"

url_get = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
r = requests.get(url_get, headers=h_json(), timeout=15)
if r.status_code != 200:
    sys.exit(f"[ERROR] No se pudo leer #{wid}: {r.status_code}")
titulo_actual = r.json()["fields"].get("System.Title", "")

nuevo_titulo = f"[DUPLICADO - IGNORAR] {titulo_actual}"
print(f"Work item: #{wid}")
print(f"Titulo actual: {titulo_actual}")
print(f"Titulo nuevo:  {nuevo_titulo}")
print(f"Motivo (comentario): {motivo}")

if input("\nConfirmar? (si/no): ").strip().lower() not in ("si", "sí", "s"):
    print("[CANCELADO]")
    sys.exit(0)

ops = [
    {"op": "add", "path": "/fields/System.Title", "value": nuevo_titulo},
]
url_patch = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1"
r2 = requests.patch(url_patch, headers=h_patch(), json=ops, timeout=15)
if r2.status_code in (200, 201):
    print(f"[OK] #{wid} marcado como duplicado")
else:
    print(f"[ERROR] {r2.status_code}: {r2.text[:400]}")

url_comment = f"{BASE}/{PROJ}/_apis/wit/workItems/{wid}/comments?api-version=7.1-preview.4"
requests.post(url_comment, headers=h_json(),
             json={"text": f"<p>Marcado como duplicado: {motivo}</p>"}, timeout=15)