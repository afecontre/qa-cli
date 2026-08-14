# -*- coding: utf-8 -*-
"""crear_flujo_pagos.py - Crea la Feature 'Flujos Criticos - Seguimiento
Pagos' bajo la Epica ya existente (#1233090), y dentro la Historia del
flujo 'Reporte transversal de pagos en SIIFA', enlazada a sus 4 TCs reales.
Uso: py crear_flujo_pagos.py
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

EPICA_FLUJOS_CRITICOS = 1233090
AREA_PATH = "Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITERATION_PATH = "Gerencia_Tecnologia\\2026 [11 días hábiles]"

CAMPO_ID_APM = "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14"
VALOR_ID_APM = 1270
CAMPO_MIGRACION_DATOS = "Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3"
CAMPO_CONTROL_AUTOMATICO = "Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1"
CAMPO_CUMPLIMIENTO_REGULATORIO = "Custom.Lahistoriacorrespondeauncumplimientoregulatorio"

ACCEPTANCE_CRITERIA_FLUJO = """<div>El presente Flujo Critico de Negocio debe:</div>
<ol>
<li>Estar documentado en sintaxis Gherkin estricta (Feature/Scenario/Given/When/Then).</li>
<li>Estar etiquetado por dominio (campo Tags).</li>
<li>Tener vinculados (Related) los Casos de prueba que lo validan.</li>
</ol>"""

GHERKIN_PAGOS = """<p><strong>Feature:</strong> Reporte transversal de pagos en SIIFA</p>
<p><strong>Scenario:</strong> Construcción y reporte del pago de una factura consolidando SaludWeb y SAP</p>
<p><strong>Given</strong> que una factura se encuentra en estado 4-TESORERIA y ha sido legalizada<br>
<strong>When</strong> SAP confirma cuáles facturas fueron pagadas por Tesorería<br>
<strong>Then</strong> el sistema debe construir el mensaje de reporte a SIIFA integrando el origen de pago
(Tesorería) y el origen de los recursos (SaludWeb)<br>
<strong>And</strong> debe asignar correctamente el origen de recursos según las reglas de NOPBS/ValorNoRecobrable
(No UPC vs. por régimen contributivo/subsidiado)</p>
<p><strong>Scenario:</strong> Rechazo del reporte cuando falta confirmación de pago</p>
<p><strong>Given</strong> que una factura aún no ha sido confirmada como pagada por Tesorería (SAP)<br>
<strong>When</strong> el sistema intenta construir el reporte de pago<br>
<strong>Then</strong> el reporte debe ser rechazado hasta contar con la confirmación</p>
<p><em>Validado por los Casos de prueba enlazados (Related): #1167220, #1167221, #1167222, #1167223.</em></p>"""

def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def verificar_no_existe(titulo, parent_id):
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{parent_id}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h_json(), timeout=15)
    if r.status_code != 200:
        return None
    hijos = [int(rel["url"].rsplit("/", 1)[-1]) for rel in r.json().get("relations", [])
             if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    if not hijos:
        return None
    lote = ",".join(str(x) for x in hijos)
    url2 = f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}&fields=System.Title&api-version=7.1"
    r2 = requests.get(url2, headers=h_json(), timeout=15)
    if r2.status_code != 200:
        return None
    for it in r2.json().get("value", []):
        if it["fields"].get("System.Title") == titulo:
            return it["id"]
    return None

def crear_feature(titulo, tag, parent_id):
    existente = verificar_no_existe(titulo, parent_id)
    if existente:
        print(f"[SKIP] Feature ya existe: #{existente}")
        return existente
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA_PATH},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITERATION_PATH},
        {"op": "add", "path": "/fields/System.Tags", "value": tag},
        {"op": "add", "path": "/relations/-",
         "value": {"rel": "System.LinkTypes.Hierarchy-Reverse",
                   "url": f"{BASE}/_apis/wit/workItems/{parent_id}"}},
    ]
    r = requests.patch(f"{BASE}/{PROJ}/_apis/wit/workitems/$Feature?api-version=7.1",
                       headers=h_patch(), json=ops, timeout=30)
    if r.status_code not in (200, 201):
        print(f"[ERROR] {r.status_code}: {r.text[:400]}")
        return None
    nid = r.json()["id"]
    print(f"[OK] Feature #{nid}: {titulo}")
    return nid

def crear_historia_flujo(titulo, tag, gherkin, parent_id, tcs):
    existente = verificar_no_existe(titulo, parent_id)
    if existente:
        print(f"[SKIP] Historia ya existe: #{existente}")
        return existente
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA_PATH},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITERATION_PATH},
        {"op": "add", "path": "/fields/System.Description", "value": gherkin},
        {"op": "add", "path": "/fields/System.Tags", "value": tag},
        {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria",
         "value": ACCEPTANCE_CRITERIA_FLUJO},
        {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Historia"},
        {"op": "add", "path": f"/fields/{CAMPO_MIGRACION_DATOS}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CONTROL_AUTOMATICO}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CUMPLIMIENTO_REGULATORIO}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_ID_APM}", "value": VALOR_ID_APM},
        {"op": "add", "path": "/relations/-",
         "value": {"rel": "System.LinkTypes.Hierarchy-Reverse",
                   "url": f"{BASE}/_apis/wit/workItems/{parent_id}"}},
    ]
    for tc_id in tcs:
        ops.append({"op": "add", "path": "/relations/-",
                   "value": {"rel": "System.LinkTypes.Related",
                             "url": f"{BASE}/_apis/wit/workItems/{tc_id}"}})
    r = requests.patch(f"{BASE}/{PROJ}/_apis/wit/workitems/$Historia?api-version=7.1",
                       headers=h_patch(), json=ops, timeout=30)
    if r.status_code not in (200, 201):
        print(f"[ERROR] {r.status_code}: {r.text[:600]}")
        return None
    nid = r.json()["id"]
    print(f"[OK] Historia #{nid}: {titulo}")
    return nid

def main():
    print("Creando Feature 'Flujos Criticos - Seguimiento Pagos' + Historia del flujo...")
    if input("Continuar? (si/no): ").strip().lower() not in ("si", "sí", "s"):
        print("[CANCELADO]")
        sys.exit(0)

    feature_id = crear_feature("Flujos Críticos - Seguimiento Pagos", "Seguimiento Pagos",
                               EPICA_FLUJOS_CRITICOS)
    if not feature_id:
        sys.exit("[ABORTADO]")

    historia_id = crear_historia_flujo(
        "Flujo crítico - Reporte transversal de pagos en SIIFA",
        "Seguimiento Pagos", GHERKIN_PAGOS, feature_id,
        tcs=[1167220, 1167221, 1167222, 1167223],
    )
    print(f"\n[RESUMEN] Feature: #{feature_id} | Historia: #{historia_id}")

if __name__ == "__main__":
    main()