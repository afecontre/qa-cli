"""crear_flujos_mod3_mod4.py - Crea flujos críticos adicionales para MOD 3 y MOD 4."""
import requests, base64, os, json, io, sys, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")

def hdr():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

AREA     = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITER     = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"
ASIGNADO = "hamitavi@suramericana.com.co"

# Campos custom obligatorios en Historia
CAMPO_TIPO_HISTORIA     = "Custom.TipodeHistoria"
CAMPO_MIGRACION         = "Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3"
CAMPO_CTRL_AUTO         = "Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1"
CAMPO_REGULATORIO       = "Custom.Lahistoriacorrespondeauncumplimientoregulatorio"
CAMPO_APM               = "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14"
CAMPO_AC                = "Microsoft.VSTS.Common.AcceptanceCriteria"

ACCEPTANCE_CRITERIA_FLUJO = (
    "<div>Este Flujo Crítico de Negocio debe:<br>"
    "<ol><li>Estar documentado en Gherkin estricto (Feature/Scenario/Given/When/Then).</li>"
    "<li>Estar vinculado (Related) a los Casos de prueba que lo validan.</li>"
    "<li>Registrar trazabilidad de estados en SIIFA.</li></ol></div>"
)

# ────────────────────────────────────────────────────────────────
# FLUJOS MOD 3 — Feature padre: #1233091 (Seguimiento Facturas)
# ────────────────────────────────────────────────────────────────
FLUJOS_MOD3 = [
    {
        "titulo": "Flujo crítico - Cargue de glosas y respuesta a glosas de facturas a SIIFA",
        "descripcion": """Feature: Gestión de glosas de facturas en SIIFA

Scenario: Envío exitoso de glosa de factura a SIIFA vía Componente Integrador
    Given que el Componente Integrador recibe un evento de glosa de factura desde SaludWeb
    And el evento contiene los campos obligatorios: numeroFactura, idPrestador, motivoGlosa, valorGlosado
    And la factura asociada existe previamente radicada en SIIFA
    When el Componente Integrador procesa y envía la glosa a SIIFA
    Then SIIFA registra la glosa con estado "Glosada"
    And se persiste la glosa en la base de datos local con trazabilidad completa
    And se genera un evento de confirmación de glosa enviado al broker

Scenario: Envío exitoso de respuesta a glosa de factura a SIIFA
    Given que el Componente Integrador recibe un evento de respuesta a glosa desde SaludWeb
    And el evento contiene: numeroFactura, idPrestador, respuestaGlosa (Aceptada/Rechazada), valorAceptado
    And la glosa asociada existe en estado "Glosada" en la base de datos local
    When el Componente Integrador procesa la respuesta y la envía a SIIFA
    Then SIIFA actualiza el estado de la glosa según la respuesta
    And se persiste la respuesta en la base de datos local
    And se registra la trazabilidad del ciclo completo glosa-respuesta

Scenario: Rechazo de glosa por factura sin radicación previa en SIIFA
    Given que el Componente Integrador recibe un evento de glosa de factura
    And la factura asociada NO existe radicada en SIIFA
    When el Componente Integrador intenta procesar la glosa
    Then no se envía la glosa a SIIFA
    And se genera un error "Factura sin radicación previa para glosa"
    And el evento se envía a la cola de errores (dead letter queue)
    And se registra el intento fallido en el log de trazabilidad""",
    },
    {
        "titulo": "Flujo crítico - Trazabilidad y log de cargues en SIIFA (devoluciones y glosas)",
        "descripcion": """Feature: Trazabilidad de cargues de información a SIIFA

Scenario: Consulta exitosa del log de cargues de devoluciones y glosas en SIIFA
    Given que el usuario consulta la trazabilidad de cargues en SIIFA
    And existen registros de cargue de devoluciones y glosas para el período consultado
    And el usuario tiene los parámetros: idPrestador, fechaInicio, fechaFin
    When se ejecuta la consulta de trazabilidad en SIIFA
    Then se retorna la lista de cargues con su estado (Exitoso/Fallido/Pendiente)
    And cada registro incluye: fechaCargue, tipoInformacion, numeroFactura, estado, detalle
    And la respuesta se presenta paginada cuando supera el límite configurado

Scenario: Identificación de cargues fallidos para reprocesamiento
    Given que existen cargues fallidos en el log de trazabilidad de SIIFA
    And los cargues fallidos tienen motivo de error registrado
    When el sistema ejecuta el proceso de identificación de cargues fallidos
    Then se genera una lista de cargues pendientes de reprocesamiento
    And se clasifica cada fallo por tipo: error de validación, timeout, rechazo SIIFA
    And los cargues elegibles se marcan para reintentar en la siguiente ventana de procesamiento

Scenario: Ausencia de registros en el período consultado
    Given que el usuario consulta la trazabilidad para un período sin actividad
    And no existen cargues registrados en ese período para el prestador consultado
    When se ejecuta la consulta de trazabilidad
    Then se retorna una respuesta vacía con código 200
    And se muestra el mensaje "No se encontraron cargues en el período indicado"
    And no se genera ningún error en el sistema""",
    },
    {
        "titulo": "Flujo crítico - Parametrización de prestadores sin obligación de RIPS en SIIFA",
        "descripcion": """Feature: Parametrización de prestadores no obligados a generar RIPS

Scenario: Configuración exitosa de prestador exento de RIPS en SIIFA
    Given que el administrador requiere parametrizar un prestador como no obligado a RIPS
    And el idPrestador existe en el sistema y está activo
    And el prestador cumple los criterios regulatorios de exención de RIPS
    When se ejecuta la parametrización del prestador como no obligado a RIPS
    Then el prestador queda marcado en SIIFA con el indicador "No obligado a RIPS"
    And el cambio se registra en la auditoría del sistema con fecha y usuario responsable
    And los envíos futuros del prestador omiten la validación de RIPS sin generar error

Scenario: Validación de envío de factura para prestador exento de RIPS
    Given que el prestador está parametrizado como no obligado a generar RIPS
    And el Componente Integrador recibe una factura de dicho prestador sin datos RIPS
    When se procesa la factura en el flujo de cargue a SIIFA
    Then la factura se envía y acepta en SIIFA sin requerir campos RIPS
    And no se genera error de "RIPS obligatorio"
    And se registra en el log de trazabilidad la exención aplicada

Scenario: Intento de parametrizar prestador inexistente
    Given que el administrador intenta parametrizar un idPrestador que no existe en el sistema
    When se ejecuta la parametrización
    Then se rechaza la operación con error "Prestador no encontrado"
    And no se realiza ningún cambio en la base de datos de SIIFA
    And se registra el intento fallido en el log de auditoría""",
    },
    {
        "titulo": "Flujo crítico - Control de calidad de envíos de facturas EPS a SIIFA",
        "descripcion": """Feature: Control de calidad y ajuste de envíos de facturas a SIIFA EPS

Scenario: Ajuste y reenvío exitoso de factura rechazada por error de calidad
    Given que SIIFA rechazó una factura por inconsistencia en los datos enviados
    And el Componente Integrador registró el rechazo en el log de errores
    And el error es corregible (dato faltante, formato incorrecto, valor fuera de rango)
    When el proceso de control de calidad identifica y corrige el error
    Then la factura corregida se reenvía a SIIFA en el siguiente ciclo
    And SIIFA acepta la factura corregida con estado "Radicada"
    And se actualiza el registro de trazabilidad con el historial de corrección

Scenario: Detección de duplicado en envío de factura a SIIFA
    Given que el Componente Integrador intenta enviar una factura que ya fue radicada en SIIFA
    And el sistema detecta el número de factura ya registrado para el mismo prestador y período
    When se ejecuta la validación de idempotencia antes del envío
    Then se omite el reenvío y se registra como "duplicado detectado"
    And no se genera un doble registro en SIIFA
    And se notifica al sistema origen que la factura ya fue procesada previamente

Scenario: Reporte de inconsistencias de envíos a SIIFA en ventana de control
    Given que el proceso de control de calidad ejecuta su verificación periódica
    And existen diferencias entre los registros del Componente Integrador y el estado en SIIFA
    When se genera el reporte de inconsistencias
    Then el reporte incluye: facturas enviadas sin confirmación, facturas rechazadas sin reprocesar
    And el reporte está disponible para el equipo de soporte en el tablero de Data Studio
    And las inconsistencias críticas generan una alerta en el sistema de monitoreo""",
    },
]

