# -*- coding: utf-8 -*-
"""crear_flujos_pendientes.py - Crea los 11 Flujos Criticos de Negocio
pendientes para los 3 dominios: EPS MOD2, Contratacion ARL, Contratacion EPS.

Uso: py crear_flujos_pendientes.py
"""
import requests, base64, os, sys, json, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")
if not PAT:
    from getpass import getpass
    PAT = getpass("PAT: ").strip()

AREA_PATH      = "Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITERATION_PATH = "Gerencia_Tecnologia\\2026 [11 días hábiles]\\Sprint 1 Q3 2026"
CAMPO_APM      = "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14"
VALOR_APM      = 1270
CAMPO_MIGRACION   = "Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3"
CAMPO_CTRL_AUTO   = "Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1"
CAMPO_REGULATORIO = "Custom.Lahistoriacorrespondeauncumplimientoregulatorio"

ACCEPTANCE_CRITERIA = """<div>El presente Flujo Crítico de Negocio debe:</div>
<ol>
<li>Estar documentado en sintaxis Gherkin estricta (Feature/Scenario/Given/When/Then).</li>
<li>Estar etiquetado por dominio (campo Tags).</li>
<li>Tener vinculados (Related) los Casos de prueba que lo validan.</li>
</ol>"""

# ============================================================
# FLUJOS A CREAR  (feature_parent, titulo, tags, tcs, gherkin)
# ============================================================
FLUJOS = [
    # ── EPS MOD2 (#1019571) — Feature: #1035643 "4. Procesador Facturas" ──
    {
        "feature": 1035643,
        "titulo": "Flujo crítico - Procesamiento y radicación de facturas al integrador SIIFA (MOD2)",
        "tags": "EPS-MOD2;FEV-RIPS;flujo-critico",
        "tcs": [1035691, 1035835, 1035816, 1071141, 1063568],
        "gherkin": """<p><strong>Feature:</strong> Procesamiento periódico de facturas hacia el integrador SIIFA (EPS MOD2 - FEV/RIPS)</p>

<p><strong>Scenario:</strong> Ejecución exitosa del cron y radicación de facturas pendientes</p>
<p><strong>Given</strong> que el proceso cron de reportes de facturas se activa según la programación<br>
<strong>And</strong> existen facturas pendientes de radicación en la cola de mensajería RabbitMQ<br>
<strong>When</strong> el consumidor procesa el evento de la cola<br>
<strong>Then</strong> la factura se radica exitosamente en SIIFA Gobierno<br>
<strong>And</strong> la factura queda marcada como enviada en el sistema local</p>

<p><strong>Scenario:</strong> Gestión de fallos técnicos durante la radicación en SIIFA</p>
<p><strong>Given</strong> que existe una factura pendiente de radicación<br>
<strong>When</strong> el servicio SIIFA Gobierno retorna un error técnico o de validación<br>
<strong>Then</strong> el sistema registra el fallo con trazabilidad completa<br>
<strong>And</strong> el evento queda disponible para reintento o dead letter queue</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1035691, #1035835, #1035816, #1071141, #1063568.</em></p>""",
    },
    {
        "feature": 1035643,
        "titulo": "Flujo crítico - Consulta de estado e idempotencia de radicación (MOD2)",
        "tags": "EPS-MOD2;FEV-RIPS;flujo-critico",
        "tcs": [1035824, 1063567, 1071139, 1071144, 1072079],
        "gherkin": """<p><strong>Feature:</strong> Consulta del estado de radicación y control de idempotencia (EPS MOD2 - FEV/RIPS)</p>

<p><strong>Scenario:</strong> Consulta exitosa del estado de un documento en SIIFA por contingencia</p>
<p><strong>Given</strong> que se requiere verificar si un documento está radicado en SIIFA Gobierno<br>
<strong>When</strong> se ejecuta la consulta GET al endpoint de contingencia con el identificador del documento<br>
<strong>Then</strong> se retorna correctamente el estado de radicación del documento</p>

<p><strong>Scenario:</strong> Control de idempotencia para facturas ya radicadas previamente</p>
<p><strong>Given</strong> que una factura ya fue radicada exitosamente en SIIFA en un ciclo anterior<br>
<strong>When</strong> el sistema intenta procesar nuevamente la misma factura<br>
<strong>Then</strong> se notifica que el registro ya existe sin generar duplicados</p>

<p><strong>Scenario:</strong> Gestión de errores en consultas fallidas al servicio de facturas</p>
<p><strong>Given</strong> que se solicita la consulta del estado de una factura<br>
<strong>When</strong> el servicio de consulta falla o retorna un código de error<br>
<strong>Then</strong> el sistema registra el error con trazabilidad completa para diagnóstico</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1035824, #1063567, #1071139, #1071144, #1072079.</em></p>""",
    },

    # ── Contratación ARL (#1031484) — Feature: #1032747 "3. Integrador (GCP) ARL" ──
    {
        "feature": 1032747,
        "titulo": "Flujo crítico - Envío y persistencia de contratos ARL a SIIFA",
        "tags": "ARL;Contratacion-ARL;flujo-critico",
        "tcs": [1113366, 1113370, 1113404, 1113704, 1113706],
        "gherkin": """<p><strong>Feature:</strong> Envío y persistencia de contratos ARL al integrador SIIFA</p>

<p><strong>Scenario:</strong> Envío exitoso de contrato ARL a SIIFA en primera carga con persistencia de IDCONTRATO</p>
<p><strong>Given</strong> que el integrador detecta un contrato ARL modificado en ARIBA/OHI<br>
<strong>And</strong> el payload del contrato está correctamente armonizado al modelo canónico de SIIFA<br>
<strong>When</strong> se envía el contrato armonizado al API de SIIFA<br>
<strong>Then</strong> SIIFA acepta el contrato y retorna el IDCONTRATO<br>
<strong>And</strong> el IDCONTRATO queda persistido en el modelo de datos local para reconciliaciones futuras</p>

<p><strong>Scenario:</strong> Validación de no reprocesamiento de contratos ARL ya enviados</p>
<p><strong>Given</strong> que un contrato ARL ya fue enviado y persistido exitosamente en SIIFA<br>
<strong>When</strong> el integrador procesa el mismo contrato en un ciclo posterior<br>
<strong>Then</strong> el sistema detecta que ya fue enviado y no genera un duplicado</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1113366, #1113370, #1113404, #1113704, #1113706.</em></p>""",
    },
    {
        "feature": 1032747,
        "titulo": "Flujo crítico - Reconciliación de contratos ARL en SIIFA",
        "tags": "ARL;Contratacion-ARL;flujo-critico",
        "tcs": [1113393, 1113406, 1113662, 1113677],
        "gherkin": """<p><strong>Feature:</strong> Reconciliación de contratos ARL entre Firestore y SIIFA</p>

<p><strong>Scenario:</strong> Detección de diferencias y reconciliación de contrato ARL</p>
<p><strong>Given</strong> que el integrador consulta el espejo de contratos en Firestore<br>
<strong>And</strong> detecta diferencias entre el estado de SIIFA y el estado local<br>
<strong>When</strong> se ejecuta el paso de reconciliación usando el IDCONTRATO persistido<br>
<strong>Then</strong> el contrato ARL queda sincronizado correctamente en SIIFA</p>

<p><strong>Scenario:</strong> Reconciliación de ContratoOperacion y ContratoOtroSI usando IDs persistidos</p>
<p><strong>Given</strong> que existen registros de contratoOperacion o contratoOtroSI en SIIFA<br>
<strong>And</strong> sus IDs fueron previamente persistidos en el modelo de datos local<br>
<strong>When</strong> se ejecuta la reconciliación de esos registros<br>
<strong>Then</strong> la actualización se aplica correctamente sin generar duplicados</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1113393, #1113406, #1113662, #1113677.</em></p>""",
    },
    {
        "feature": 1032747,
        "titulo": "Flujo crítico - Reprocesamiento de contratos ARL rechazados por SIIFA",
        "tags": "ARL;Contratacion-ARL;flujo-critico",
        "tcs": [1142309, 1142312, 1150318, 1142270],
        "gherkin": """<p><strong>Feature:</strong> Reprocesamiento y corrección de contratos ARL rechazados por SIIFA</p>

<p><strong>Scenario:</strong> Reprocesar contratos ARL rechazados con correcciones desde ARIBA y OHI</p>
<p><strong>Given</strong> que un contrato ARL fue rechazado por SIIFA en un envío previo<br>
<strong>And</strong> las correcciones requeridas han sido aplicadas en ARIBA u OHI<br>
<strong>When</strong> el integrador reprocesa el contrato rechazado<br>
<strong>Then</strong> el contrato se envía correctamente y SIIFA lo acepta</p>

<p><strong>Scenario:</strong> Crear contrato u OtroSí nuevo cuando no existe previamente en SIIFA</p>
<p><strong>Given</strong> que el integrador intenta reconciliar un contrato ARL<br>
<strong>And</strong> el contrato no existe previamente en SIIFA<br>
<strong>When</strong> el proceso de corrección verifica la ausencia del contrato<br>
<strong>Then</strong> se crea el contrato o el OtroSí nuevo en SIIFA</p>

<p><strong>Scenario:</strong> No generar OtroSí cuando no hay cambios (evitar duplicados)</p>
<p><strong>Given</strong> que el integrador evalúa si debe generar un OtroSí para un contrato ARL<br>
<strong>When</strong> no se detectan diferencias respecto al estado previo en SIIFA<br>
<strong>Then</strong> el sistema no genera OtroSí y registra que no hubo cambios</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1142309, #1142312, #1150318, #1142270.</em></p>""",
    },
    {
        "feature": 1032746,
        "titulo": "Flujo crítico - Integración de población ARL desde OHI y Teradata",
        "tags": "ARL;Contratacion-ARL;Teradata;flujo-critico",
        "tcs": [1033298, 1033221, 1141990, 1141999, 1142020],
        "gherkin": """<p><strong>Feature:</strong> Integración incremental de población ARL desde OHI y Teradata hacia SIIFA</p>

<p><strong>Scenario:</strong> Integración correcta de población ARL cuando la fuente contiene datos válidos</p>
<p><strong>Given</strong> que OHI y Teradata contienen datos válidos de afiliados ARL<br>
<strong>And</strong> la información incluye municipios con códigos DIAN correctos<br>
<strong>When</strong> el proceso de DataFlow calcula la población por municipio<br>
<strong>Then</strong> el modelo de datos se actualiza correctamente con la población calculada<br>
<strong>And</strong> el reporte se entrega en el servidor SFTP según lo configurado</p>

<p><strong>Scenario:</strong> Actualización de contratos en SIIFA cuando OHI reporta cambios de población</p>
<p><strong>Given</strong> que OHI reporta cambios en los campos enlazados de un contrato ARL<br>
<strong>When</strong> el integrador procesa el evento de cambio<br>
<strong>Then</strong> el contrato ARL se actualiza en SIIFA con la nueva información de población</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1033298, #1033221, #1141990, #1141999, #1142020.</em></p>""",
    },

    # ── Contratación EPS (#934404) — Feature: #934436 "3. Integrador (GCP)" ──
    {
        "feature": 934436,
        "titulo": "Flujo crítico - Proceso semanal de integración de contratos EPS (endpoint inicio)",
        "tags": "EPS-Contratacion;flujo-critico",
        "tcs": [945580, 957518, 957519, 957522],
        "gherkin": """<p><strong>Feature:</strong> Proceso semanal de integración de contratos EPS - endpoint de inicio (Contratación EPS)</p>

<p><strong>Scenario:</strong> Validación exitosa del endpoint de inicio del proceso semanal</p>
<p><strong>Given</strong> que el endpoint de inicio del proceso semanal de integración está disponible<br>
<strong>And</strong> la petición incluye una API Key válida y el método HTTP correcto<br>
<strong>When</strong> se invoca el endpoint de inicio<br>
<strong>Then</strong> el proceso semanal se activa correctamente de forma asíncrona<br>
<strong>And</strong> se garantiza idempotencia ante múltiples invocaciones simultáneas</p>

<p><strong>Scenario:</strong> Rechazo de invocación sin API Key o con credenciales inválidas</p>
<p><strong>Given</strong> que se intenta invocar el endpoint de inicio<br>
<strong>When</strong> la petición no incluye API Key o la clave es inválida<br>
<strong>Then</strong> el sistema retorna error de autenticación sin activar el proceso</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #945580, #957518, #957519, #957522.</em></p>""",
    },
    {
        "feature": 934436,
        "titulo": "Flujo crítico - Creación y persistencia de contratos EPS en SIIFA",
        "tags": "EPS-Contratacion;flujo-critico",
        "tcs": [979240, 979194, 972284, 972305, 935368],
        "gherkin": """<p><strong>Feature:</strong> Creación y persistencia de contratos EPS en el integrador SIIFA</p>

<p><strong>Scenario:</strong> Creación exitosa del contrato base EPS con prestador activo y datos homologados</p>
<p><strong>Given</strong> que existe un prestador activo con contrato vigente coincidente en Ariba<br>
<strong>And</strong> la sucursal cumple los criterios de validación (Activa, APLICA SIIFA, modelo vigente)<br>
<strong>And</strong> la modalidad de pago y el tipo de contrato están correctamente homologados<br>
<strong>When</strong> el integrador procesa el contrato EPS<br>
<strong>Then</strong> el contrato base se crea exitosamente en SIIFA con todos sus campos</p>

<p><strong>Scenario:</strong> Rechazo de contrato cuando el prestador no cumple los criterios de elegibilidad</p>
<p><strong>Given</strong> que un prestador está en estado "Retirado" o su CW no coincide con el contrato vigente<br>
<strong>When</strong> el integrador evalúa la elegibilidad del contrato<br>
<strong>Then</strong> el contrato no se crea en SIIFA y se registra el motivo del rechazo</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #979240, #979194, #972284, #972305, #935368.</em></p>""",
    },
    {
        "feature": 934436,
        "titulo": "Flujo crítico - Gestión de OtroSí y liquidaciones de contratos EPS",
        "tags": "EPS-Contratacion;flujo-critico",
        "tcs": [981732, 981738, 981741, 981760, 981762],
        "gherkin": """<p><strong>Feature:</strong> Gestión de modificaciones (OtroSí) y liquidaciones de contratos EPS en SIIFA</p>

<p><strong>Scenario:</strong> Creación de OtroSí por ampliación de vigencia cuando la fecha fin aumenta en Ariba</p>
<p><strong>Given</strong> que un contrato EPS vigente en Ariba tiene una fecha fin aumentada<br>
<strong>When</strong> el integrador detecta el cambio de vigencia<br>
<strong>Then</strong> se genera un OtroSí de ampliación de vigencia en SIIFA con el tipo de adición correcto</p>

<p><strong>Scenario:</strong> Liquidar solo la sucursal que cambió a "Inactiva" con causa "Terminación Contrato"</p>
<p><strong>Given</strong> que una sucursal del contrato EPS cambió a Inactiva con causa "Terminación Contrato"<br>
<strong>When</strong> el integrador procesa el evento de cambio de estado<br>
<strong>Then</strong> solo se liquida la sucursal afectada sin impactar las demás modalidades activas</p>

<p><strong>Scenario:</strong> Liquidar todas las modalidades cuando el contrato se cierra completamente en Ariba</p>
<p><strong>Given</strong> que el contrato EPS completo es cerrado en Ariba<br>
<strong>When</strong> el integrador detecta el cierre del contrato<br>
<strong>Then</strong> todas las modalidades activas del contrato se liquidan en SIIFA</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #981732, #981738, #981741, #981760, #981762.</em></p>""",
    },
    {
        "feature": 934436,
        "titulo": "Flujo crítico - Reconciliación y re-envío de contratos EPS rechazados",
        "tags": "EPS-Contratacion;flujo-critico",
        "tcs": [1032820, 1032823, 1005209, 1041518, 1005217],
        "gherkin": """<p><strong>Feature:</strong> Reconciliación y re-envío de contratos EPS rechazados por SIIFA</p>

<p><strong>Scenario:</strong> Creación de operación de población EPS cuando no existe en SIIFA</p>
<p><strong>Given</strong> que el integrador inicia el paso de reconciliación para un contrato EPS<br>
<strong>And</strong> la operación de población no existe en SIIFA<br>
<strong>When</strong> se ejecuta la reconciliación<br>
<strong>Then</strong> se crea la operación de población en SIIFA correctamente</p>

<p><strong>Scenario:</strong> Editar contrato rechazado y validar actualización en Firestore y SIIFA</p>
<p><strong>Given</strong> que un contrato EPS fue rechazado por SIIFA en un envío previo<br>
<strong>When</strong> el contrato es editado y reprocesado por el integrador<br>
<strong>Then</strong> el estado del contrato se actualiza correctamente en SIIFA<br>
<strong>And</strong> Firestore refleja el nuevo estado sincronizado</p>

<p><strong>Scenario:</strong> Optimización cuando la operación ya está sincronizada</p>
<p><strong>Given</strong> que la reconciliación evalúa una operación de población<br>
<strong>And</strong> la operación ya está correctamente sincronizada con SIIFA<br>
<strong>When</strong> se ejecuta el paso de reconciliación<br>
<strong>Then</strong> el sistema omite el reenvío y registra la optimización</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1032820, #1032823, #1005209, #1041518, #1005217.</em></p>""",
    },
    {
        "feature": 934436,
        "titulo": "Flujo crítico - Búsqueda de contratos EPS vía Apigee (GET)",
        "tags": "EPS-Contratacion;Apigee;flujo-critico",
        "tcs": [1008145, 1008153, 1008161, 1008169],
        "gherkin": """<p><strong>Feature:</strong> Búsqueda y consulta de contratos EPS a través del proxy Apigee (GET)</p>

<p><strong>Scenario:</strong> Búsqueda exitosa de un contrato EPS y sus módulos a través de Apigee</p>
<p><strong>Given</strong> que el proxy Apigee tiene habilitado el método GET para los módulos de contratación EPS<br>
<strong>And</strong> se dispone de los parámetros de búsqueda válidos (idContrato, idContratista, etc.)<br>
<strong>When</strong> se invoca el endpoint GET de búsqueda de contratos<br>
<strong>Then</strong> Apigee retorna exitosamente el contrato EPS con su información completa</p>

<p><strong>Scenario:</strong> Búsqueda exitosa de OtroSí, estado y operaciones de población vía Apigee</p>
<p><strong>Given</strong> que existen registros de OtroSí, estado y operaciones de población en SIIFA<br>
<strong>When</strong> se consultan a través de los proxies Apigee correspondientes<br>
<strong>Then</strong> cada endpoint retorna la información correcta del módulo consultado</p>

<p><em>Validado por los Casos de prueba enlazados (Related): #1008145, #1008153, #1008161, #1008169.</em></p>""",
    },
]

