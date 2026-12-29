# -*- coding: utf-8 -*-
"""reparentar_flujos.py - Crea 3 Features bajo la Epica de Flujos Criticos
y re-parentea los 11 flujos nuevos para que aparezcan en el arbol correcto.
"""
import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")

EPICA_FLUJOS = 1233090
AREA_PATH      = "Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITERATION_PATH = "Gerencia_Tecnologia\\2026 [11 días hábiles]\\Sprint 1 Q3 2026"

# Features a crear (titulo, historias hijas)
NUEVAS_FEATURES = [
    {
        "titulo": "Flujos Críticos - EPS MOD2 (FEV/RIPS)",
        "hijos": [1233682, 1233683],
    },
    {
        "titulo": "Flujos Críticos - Contratación ARL",
        "hijos": [1233684, 1233685, 1233686, 1233687],
    },
    {
        "titulo": "Flujos Críticos - Contratación EPS",
        "hijos": [1233688, 1233689, 1233690, 1233691, 1233692],
    },
]

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def crear_feature(titulo, parent_id):
    body = [
        {"op": "add", "path": "/fields/System.Title",         "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath",      "value": AREA_PATH},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITERATION_PATH},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/{PROJ}/_apis/wit/workitems/{parent_id}"
        }},
    ]
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/$Feature?api-version=7.1"
    r = requests.post(url, headers=h_patch(), json=body, timeout=30)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Error creando Feature: {r.status_code} {r.text[:200]}")
    return r.json()["id"]

def cambiar_parent(hijo_id, nuevo_parent_id, viejo_parent_id):
    """Quita el parent viejo y pone el nuevo."""
    # 1. Obtener relaciones actuales
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{hijo_id}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h_json(), timeout=15)
    relaciones = r.json().get("relations", [])

    # Encontrar el índice de la relación Hierarchy-Reverse (parent actual)
    idx_viejo = None
    for i, rel in enumerate(relaciones):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            idx_viejo = i
            break

    ops = []
    # Quitar parent viejo si existe
    if idx_viejo is not None:
        ops.append({"op": "remove", "path": f"/relations/{idx_viejo}"})
    # Agregar nuevo parent
    ops.append({"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"{BASE}/{PROJ}/_apis/wit/workitems/{nuevo_parent_id}"
    }})

    url2 = f"{BASE}/{PROJ}/_apis/wit/workitems/{hijo_id}?api-version=7.1"
    r2 = requests.patch(url2, headers=h_patch(), json=ops, timeout=15)
    return r2.status_code in (200, 201)

print(f"\n{'='*65}")
print("REPARENTEO DE FLUJOS al arbol Flujos Criticos de Negocio SIIFA")
print(f"{'='*65}\n")

for feat_data in NUEVAS_FEATURES:
    print(f"Creando Feature: {feat_data['titulo']}")
    fid = crear_feature(feat_data["titulo"], EPICA_FLUJOS)
    print(f"  → Feature #{fid} creada")

    for hijo in feat_data["hijos"]:
        ok = cambiar_parent(hijo, fid, None)
        marca = "✓" if ok else "✗ ERROR"
        print(f"  {marca} #{hijo} re-parenteado")
    print()

print("Listo. Refresca el backlog en ADO para ver el nuevo árbol.")