# ────────────────────────────────────────────────────────────────
# FLUJOS MOD 4 — Feature padre: #1233357 (Seguimiento Pagos)
# ────────────────────────────────────────────────────────────────
FLUJOS_MOD4 = [
    {
        "titulo": "Flujo crítico - Conciliación y reenvío de reportes de pagos en SIIFA",
        "descripcion": """Feature: Conciliación de pagos y reenvío de reportes en SIIFA

Scenario: Proceso de conciliación exitosa de pagos entre EPS y SIIFA
    Given que SAP EPS genera el informe de conciliación de pagos del período
    And el informe contiene: numeroFactura, valorPagado, fechaPago, idPrestador
    And los registros del informe coinciden con los radicados en SIIFA
    When el Componente Integrador ejecuta el proceso de conciliación
    Then cada factura conciliada queda marcada en SIIFA con estado "Pagada"
    And se persiste el cruce de información en la base de datos local
    And se genera el reporte de conciliación exitosa con trazabilidad completa

Scenario: Reenvío de reporte de pagos con inconsistencias corregidas
    Given que existe un informe de conciliación previo con diferencias entre SAP y SIIFA
    And el equipo de operaciones identificó y corrigió las inconsistencias
    When se ejecuta el reenvío del informe de conciliación corregido
    Then SIIFA acepta el reporte corregido y actualiza los estados de las facturas
    And el sistema registra el historial de corrección (versión original vs. corregida)
    And se genera notificación de conciliación exitosa al sistema de origen

Scenario: Detección de pago duplicado durante la conciliación
    Given que el informe de conciliación incluye una factura ya marcada como "Pagada" en SIIFA
    When el proceso de conciliación valida cada registro del informe
    Then el registro duplicado se omite del procesamiento
    And se registra en el log de auditoría "Pago ya registrado previamente"
    And no se genera un doble cobro ni inconsistencia en SIIFA""",
    },
    {
        "titulo": "Flujo crítico - Notificación y confirmación de pagos a SIIFA",
        "descripcion": """Feature: Notificación de confirmación de pagos a SIIFA

Scenario: Notificación exitosa de confirmación de pago a SIIFA desde SAP
    Given que SAP EPS confirma el pago de una factura radicada en SIIFA
    And la confirmación incluye: numeroFactura, idPrestador, valorPagado, fechaConfirmacion
    And la factura existe en estado "Radicada" o "En proceso de pago" en SIIFA
    When el Componente Integrador envía la notificación de confirmación a SIIFA
    Then SIIFA actualiza el estado de la factura a "Confirmada como Pagada"
    And se persiste la confirmación en la base de datos local con el timestamp de operación
    And se genera evento de trazabilidad hacia el sistema de monitoreo

Scenario: Rechazo de confirmación de pago por factura en estado incorrecto
    Given que SAP EPS envía confirmación de pago para una factura en estado "Rechazada" en SIIFA
    When el Componente Integrador intenta registrar la confirmación
    Then SIIFA rechaza la operación con error "Estado de factura no permite confirmación de pago"
    And el Componente Integrador registra el rechazo en el log de errores
    And el evento se envía a la cola de errores para revisión del equipo de soporte

Scenario: Cruce de información EPS vs reporte SIIFA para validación de pagos
    Given que el equipo de operaciones solicita el cruce de información entre el reporte EPS y SIIFA
    And existen reportes de pagos en SAP EPS para el período consultado
    When se ejecuta el proceso de cruce de información
    Then el sistema genera un reporte comparativo: facturas en EPS vs. facturas en SIIFA
    And el reporte identifica brechas: facturas pagadas en EPS sin registro en SIIFA y viceversa
    And el reporte está disponible en el tablero de seguimiento con indicadores de reconciliación""",
    },
]

