# -*- coding: utf-8 -*-
"""crear_flujos_historias.py - Crea SOLO las 3 Historias de flujo critico
que fallaron, usando los IDs de Feature ya creados (no recrea la Epica
ni las Features). Incluye los campos obligatorios de tipo Historia que
faltaban (Acceptance Criteria + campos custom requeridos).

Uso: py crear_flujos_historias.py
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

AREA_PATH = "Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITERATION_PATH = "Gerencia_Tecnologia\\2026 [11 días hábiles]"

FEATURE_SEGUIMIENTO_FACTURAS = 1233091
FEATURE_FEV_RIPS = 1233092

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

FLUJOS = [
    {
        "titulo": "Flujo crítico - Ciclo de devolución de factura",
        "feature": FEATURE_SEGUIMIENTO_FACTURAS,
        "tag": "Seguimiento Facturas",
        "tcs": [1171857, 1171859, 1171867],
        "gherkin": """<p><strong>Feature:</strong> Ciclo de vida de una devolución de factura entre SIIFA y el integrador</p>
<p><strong>Scenario:</strong> Registro, respuesta y reiteración de una devolución</p>
<p><strong>Given</strong> una factura con una glosa/devolución formulada<br>
<strong>When</strong> se publica el evento en la cola RabbitMQ correspondiente (refund/response/reiteration)<br>
<strong>And</strong> el servicio integrador drena la cola y persiste el estado en base de datos<br>
<strong>Then</strong> el resultado se publica en la cola de salida hacia SaludWeb/OPC<br>
<strong>And</strong> el estado de la factura queda trazado en SIIFA (Devolución -&gt; Respuesta -&gt; Reiteración)</p>
<p><em>Validado por los Casos de prueba enlazados (Related), ejecutados via robot qa-cli el 11/08/2026.</em></p>""",
    },
    {
        "titulo": "Flujo crítico - Descarga de facturas por NIT",
        "feature": FEATURE_FEV_RIPS,
        "tag": "FEV/RIPS",
        "tcs": [1163442],
        "gherkin": """<p><strong>Feature:</strong> Descarga de facturas por empresa mediante proxy SIIFA</p>
<p><strong>Scenario:</strong> Consulta de facturas filtradas por NIT adquiriente</p>
<p><strong>Given</strong> un NIT de empresa válido (EPS, ARL o Póliza)<br>
<strong>When</strong> se invoca el proxy GET /siifaintegrador/v1/facturas con el header Business-Line<br>
<strong>Then</strong> el proxy retorna las facturas correspondientes a ese NIT<br>
<strong>And</strong> cada factura en la respuesta contiene el nitAdquiriente correcto</p>
<p><em>Validado por el Caso de prueba enlazado (Related), ejecutado via robot qa-cli el 22/07/2026.</em></p>""",
    },
    {
        "titulo": "Flujo crítico - Control de rate-limit en integración con ARIBA",
        "feature": FEATURE_FEV_RIPS,
        "tag": "FEV/RIPS",
        "tcs": [1218228, 1218229],
        "gherkin": """<p><strong>Feature:</strong> Manejo de límite de tasa (rate-limit) en la integración con ARIBA</p>
<p><strong>Scenario:</strong> El integrador se recupera automáticamente tras un HTTP 429</p>
<p><strong>Given</strong> que el integrador consulta contratos secuencialmente en ARIBA<br>
<strong>When</strong> se alcanza el límite de peticiones y se recibe HTTP 429<br>
<strong>Then</strong> el sistema debe pausar la ejecución hasta liberarse el límite<br>
<strong>And</strong> reanudar el flujo normal sin perder el estado del procesamiento</p>
<p><em>Validado por los Casos de prueba enlazados (Related). NOTA: no se confirma si el 429 se
origina en Apigee o en ARIBA internamente (ver hallazgo_apigee_rate_limit.md).</em></p>""",
    },
]


def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}


def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}


def verificar_no_existe(titulo, feature_id):
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{feature_id}?$expand=relations&api-version=7.1"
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


def crear_flujo(fl):
    existente = verificar_no_existe(fl["titulo"], fl["feature"])
    if existente:
        print(f"    [SKIP] Ya existe #{existente}: {fl['titulo']}")
        return existente

    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": fl["titulo"]},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA_PATH},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITERATION_PATH},
        {"op": "add", "path": "/fields/System.Description", "value": fl["gherkin"]},
        {"op": "add", "path": "/fields/System.Tags", "value": fl["tag"]},
        {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria",
         "value": ACCEPTANCE_CRITERIA_FLUJO},
        {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Historia"},
        {"op": "add", "path": f"/fields/{CAMPO_MIGRACION_DATOS}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CONTROL_AUTOMATICO}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CUMPLIMIENTO_REGULATORIO}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_ID_APM}", "value": VALOR_ID_APM},
        {"op": "add", "path": "/relations/-",
         "value": {"rel": "System.LinkTypes.Hierarchy-Reverse",
                   "url": f"{BASE}/_apis/wit/workItems/{fl['feature']}"}},
    ]
    for tc_id in fl["tcs"]:
        ops.append({"op": "add", "path": "/relations/-",
                   "value": {"rel": "System.LinkTypes.Related",
                             "url": f"{BASE}/_apis/wit/workItems/{tc_id}"}})

    url = f"{BASE}/{PROJ}/_apis/wit/workitems/$Historia?api-version=7.1"
    r = requests.patch(url, headers=h_patch(), json=ops, timeout=30)
    if r.status_code not in (200, 201):
        print(f"    [ERROR] {r.status_code}: {r.text[:600]}")
        return None
    nuevo_id = r.json()["id"]
    print(f"    [OK] #{nuevo_id} {fl['titulo']}")
    return nuevo_id


def main():
    print(f"Creando {len(FLUJOS)} Historias de flujo (con verificacion anti-duplicado)...\n")
    if input("Continuar? (si/no): ").strip().lower() not in ("si", "sí", "s"):
        print("[CANCELADO]")
        sys.exit(0)

    ids = [crear_flujo(fl) for fl in FLUJOS]
    print(f"\n[RESUMEN] IDs: {ids}")


if __name__ == "__main__":
    main()