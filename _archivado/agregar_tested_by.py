# -*- coding: utf-8 -*-
"""agregar_tested_by.py - Agrega vínculo 'Tested By' de cada Flujo Crítico
a sus TCs, sin eliminar los vínculos originales de las HU/HT.
El TC queda enlazado tanto a su HU/HT original como al Flujo Crítico.

Uso: py agregar_tested_by.py
"""
import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")

# Flujos nuevos con sus TCs (misma lista del script de creación)
FLUJOS_TCS = {
    1233682: [1035691, 1035835, 1035816, 1071141, 1063568],  # MOD2 - radicación
    1233683: [1035824, 1063567, 1071139, 1071144, 1072079],  # MOD2 - consulta estado
    1233684: [1113366, 1113370, 1113404, 1113704, 1113706],  # ARL - envío
    1233685: [1113393, 1113406, 1113662, 1113677],           # ARL - reconciliación
    1233686: [1142309, 1142312, 1150318, 1142270],           # ARL - reprocesamiento
    1233687: [1033298, 1033221, 1141990, 1141999, 1142020],  # ARL - población OHI
    1233688: [945580,  957518,  957519,  957522],            # EPS - endpoint inicio
    1233689: [979240,  979194,  972284,  972305,  935368],   # EPS - creación contrato
    1233690: [981732,  981738,  981741,  981760,  981762],   # EPS - OtroSí/liquidación
    1233691: [1032820, 1032823, 1005209, 1041518, 1005217],  # EPS - reconciliación
    1233692: [1008145, 1008153, 1008161, 1008169],           # EPS - Apigee GET
}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def tested_by_existentes(flujo_id):
    """Retorna set de IDs de TCs ya vinculados con TestedBy."""
    t = base64.b64encode(f":{PAT}".encode()).decode()
    h = {"Authorization": f"Basic {t}"}
    r = requests.get(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{flujo_id}?$expand=relations&api-version=7.1",
        headers=h, timeout=15
    )
    ids = set()
    for rel in r.json().get("relations", []):
        if rel.get("rel") == "Microsoft.VSTS.Common.TestedBy-Forward":
            ids.add(int(rel["url"].split("/")[-1]))
    return ids

def agregar_tested_by(flujo_id, tc_id):
    body = [{"op": "add", "path": "/relations/-", "value": {
        "rel": "Microsoft.VSTS.Common.TestedBy-Forward",
        "url": f"{BASE}/{PROJ}/_apis/wit/workitems/{tc_id}",
        "attributes": {"comment": "TC que valida este Flujo Crítico"}
    }}]
    r = requests.patch(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{flujo_id}?api-version=7.1",
        headers=h_patch(), json=body, timeout=15
    )
    if r.status_code not in (200, 201):
        print(f"    [ERROR {r.status_code}] {r.text[:200]}")
    return r.status_code in (200, 201)

print(f"\n{'='*65}")
print("AGREGAR VÍNCULO 'TESTED BY' — 11 Flujos Críticos")
print("(Los TCs NO se mueven de sus HU/HT originales)")
print(f"{'='*65}\n")

total_ok = 0
for flujo_id, tcs in FLUJOS_TCS.items():
    ya_vinculados = tested_by_existentes(flujo_id)
    nuevos = [tc for tc in tcs if tc not in ya_vinculados]
    ok = sum(1 for tc in nuevos if agregar_tested_by(flujo_id, tc))
    total_ok += ok
    saltados = len(tcs) - len(nuevos)
    print(f"  Flujo #{flujo_id}: {ok}/{len(nuevos)} añadidos"
          + (f" ({saltados} ya existían)" if saltados else ""))

print(f"\nTotal vínculos Tested By agregados: {total_ok}")
print("Ahora cada flujo tiene una pestaña 'Tests' con sus TCs ejecutables.")