def crear_wi(parent_id, titulo, descripcion, wi_type="Historia"):
    """Crea un work item hijo de parent_id (tipo Historia)."""
    patch = [
        {"op": "add", "path": "/fields/System.Title",          "value": titulo},
        {"op": "add", "path": "/fields/System.Description",    "value": descripcion},
        {"op": "add", "path": "/fields/System.Tags",           "value": "SIIFA;flujo-critico"},
        {"op": "add", "path": "/fields/System.AreaPath",        "value": AREA},
        {"op": "add", "path": "/fields/System.IterationPath",   "value": ITER},
        {"op": "add", "path": "/fields/System.AssignedTo",      "value": ASIGNADO},
        {"op": "add", "path": f"/fields/{CAMPO_AC}",            "value": ACCEPTANCE_CRITERIA_FLUJO},
        {"op": "add", "path": f"/fields/{CAMPO_TIPO_HISTORIA}", "value": "Historia"},
        {"op": "add", "path": f"/fields/{CAMPO_MIGRACION}",     "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CTRL_AUTO}",     "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_REGULATORIO}",   "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_APM}",           "value": 1270},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"https://dev.azure.com/{ORG}/_apis/wit/workItems/{parent_id}",
            "attributes": {"isLocked": False},
        }},
    ]
    wi_type_enc = wi_type.replace(" ", "%20")
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/workitems/${wi_type_enc}?api-version=7.1",
        headers=hdr(), json=patch, timeout=20
    )
    if r.status_code in (200, 201):
        return r.json()["id"]
    print(f"  [ERROR {r.status_code}] {r.text[:200]}")
    return None

