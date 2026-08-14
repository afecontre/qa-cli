# -*- coding: utf-8 -*-
"""crear_flujo_trazabilidad.py - Crea la Historia del 7mo Flujo Critico
(Trazabilidad de envio de facturas al integrador SIIFA), bajo Feature
FEV/RIPS (#1233092).
Uso: py crear_flujo_trazabilidad.py
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

FEATURE_FEV_RIPS = 1233092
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

TITULO = "Flujo crítico - Trazabilidad de envío de facturas al integrador SIIFA"
TCS = [1163476, 1163477, 1163478]
GHERKIN = """<p><strong>Feature:</strong> Trazabilidad de envío de facturas al integrador SIIFA mediante tabla intermedia</p>
<p><strong>Scenario:</strong> Registro de la factura en tabla intermedia al momento del envío</p>
<p><strong>Given</strong> que una factura se envía al integrador SIIFA<br>
<strong>When</strong> ocurre el envío<br>
<strong>Then</strong> debe registrarse en la tabla intermedia de trazabilidad</p>
<p><strong>Scenario:</strong> La consulta de registros refleja el estado real del envío</p>
<p><strong>Given</strong> que existen registros en la tabla intermedia<br>
<strong>When</strong> se consultan dichos registros<br>
<strong>Then</strong> deben reflejar el estado real y actualizado del envío</p>
<p><strong>Scenario:</strong> Trazabilidad de reenvío de una factura</p>
<p><strong>Given</strong> que una factura ya fue enviada previamente<br>
<strong>When</strong> se envía nuevamente al integrador<br>
<strong>Then</strong> el reenvío debe quedar trazado sin perder el historial del envío original</p>
<p><em>Validado por los Casos de prueba enlazados (Related): #1163476, #1163477, #1163478.</em></p>"""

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

existente = verificar_no_existe(TITULO, FEATURE_FEV_RIPS)
if existente:
    print(f"[SKIP] Ya existe #{existente}")
    sys.exit(0)

print(f"Creando: {TITULO}")
print(f"TCs a enlazar: {TCS}")
if input("Continuar? (si/no): ").strip().lower() not in ("si", "sí", "s"):
    print("[CANCELADO]")
    sys.exit(0)

ops = [
    {"op": "add", "path": "/fields/System.Title", "value": TITULO},
    {"op": "add", "path": "/fields/System.AreaPath", "value": AREA_PATH},
    {"op": "add", "path": "/fields/System.IterationPath", "value": ITERATION_PATH},
    {"op": "add", "path": "/fields/System.Description", "value": GHERKIN},
    {"op": "add", "path": "/fields/System.Tags", "value": "FEV/RIPS"},
    {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": ACCEPTANCE_CRITERIA_FLUJO},
    {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Historia"},
    {"op": "add", "path": f"/fields/{CAMPO_MIGRACION_DATOS}", "value": "No"},
    {"op": "add", "path": f"/fields/{CAMPO_CONTROL_AUTOMATICO}", "value": "No"},
    {"op": "add", "path": f"/fields/{CAMPO_CUMPLIMIENTO_REGULATORIO}", "value": "No"},
    {"op": "add", "path": f"/fields/{CAMPO_ID_APM}", "value": VALOR_ID_APM},
    {"op": "add", "path": "/relations/-",
     "value": {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": f"{BASE}/_apis/wit/workItems/{FEATURE_FEV_RIPS}"}},
]
for tc in TCS:
    ops.append({"op": "add", "path": "/relations/-",
               "value": {"rel": "System.LinkTypes.Related", "url": f"{BASE}/_apis/wit/workItems/{tc}"}})

r = requests.patch(f"{BASE}/{PROJ}/_apis/wit/workitems/$Historia?api-version=7.1",
                   headers=h_patch(), json=ops, timeout=30)
if r.status_code in (200, 201):
    print(f"[OK] #{r.json()['id']}: {TITULO}")
else:
    print(f"[ERROR] {r.status_code}: {r.text[:600]}")