# ============================================================
# HELPERS
# ============================================================
def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def hijos_existentes(parent_id):
    """Retorna títulos de hijos directos del parent."""
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{parent_id}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h_json(), timeout=15)
    if r.status_code != 200:
        return []
    titulos = []
    for rel in r.json().get("relations", []):
        if "Child" in rel.get("rel", ""):
            eid = int(rel["url"].split("/")[-1])
            er = requests.get(
                f"{BASE}/{PROJ}/_apis/wit/workitems/{eid}?fields=System.Title&api-version=7.1",
                headers=h_json(), timeout=10
            )
            if er.status_code == 200:
                titulos.append(er.json()["fields"]["System.Title"])
    return titulos

def crear_historia(flujo):
    titulo = flujo["titulo"]
    body = [
        {"op": "add", "path": "/fields/System.Title",             "value": titulo},
        {"op": "add", "path": "/fields/System.Description",       "value": flujo["gherkin"]},
        {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": ACCEPTANCE_CRITERIA},
        {"op": "add", "path": "/fields/Custom.TipodeHistoria",   "value": "Historia"},
        {"op": "add", "path": "/fields/System.Tags",              "value": flujo["tags"]},
        {"op": "add", "path": "/fields/System.AreaPath",          "value": AREA_PATH},
        {"op": "add", "path": "/fields/System.IterationPath",     "value": ITERATION_PATH},
        {"op": "add", "path": f"/fields/{CAMPO_APM}",             "value": VALOR_APM},
        {"op": "add", "path": f"/fields/{CAMPO_MIGRACION}",       "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CTRL_AUTO}",         "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_REGULATORIO}",     "value": "No"},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/{PROJ}/_apis/wit/workitems/{flujo['feature']}"
        }},
    ]
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/$Historia?api-version=7.1"
    r = requests.post(url, headers=h_patch(), json=body, timeout=30)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Error creando historia: {r.status_code} {r.text[:200]}")
    return r.json()["id"]