# Convertir descripción Gherkin a HTML básico
def gherkin_a_html(gherkin: str) -> str:
    lines = []
    for line in gherkin.strip().split("\n"):
        stripped = line.strip()
        if stripped.startswith("Feature:"):
            lines.append(f"<b>{stripped}</b>")
        elif stripped.startswith("Scenario:"):
            lines.append(f"<br><b>{stripped}</b>")
        elif stripped.startswith(("Given", "When", "Then", "And", "But")):
            lines.append(f"&nbsp;&nbsp;&nbsp;&nbsp;{stripped}")
        elif stripped:
            lines.append(stripped)
    return "<br>".join(lines)

print("=" * 70)
print("CREANDO FLUJOS CRÍTICOS MOD 3 — Feature #1233091")
print("=" * 70)
ids_mod3 = []
for flujo in FLUJOS_MOD3:
    html_desc = gherkin_a_html(flujo["descripcion"])
    wi_id = crear_wi(1233091, flujo["titulo"], html_desc)
    if wi_id:
        ids_mod3.append(wi_id)
        print(f"  ✓ #{wi_id}: {flujo['titulo'][:65]}")
    time.sleep(0.5)

print()
print("=" * 70)
print("CREANDO FLUJOS CRÍTICOS MOD 4 — Feature #1233357")
print("=" * 70)
ids_mod4 = []
for flujo in FLUJOS_MOD4:
    html_desc = gherkin_a_html(flujo["descripcion"])
    wi_id = crear_wi(1233357, flujo["titulo"], html_desc)
    if wi_id:
        ids_mod4.append(wi_id)
        print(f"  ✓ #{wi_id}: {flujo['titulo'][:65]}")
    time.sleep(0.5)

print()
print(f"MOD 3 nuevos flujos: {ids_mod3}")
print(f"MOD 4 nuevos flujos: {ids_mod4}")
print("Listo. Ahora ejecuta crear_tcs_desde_descripcion.py para generar TCs hijos.")
