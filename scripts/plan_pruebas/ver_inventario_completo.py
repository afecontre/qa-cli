# -*- coding: utf-8 -*-
"""ver_inventario_completo.py - Trae TODOS los descendientes (HT/HU/TC, sin
filtrar por tipo) de un modulo/proyecto. Uso para enlazar el Plan de Pruebas
completo del modulo, no solo un sprint.
Uso: py ver_inventario_completo.py <ID_proyecto>
"""
import requests, base64, os, sys, json
from collections import Counter
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def obtener_varios(ids):
    if not ids:
        return []
    todos = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        url = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&api-version=7.1"
        r = requests.get(url, headers=h(), timeout=30)
        if r.status_code == 200:
            todos.extend(r.json().get("value", []))
    return todos

def obtener_descendientes_recursivo(parent_id):
    query = f"""
        SELECT [System.Id] FROM workitemLinks
        WHERE [Source].[System.Id] = {parent_id}
        AND [System.Links.LinkType] = 'System.LinkTypes.Hierarchy-Forward'
        MODE (Recursive)
    """
    url = f"{BASE}/{PROJ}/_apis/wit/wiql?api-version=7.1"
    r = requests.post(url, headers=h(), json={"query": query}, timeout=15)
    if r.status_code != 200:
        return []
    ids = []
    for rel in r.json().get("workItemRelations", []):
        if rel.get("target") and rel.get("rel"):
            tid = rel["target"]["id"]
            if tid != parent_id:
                ids.append(tid)
    return ids

def obtener_hijos_directos(parent_id):
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{parent_id}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h(), timeout=15)
    if r.status_code != 200:
        return []
    return [int(rel["url"].rsplit("/", 1)[-1]) for rel in r.json().get("relations", [])
            if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]


def main():
    proyecto_id = int(sys.argv[1])

    # Desglose por rama (hijos directos), util cuando el proyecto tiene
    # varias Epicas/Features hijas (ej. ARL vs POLIZA en un mismo modulo)
    hijos_directos = obtener_hijos_directos(proyecto_id)
    if len(hijos_directos) > 1:
        print(f"\n{'='*60}\nDESGLOSE POR RAMA (hijos directos de #{proyecto_id})\n{'='*60}")
        for rama_id in hijos_directos:
            rama_wi = obtener_varios([rama_id])
            titulo = rama_wi[0]["fields"].get("System.Title", "") if rama_wi else "?"
            tipo_rama = rama_wi[0]["fields"].get("System.WorkItemType", "") if rama_wi else "?"
            ids_rama = obtener_descendientes_recursivo(rama_id)
            items_rama = obtener_varios(ids_rama)
            por_tipo_rama = Counter(it["fields"].get("System.WorkItemType") for it in items_rama)
            print(f"\n  #{rama_id} [{tipo_rama}] {titulo}")
            for tipo, cant in por_tipo_rama.most_common():
                print(f"      {tipo:22} {cant}")
            print(f"      {'TOTAL rama':22} {len(items_rama)}")
        print()

    ids = obtener_descendientes_recursivo(proyecto_id)
    items = obtener_varios(ids)

    por_tipo = Counter(it["fields"].get("System.WorkItemType") for it in items)
    print(f"\n{'='*60}\nInventario completo de #{proyecto_id}\n{'='*60}")
    for tipo, cant in por_tipo.most_common():
        print(f"  {tipo:25} {cant}")
    print(f"  {'TOTAL':25} {len(items)}")

    # Guardar los IDs AGRUPADOS POR TIPO (para poder filtrar despues,
    # ej. solo Historia+Historia tecnica+Caso de prueba) y tambien el total.
    ids_por_tipo = {}
    for it in items:
        tipo = it["fields"].get("System.WorkItemType", "?")
        ids_por_tipo.setdefault(tipo, []).append(it["id"])
    for tipo in ids_por_tipo:
        ids_por_tipo[tipo].sort()

    todos_los_ids = sorted(it["id"] for it in items)
    out = f"inventario_completo_{proyecto_id}.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump({
            "proyecto_id": proyecto_id,
            "total": len(todos_los_ids),
            "por_tipo": dict(por_tipo),
            "ids_por_tipo": ids_por_tipo,
            "ids": todos_los_ids,
        }, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] IDs guardados en {out} (ahora con desglose por tipo)")

if __name__ == "__main__":
    main()