def vincular_tc(historia_id, tc_id):
    body = [{"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Related",
        "url": f"{BASE}/{PROJ}/_apis/wit/workitems/{tc_id}",
        "attributes": {"comment": "TC que valida este Flujo Crítico"}
    }}]
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{historia_id}?api-version=7.1"
    r = requests.patch(url, headers=h_patch(), json=body, timeout=15)
    return r.status_code in (200, 201)

# ============================================================
# MAIN
# ============================================================
print(f"\n{'='*70}")
print(f"CREACION DE 11 FLUJOS CRITICOS — 3 dominios pendientes")
print(f"{'='*70}\n")

ids_creados = []
for i, flujo in enumerate(FLUJOS, 1):
    titulo = flujo["titulo"]
    print(f"[{i:02d}/{len(FLUJOS)}] {titulo[:65]}...")

    # Verificar que no existe ya
    existentes = hijos_existentes(flujo["feature"])
    if any(titulo.lower() in e.lower() or e.lower() in titulo.lower() for e in existentes):
        print(f"       SALTADO — ya existe un hijo con título similar en Feature #{flujo['feature']}")
        continue

    # Crear historia
    try:
        hid = crear_historia(flujo)
    except Exception as e:
        print(f"       ERROR al crear: {e}")
        continue

    # Vincular TCs
    ok = sum(1 for tc in flujo["tcs"] if vincular_tc(hid, tc))
    ids_creados.append(hid)
    print(f"       ✓ Creado #{hid} | {ok}/{len(flujo['tcs'])} TCs vinculados")

print(f"\n{'='*70}")
print(f"RESUMEN: {len(ids_creados)} flujos creados")
if ids_creados:
    print(f"IDs: {ids_creados}")
    print(f"\nAgregar estos IDs a verificar_enlaces_flujos.py:")
    print(f"  FLUJOS = [...IDs existentes... + {ids_creados}]")
print(f"{'='*70}\n")
