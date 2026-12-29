# -*- coding: utf-8 -*-
"""Completa la Description de [1233801] 'Documentacion de Flujos Criticos...
Gherkin - ARL MOD 2' con el listado explicito de IDs de flujos, igual que las
otras 4 Historias de modulo (EPS MOD1-4). La Feature 'FC - Descarga FEV/RIPS...'
[1233092] es la unica que no estaba reclamada por ningun modulo en su registro
real (EPS MOD2 ya reclamo otra Feature -1233697- en su propio texto), y
coincide con lo que el mapeo LINKS_PILAR_FC de homogenizar_planes.py le
asignaba a ARL MOD2.

Uso:
    . .\\set_env.ps1
    py completar_doc_gherkin_arl_mod2.py            # dry-run
    py completar_doc_gherkin_arl_mod2.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()

WID = 1233801

FLUJOS = [
    (1233099, "Descarga de facturas por NIT"),
    (1233100, "Control de rate-limit en integración con ARIBA"),
    (1233394, "Activación segmentada de descarga de facturas por empresa"),
    (1233400, "Generación de informes por empresa"),
    (1233404, "Trazabilidad de envío de facturas al integrador SIIFA"),
    (1233409, "Reconciliación histórica resiliente de facturas FEV/RIPS"),
    (1233411, "Consulta síncrona del estado de facturas vía Apigee"),
    (1233413, "Configuración parametrizable del límite de TPS del microintegrador SIIFA"),
]


def _h(patch=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {tok}"}
    h["Content-Type"] = "application/json-patch+json" if patch else "application/json"
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    nombres = ", ".join(n for _, n in FLUJOS)
    ids_str = ", ".join(f"#{i}" for i, _ in FLUJOS)
    nueva_desc = (
        f"<div>Documentar los flujos críticos del módulo ARL + PÓLIZA MOD 2 (FEV/RIPS) "
        f"en sintaxis Gherkin (Feature/Scenario/Given/When/Then), publicarlos como work "
        f"items de tipo Historia bajo la épica Flujos Críticos de Negocio SIIFA, y "
        f"vincularlos a los Casos de prueba que los validan.</div>"
        f"<p>Módulo con {len(FLUJOS)} flujos críticos documentados: {nombres}.</p>"
        f"<p><strong>IDs flujos documentados:</strong> {ids_str}.</p>"
        f"<p><strong>Entregables:</strong> Flujos críticos documentados y vinculados en ADO.</p>"
    )
    nota = (
        "Se completó la Description con el listado explícito de IDs de flujos, para "
        "igualar el patrón de las Historias de Documentación Gherkin de EPS MOD1-4. "
        "Se usó la Feature 'FC - Descarga FEV/RIPS, envío y configuración de "
        "integración' [1233092] por ser la única Feature de Flujos Críticos no "
        "reclamada por ningún otro módulo en su propio registro."
    )

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Completar Description de [{WID}]\n")
    print(nueva_desc.replace("<div>", "").replace("</div>", "\n").replace("<p>", "").replace("</p>", "\n").replace("<strong>", "").replace("</strong>", ""))

    ops = [
        {"op": "replace", "path": "/fields/System.Description", "value": nueva_desc},
        {"op": "add", "path": "/fields/System.History", "value": nota},
    ]
    if dry:
        print("\n[dry-run] no se escribe")
        return
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{WID}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    print(f"\n{'[OK]' if ok else '[ERROR] ' + r.text[:300]}")


if __name__ == "__main__":
    main()
