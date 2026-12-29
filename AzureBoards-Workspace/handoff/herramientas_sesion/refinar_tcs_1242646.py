"""Refines the TCs of HT 1242646 (HT - Construir y Enviar MedicationRequestAddresing desacoplado) against the criteria
revised on 2026-12-02. Removed validations: notify SaludWeb and dead-letter queue (scenarios 4 and 5), exponential backoff (5).
Dry-run by default. Use --aplicar to write to ADO.
"""
import html
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1242646
FEATURE = "Feature: Construcción y envío de un MedicationRequestAddressing desacoplado"
CONSTRUIDO = "Given que el microservicio RDA-Medication construyó un MedicationRequestAddressing en modo desacoplado"

TCS = {
    1258899: {
        "titulo": "Construir y enviar exitosamente un MedicationRequestAddressing desacoplado al Ministerio de Salud",
        "gherkin": [
            FEATURE, "",
            "Scenario: Envío exitoso de un MedicationRequestAddressing desacoplado",
            CONSTRUIDO,
            "When se invoca el endpoint /MedicationRequest/$enviar-direccionamiento del Ministerio a través de Apigee",
            "Then el Ministerio de Salud retorna HTTP 200 OK",
            "And el microservicio registra en logs que el envío fue exitoso en modo desacoplado, incluyendo qué referencias fueron "
            "resueltas y cuáles no",
            "And notifica el éxito a SaludWeb vía RabbitMQ, incluyendo el identificador gubernamental del MedicationRequestAddressing "
            "si el Ministerio lo retorna",
        ],
    },
    1258900: {
        "titulo": "Registrar el OperationOutcome en logs cuando el Ministerio rechaza el desacoplado con HTTP 400",
        "gherkin": [
            FEATURE, "",
            "Scenario: El Ministerio rechaza el MedicationRequestAddressing desacoplado con HTTP 400",
            "Given que el microservicio envió un MedicationRequestAddressing desacoplado",
            "When el Ministerio rechaza el recurso con HTTP 400 Bad Request",
            "Then el microservicio registra en logs el OperationOutcome completo recibido, incluyendo el campo o regla que generó el rechazo",
        ],
    },
    1258901: {
        "titulo": "Reintentar el envío ante una falla transitoria del Ministerio y registrar el fallo al agotar los reintentos",
        "gherkin": [
            FEATURE, "",
            "Scenario: Falla transitoria de la plataforma del gobierno durante el envío",
            "Given que el microservicio intenta enviar un MedicationRequestAddressing desacoplado",
            "When la plataforma del gobierno responde con un error transitorio (HTTP 5xx o timeout)",
            "Then el microservicio ejecuta una política de reintentos",
            "And si tras el número configurable de reintentos (3) el error persiste, registra el fallo en logs",
        ],
    },
}

NUEVOS = [
    {
        "titulo": "Construcción de referencias desacopladas con formato #identificador y marcado del recurso como desacoplado",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: Construcción correcta de referencias desacopladas",
            "Given que el microservicio agotó los intentos de resolución de una o más referencias gubernamentales",
            "When se construye el JSON FHIR del MedicationRequestAddressing",
            "Then cada referencia no resuelta se construye con el formato \"#identificador\" según la convención, "
            "por ejemplo \"<ejemplo>\" para <recurso>",
            "And cada referencia que sí fue resuelta incluye el ID FHIR gubernamental completo, por ejemplo \"Organization/uuid-gubernamental\"",
            "And los campos type, identifier y display de cada referencia se completan con los datos originales de SaludWeb en ambos modos",
            "And el recurso se marca internamente como desacoplado", "",
            "Examples:",
            "| recurso | formato | ejemplo |",
            "| Paciente | #tipoDocumento-numeroDocumento | #CC-1037600201 |",
            "| Profesional Prescriptor | #tipoDocumento-numeroDocumento | #CC-{numeroDocumento} |",
            "| Organización IPS | #codigoHabilitacion | #0500104259 |",
            "| EAPB | #codigoEAPB | #EPS010 |",
            "| Gestor Farmacéutico | #GFA-NIT | #GFA-860007336 |",
        ],
    },
    {
        "titulo": "Datos mínimos incompletos: no se construye la referencia desacoplada y se registra el campo ausente",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: Validación de datos mínimos para construir la referencia desacoplada",
            "Given que el microservicio va a construir una referencia en modo desacoplado",
            "And los datos originales de SaludWeb necesarios para construir el #identificador tienen \"<campo>\" incompleto o ausente",
            "When el microservicio intenta construir la referencia",
            "Then no construye una referencia con datos incompletos",
            "And registra en logs qué campo está ausente e impide la construcción", "",
            "Examples:",
            "| campo |",
            "| tipo de documento nulo |",
            "| NIT vacío |",
        ],
    },
]


def a_html(lineas):
    out = []
    for ln in lineas:
        if not ln:
            out.append("<div>&nbsp; </div>")
            continue
        sangria = "" if ln.startswith(("Feature", "Scenario", "Examples")) else "&nbsp;" * 4
        if ln.startswith("|"):
            sangria = "&nbsp;" * 8
        out.append(f"<div>{sangria}{html.escape(ln, quote=True)} </div>")
    return "".join(out)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc_id, d in TCS.items():
        f = ado.get_wi(tc_id)["fields"]
        print(f"\n===== TC #{tc_id} [{f['System.State']}] (actualizar título y Description) =====")
        print("Título actual:", f["System.Title"])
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
    ref = ado.get_wi(1258899)["fields"]
    nota = ("<div>Gherkin refinado según los criterios de aceptación vigentes de la HT #%d (revisión del 2026-12-02): "
            "se retiran la notificación a SaludWeb por falla, la cola de mensajes fallidos y el backoff exponencial.</div>" % HT)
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
