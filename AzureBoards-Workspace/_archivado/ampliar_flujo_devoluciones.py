# -*- coding: utf-8 -*-
"""ampliar_flujo_devoluciones.py - Amplia el Flujo Critico 'Ciclo de
devolucion de factura' (#1233098) para enlazar TODOS los Casos de prueba
de MOD3 (#1078349), ya que el modulo completo es basicamente ese flujo.
Usa el inventario ya generado, en lotes seguros, evitando duplicados.

Uso: py ampliar_flujo_devoluciones.py
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

HISTORIA_FLUJO = 1233098  # Flujo critico - Ciclo de devolucion de factura
PROYECTO_MOD3 = "1078349"
TAMANO_LOTE = 80

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

inv_path = f"inventario_completo_{PROYECTO_MOD3}.json"
with open(inv_path, encoding="utf-8") as f:
    inv = json.load(f)

todos_tcs = sorted(set(inv["ids_por_tipo"].get("Caso de prueba", []) +
                       inv["ids_por_tipo"].get("Test Case", [])))
print(f"[INFO] Total TCs de MOD3: {len(todos_tcs)}")

url_get = f"{BASE}/{PROJ}/_apis/wit/workitems/{HISTORIA_FLUJO}?$expand=relations&api-version=7.1"
r = requests.get(url_get, headers=h_json(), timeout=15)
ya_enlazados = set()
if r.status_code == 200:
    for rel in r.json().get("relations", []):
        if rel.get("rel") == "System.LinkTypes.Related":
            ya_enlazados.add(int(rel["url"].rsplit("/", 1)[-1]))
print(f"[INFO] Ya enlazados: {len(ya_enlazados)}")

pendientes = [i for i in todos_tcs if i not in ya_enlazados]
print(f"[INFO] Pendientes por enlazar: {len(pendientes)}")

if not pendientes:
    print("[OK] Nada pendiente.")
    sys.exit(0)

if input(f"\nAgregar {len(pendientes)} enlaces a #{HISTORIA_FLUJO}? (si/no): ").strip().lower() not in ("si", "sí", "s"):
    print("[CANCELADO]")
    sys.exit(0)

url_patch = f"{BASE}/{PROJ}/_apis/wit/workitems/{HISTORIA_FLUJO}?api-version=7.1"
total_ok = 0
for i in range(0, len(pendientes), TAMANO_LOTE):
    lote = pendientes[i:i+TAMANO_LOTE]
    ops = [{"op": "add", "path": "/relations/-",
           "value": {"rel": "System.LinkTypes.Related",
                     "url": f"{BASE}/_apis/wit/workItems/{tc_id}"}} for tc_id in lote]
    r2 = requests.patch(url_patch, headers=h_patch(), json=ops, timeout=60)
    if r2.status_code in (200, 201):
        total_ok += len(lote)
        print(f"  [OK] Lote {i//TAMANO_LOTE + 1}: {len(lote)} agregados ({total_ok}/{len(pendientes)})")
    else:
        print(f"  [ERROR] Lote {i//TAMANO_LOTE + 1}: {r2.status_code} - {r2.text[:300]}")

print(f"\n[RESUMEN] {total_ok} enlazados de {len(pendientes)}")
print(f"          https://dev.azure.com/{ORG}/{PROJ}/_workitems/edit/{HISTORIA_FLUJO}")