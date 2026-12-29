"""Refina los 3 TC de la HT 1242763 (Implementar un sistema de logging estructurado que permita la trazabilidad)
al criterio de aceptación vigente, con Gherkin 100% en español, y crea 1 TC nuevo para el Escenario 4 (observabilidad y auditoría).

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1242763
REF = 1259011
CARACT = "Característica: Logging estructurado y trazabilidad del microservicio RDA-Medication"
ENVIADO = "Dado que el microservicio RDA-Medication envió un MedicationRequestAddressing al Ministerio de Salud"

TCS = {
    1259011: {
        "titulo": "Emitir logs estructurados y correlacionables ante operaciones exitosas del microservicio RDA-Medication",
        "gherkin": [
            CARACT, "",
            "Escenario: Registro estructurado de operaciones exitosas",
            "Dado que el microservicio RDA-Medication procesó exitosamente un MedicationRequestAddressing "
            "(por ejemplo: desencolado, transformado, con referencias resueltas y enviado acoplado o desacoplado)",
            "Cuando se completa cada etapa clave del procesamiento "
            "(por ejemplo: recepción del mensaje de Pub/Sub, resolución de referencias y envío al Ministerio)",
            "Entonces el microservicio emite logs estructurados utilizando el framework de logging del arquetipo de la Plataforma Digital",
            "Y cada log incluye los siguientes campos:",
            "| campo | contenido esperado |",
            "| timestamp | fecha y hora de la operación |",
            "| correlation_id o transaction_id | identificador que vincula todos los eventos de un mismo MedicationRequestAddressing |",
            "| event_type | por ejemplo MedicationRequestAddressingReceived, ReferencesResolved o MedicationRequestAddressingSent |",
            "| status | por ejemplo SUCCESS |",
            "| resource_id | identificador del MedicationRequestAddressing o del recurso principal |",
            "| message | mensaje descriptivo del evento |",
            "| context_data | datos relevantes, por ejemplo el tipo de envío (acoplado o desacoplado) |",
        ],
    },
    1259012: {
        "titulo": "Registrar un log estructurado de error de negocio cuando el Ministerio responde con un código 4xx",
        "gherkin": [
            CARACT, "",
            "Escenario: Registro estructurado de errores de negocio (HTTP 4xx)",
            ENVIADO,
            "Y el Ministerio de Salud responde con un código HTTP 4xx (por ejemplo 400 Bad Request o 409 Conflict) "
            "que indica un error de validación de negocio o de estructura",
            "Cuando el microservicio RDA-Medication procesa esta respuesta",
            "Entonces emite un log de error estructurado con status FAILED y error_type BUSINESS_ERROR",
            "Y el log incluye los detalles del error recibido del Ministerio, como el OperationOutcome si está disponible",
            "Y el log indica que el mensaje se enviará a la Dead Letter Queue (DLQ) y que se notificará a SaludWeb vía RabbitMQ",
            "Y el microservicio registra el error detallado en sus logs",
        ],
    },
    1259013: {
        "titulo": "Registrar logs de reintentos ante errores de infraestructura (5xx) y el agotamiento de los reintentos",
        "gherkin": [
            CARACT, "",
            "Escenario: Registro estructurado de errores de infraestructura (HTTP 5xx) y reintentos",
            "Dado que el microservicio RDA-Medication intentó enviar un MedicationRequestAddressing al Ministerio de Salud",
            "Y el Ministerio responde con un código HTTP 5xx (por ejemplo 500 Internal Server Error o 504 Gateway Timeout) "
            "o se produce un error de conexión o timeout",
            "Cuando el microservicio procesa esta respuesta y activa el mecanismo de reintentos",
            "Entonces emite un log de advertencia o error estructurado con status RETRYING y error_type TECHNICAL_ERROR",
            "Y el log incluye los detalles del error HTTP 5xx o de la falla de conexión",
            "Y el log indica el número de intento actual y la configuración del retardo antes del próximo reintento",
            "Y si se agotan los reintentos, el log final indica status FAILED_RETRY_LIMIT y que el mensaje se enviará a la Dead Letter Queue (DLQ)",
            "Y el microservicio no emite una notificación a SaludWeb por RabbitMQ por cada reintento fallido",
            "Y el microservicio registra el error detallado en sus logs",
        ],
    },
}

NUEVOS = [
    {
        "nivel": "Integración",
        "prioridad": 2,
        "titulo": "Logs consultables en la plataforma de observabilidad, con correlación de eventos y datos suficientes para auditoría y monitoreo",
        "gherkin": [
            CARACT, "",
            "Escenario: Cumplimiento de estándares de observabilidad y auditoría",
            "Dado que el microservicio RDA-Medication genera logs estructurados",
            "Cuando se revisan los logs a través de la plataforma de observabilidad de la Plataforma Digital (por ejemplo, Dynatrace)",
            "Entonces los logs son fáciles de consultar y analizar, y permiten correlacionar los eventos de un mismo "
            "MedicationRequestAddressing a lo largo de todo su ciclo de vida en el microservicio",
            "Y el formato de los logs se adhiere a los estándares definidos en el arquetipo para facilitar su procesamiento por herramientas "
            "de monitoreo y análisis",
            "Y los logs permiten identificar la fecha y hora de cada petición, el usuario o sistema que realizó la acción, el tipo de operación "
            "y el estado de la transacción (éxito, error o rechazo)",
            "Y los logs permiten monitorear errores y alertas (picos de 4xx y 5xx, latencia alta)",
        ],
    },
]


def a_html(lineas):
    out = []
    for ln in lineas:
        if not ln:
            out.append("<div>&nbsp; </div>")
            continue
        sangria = "" if ln.startswith(("Característica", "Escenario", "Esquema", "Ejemplos")) else "&nbsp;" * 4
        if ln.startswith("|"):
            sangria = "&nbsp;" * 8
        out.append(f"<div>{sangria}{html.escape(ln, quote=True)} </div>")
    return "".join(out)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc_id, d in TCS.items():
        actual = ado.get_wi(tc_id)["fields"]["System.Title"]
        print(f"\n===== TC #{tc_id} (actualizar título y Description) =====")
        print("Título actual:", actual)
        print("Título nuevo: ", d["titulo"])
        print("\n".join(d["gherkin"]))
    for n in NUEVOS:
        print(f"\n===== NUEVO TC (hijo de HT #{HT}) · nivel {n['nivel']} · prioridad {n['prioridad']} =====")
        print("Título:", n["titulo"])
        print("\n".join(n["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    org = ado._wit("").rsplit("/_apis", 1)[0]
    ref = ado.get_wi(REF)["fields"]
    nota = ("<div>Gherkin traducido a español y alineado con los criterios de aceptación vigentes de la HT #%d "
            "(escenarios 1 a 3). El Escenario 4 (observabilidad y auditoría) se cubre con un caso nuevo.</div>" % HT)
    for tc_id, d in TCS.items():
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": d["titulo"]},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print(tc_id, r.status_code)
    for n in NUEVOS:
        ops = [
            {"op": "add", "path": "/fields/System.Title", "value": n["titulo"]},
            {"op": "add", "path": "/fields/System.Description", "value": a_html(n["gherkin"])},
            {"op": "add", "path": "/fields/System.AreaPath", "value": ref["System.AreaPath"]},
            {"op": "add", "path": "/fields/System.IterationPath", "value": ref["System.IterationPath"]},
            {"op": "add", "path": "/fields/System.AssignedTo", "value": ref["System.AssignedTo"]["uniqueName"]},
            {"op": "add", "path": "/fields/Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390", "value": "Manual"},
            {"op": "add", "path": "/fields/Custom.Fase", "value": "Construcción"},
            {"op": "add", "path": "/fields/Custom.Niveldeprueba", "value": n["nivel"]},
            {"op": "add", "path": "/fields/Custom.Prioridaddecaso", "value": n["prioridad"]},
            {"op": "add", "path": "/relations/-", "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse", "url": f"{org}/_apis/wit/workItems/{HT}"}},
        ]
        r = ado._req("POST", ado._wit("workitems/$Caso%20de%20prueba?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print("nuevo", r.status_code, r.json().get("id") if r.ok else r.text[:400])


if __name__ == "__main__":
    main()
