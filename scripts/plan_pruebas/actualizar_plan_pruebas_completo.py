# -*- coding: utf-8 -*-
"""actualizar_plan_pruebas_completo.py - Enlaza (Related) TODAS las Historias,
Historias tecnicas y Casos de prueba de un modulo a su Plan de Pruebas,
usando el inventario generado por ver_inventario_completo.py.
Evita duplicar relaciones ya existentes. Enlaza en lotes seguros.

Uso: py actualizar_plan_pruebas_completo.py <ID_plan_pruebas> <ID_proyecto_modulo>
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

TIPOS_A_ENLAZAR = ["Historia", "Historia técnica", "Caso de prueba", "Test Case"]
TAMANO_LOTE = 80  # relaciones por PATCH, con margen de sobra bajo el limite de ADO

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def obtener_relaciones_actuales(wid):
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h_json(), timeout=15)
    if r.status_code != 200:
        return set()
    ids = set()
    for rel in r.json().get("relations", []):
        if rel.get("rel") in ("System.LinkTypes.Related", "System.LinkTypes.Hierarchy-Forward"):
            ids.add(int(rel["url"].rsplit("/", 1)[-1]))
    return ids

def main():
    plan_id = sys.argv[1]
    proyecto_id = sys.argv[2]

    inv_path = f"inventario_completo_{proyecto_id}.json"
    if not os.path.exists(inv_path):
        sys.exit(f"[ERROR] No existe {inv_path}. Corre antes ver_inventario_completo.py {proyecto_id}")

    with open(inv_path, encoding="utf-8") as f:
        inv = json.load(f)

    if "ids_por_tipo" not in inv:
        sys.exit(f"[ERROR] {inv_path} es de una version vieja (sin ids_por_tipo). "
                 f"Vuelve a correr ver_inventario_completo.py {proyecto_id}")

    objetivo = []
    for tipo in TIPOS_A_ENLAZAR:
        objetivo.extend(inv["ids_por_tipo"].get(tipo, []))
    objetivo = sorted(set(objetivo))

    print(f"[INFO] Objetivo (tipos {TIPOS_A_ENLAZAR}): {len(objetivo)} items")

    ya_enlazados = obtener_relaciones_actuales(plan_id)
    print(f"[INFO] Ya enlazados en #{plan_id}: {len(ya_enlazados)}")

    pendientes = [i for i in objetivo if i not in ya_enlazados]
    print(f"[INFO] Pendientes por enlazar: {len(pendientes)}")

    if not pendientes:
        print("[OK] Nada pendiente, el plan ya esta completo.")
        return

    print(f"\nSe van a agregar {len(pendientes)} enlaces (Related) a #{plan_id}, "
         f"en lotes de {TAMANO_LOTE}.")
    if input("Confirmar? (si/no): ").strip().lower() not in ("si", "sí", "s"):
        print("[CANCELADO]")
        return

    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{plan_id}?api-version=7.1"
    total_ok, total_fallidos = 0, 0
    for i in range(0, len(pendientes), TAMANO_LOTE):
        lote = pendientes[i:i+TAMANO_LOTE]
        ops = [{
            "op": "add", "path": "/relations/-",
            "value": {"rel": "System.LinkTypes.Related",
                      "url": f"{BASE}/_apis/wit/workItems/{hu_id}"}
        } for hu_id in lote]

        r = requests.patch(url, headers=h_patch(), json=ops, timeout=60)
        if r.status_code in (200, 201):
            total_ok += len(lote)
            print(f"  [OK] Lote {i//TAMANO_LOTE + 1}: {len(lote)} enlaces agregados "
                 f"({total_ok}/{len(pendientes)})")
        else:
            total_fallidos += len(lote)
            print(f"  [ERROR] Lote {i//TAMANO_LOTE + 1}: {r.status_code} - {r.text[:200]}")

    print(f"\n[RESUMEN] {total_ok} enlazados, {total_fallidos} fallidos de {len(pendientes)}")
    print(f"          https://dev.azure.com/{ORG}/{PROJ}/_workitems/edit/{plan_id}")

if __name__ == "__main__":
    main()