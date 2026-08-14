# -*- coding: utf-8 -*-
"""ver_sprints_y_jerarquia.py - Complementa auditar_tcs.py con dos datos que
no captura: (1) Sprint/IterationPath de cada TC hijo, (2) el padre del
proyecto (para ver si ya existen Features hermanas de taxonomia).
Uso: py ver_sprints_y_jerarquia.py <ID_proyecto>
"""
import requests, base64, os, sys, json
from collections import defaultdict
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

def h():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def obtener_wi(wid, expand="relations"):
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?$expand={expand}&api-version=7.1"
    r = requests.get(url, headers=h(), timeout=15)
    return r.json() if r.status_code == 200 else None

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

def obtener_hijos_directos(parent_id):
    wi = obtener_wi(parent_id)
    if not wi:
        return []
    return [int(rel["url"].rsplit("/", 1)[-1]) for rel in wi.get("relations", [])
            if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]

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

def main():
    proyecto_id = int(sys.argv[1])

    print(f"\n{'='*70}\n1. JERARQUIA SUPERIOR (padre de #{proyecto_id})\n{'='*70}")
    wi_proyecto = obtener_wi(proyecto_id)
    if wi_proyecto:
        padres = [r for r in wi_proyecto.get("relations", [])
                  if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse"]
        if padres:
            padre_id = int(padres[0]["url"].rsplit("/", 1)[-1])
            padre = obtener_wi(padre_id, expand="none")
            print(f"Padre: #{padre_id} [{padre['fields'].get('System.WorkItemType')}] "
                  f"{padre['fields'].get('System.Title')}")
            print(f"\nHijos directos de ese padre (Features hermanas):")
            hijos_padre = obtener_hijos_directos(padre_id)
            for h_id in hijos_padre:
                hw = obtener_wi(h_id, expand="none")
                if hw:
                    print(f"  #{h_id} [{hw['fields'].get('System.WorkItemType')}] "
                          f"{hw['fields'].get('System.Title')}")
        else:
            print("(sin padre - es raiz)")

    print(f"\n{'='*70}\n2. SPRINTS de los TCs bajo #{proyecto_id}\n{'='*70}")
    ids = obtener_descendientes_recursivo(proyecto_id)
    items = obtener_varios(ids)
    tcs = [it for it in items if it["fields"].get("System.WorkItemType") == "Caso de prueba"]

    por_sprint = defaultdict(list)
    for tc in tcs:
        sprint = tc["fields"].get("System.IterationPath", "(sin sprint)")
        por_sprint[sprint].append(tc["id"])

    for sprint in sorted(por_sprint.keys()):
        print(f"\n{sprint}: {len(por_sprint[sprint])} TC(s)")
        print(f"  IDs: {por_sprint[sprint]}")

    print(f"\n{'='*70}\nTotal TCs: {len(tcs)} | Sprints distintos: {len(por_sprint)}")

if __name__ == "__main__":
    main()