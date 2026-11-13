"""Refina los 3 TCs de HT 1242680 (proxy Direccionamiento) y crea un 4to.

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1242680
PERFIL = "http://fhir.sura.com.co/rda/StructureDefinition/MedicationRequestAddressingRDA"
STORE = "gcp-relevant-ws1-RDAMedicamentos-R4"
FEATURE = "Feature: Proxy Direccionamiento para recepción del MedicationRequestAddressing"

PRECOND = [
    'Given que el proxy "Direccionamiento" está desplegado en Apigee QA y cuento con las credenciales de consumo vigentes del Microintegrador de SaludWeb',
]
IDENT = (f'And el recurso tiene un identifier con system "https://saludweb.com" y un valor único '
         f'que no existe previamente en el FHIR store QA "{STORE}"')
PUBSUB_SUB = ('And tengo una suscripción de prueba al tópico Pub/Sub configurado en las notificaciones '
              'del FHIR store')

TCS = {
    1258972: {
        "titulo": None,
        "gherkin": [
            FEATURE, "",
            "Scenario: MedicationRequestAddressing válido es aceptado por el proxy, persistido en Healthcare API y publicado en Pub/Sub",
            *PRECOND,
            f'And tengo un MedicationRequestAddressing en FHIR JSON conforme al perfil "{PERFIL}", clonado de un recurso real del FHIR store',
            IDENT,
            PUBSUB_SUB,
            'When envío el recurso con POST al proxy "Direccionamiento" con Content-Type "application/fhir+json"',
            "Then el proxy responde de forma síncrona HTTP 200 OK",
            'And el cuerpo de la respuesta contiene el MedicationRequest con el "id" y el "meta.versionId" asignados por Healthcare API',
            'And al consultar GET /MedicationRequest?identifier=https://saludweb.com|{valor} en el FHIR store se obtiene exactamente 1 recurso',
            "And el recurso persistido conserva sin alteraciones el meta.profile, identifier, status, intent, subject, requester, medicationCodeableConcept y dispenseRequest enviados",
            'And en la suscripción Pub/Sub se recibe un mensaje con atributos action "CreateResource" y resourceType "MedicationRequest", cuyo nombre de recurso termina en "/MedicationRequest/{id}" devuelto en la respuesta',
        ],
    },
    1258973: {
        "titulo": None,
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: MedicationRequestAddressing con error estructural es rechazado sin persistirse ni publicarse",
            *PRECOND,
            f'And tengo un MedicationRequestAddressing válido según el perfil "{PERFIL}"',
            IDENT,
            PUBSUB_SUB,
            'And le aplico la alteración "<alteracion>" de tipo "<tipo_error>"',
            'When envío el recurso alterado con POST al proxy "Direccionamiento"',
            "Then el proxy responde de forma síncrona con HTTP 400 Bad Request (o 4xx equivalente)",
            'And el cuerpo de la respuesta es un OperationOutcome con al menos un issue de severity "error" cuyo diagnostics o expression identifica el elemento "<elemento>"',
            "And al consultar GET /MedicationRequest?identifier=https://saludweb.com|{valor} en el FHIR store se obtienen 0 recursos",
            "And no se recibe ningún mensaje nuevo en la suscripción Pub/Sub durante una ventana de 2 minutos",
            "",
            "Examples:",
            "| tipo_error | alteracion | elemento |",
            '| estructura | resourceType "MedicationReqest" | resourceType |',
            "| cardinalidad | eliminar subject (1..1) | subject |",
            "| cardinalidad | eliminar authoredOn (1..1) | authoredOn |",
            '| tipo de dato | reportedBoolean = "true" (texto en vez de boolean) | reportedBoolean |',
            '| valor obligatorio | intent = "" (vacío) | intent |',
            "| JSON mal formado | cuerpo JSON truncado (sin cierre de llaves) | cuerpo de la petición |",
        ],
    },
    1258974: {
        "titulo": None,
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: Valores fuera de catálogos ministeriales no son validados en la recepción síncrona",
            *PRECOND,
            f'And tengo un MedicationRequestAddressing estructuralmente válido según el perfil "{PERFIL}"',
            IDENT,
            PUBSUB_SUB,
            'And reemplazo "<elemento>" por "<valor>", que respeta el tipo de dato y la cardinalidad pero no existe en el catálogo ministerial "<catalogo>"',
            'When envío el recurso con POST al proxy "Direccionamiento"',
            "Then el proxy responde de forma síncrona HTTP 200 OK",
            'And la respuesta no contiene issues de severity "error" asociados a terminologías, catálogos gubernamentales o reglas de negocio del Ministerio',
            "And al consultar GET /MedicationRequest?identifier=https://saludweb.com|{valor} en el FHIR store se obtiene exactamente 1 recurso con el valor enviado",
            "And en la suscripción Pub/Sub se recibe el mensaje del recurso creado, para que su validación ministerial ocurra en el microservicio RDA Medications o en la API del Gobierno",
            "",
            "Examples:",
            "| elemento | valor | catalogo |",
            "| statusReason.coding.code | ND99 | MipresCausasNoDireccionamiento |",
            "| medicationCodeableConcept.coding.code | 9Z999999 | IUMPrimerNivel |",
            "| dispenseRequest.performer.identifier.value | NIT con formato válido no registrado como gestor farmacéutico | DIAN / gestores farmacéuticos |",
        ],
    },
}

NUEVO = {
    "titulo": "Aceptación de MedicationRequestAddressing sin referencias FHIR gubernamentales (referencias lógicas por identifier)",
    "nivel": "Integración",
    "prioridad": 1,
    "gherkin": [
        FEATURE, "",
        "Scenario: Recurso con referencias lógicas a paciente, prescriptor, EAPB y gestor farmacéutico es aceptado sin resolver referencias",
        *PRECOND,
        f'And tengo un MedicationRequestAddressing conforme al perfil "{PERFIL}" en el que subject, requester, dispenseRequest.performer y supportingInformation (PrescriberPractitioner y CareDeliveryOrganization) se envían solo con "identifier" y "display", sin el elemento "reference"',
        "And en el FHIR store no existen recursos Patient, Practitioner, Organization ni Location para esos identificadores",
        IDENT,
        PUBSUB_SUB,
        'When envío el recurso con POST al proxy "Direccionamiento"',
        "Then el proxy responde de forma síncrona HTTP 200 OK",
        "And la Healthcare API no rechaza el recurso por referencias no resueltas ni por integridad referencial",
        'And el recurso persistido conserva las referencias lógicas tal como se enviaron, sin que se agregue un elemento "reference"',
        "And en la suscripción Pub/Sub se recibe el mensaje del recurso creado",
    ],
}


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
    for tc_id, d in TCS.items():
        print(f"\n===== TC #{tc_id} (actualizar Description) =====")
        print("\n".join(d["gherkin"]))
    print("\n===== NUEVO TC (hijo de HT #%d) =====" % HT)
    print("Título:", NUEVO["titulo"])
    print("\n".join(NUEVO["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    ado = ADO(Config())
    org = ado._wit("").rsplit("/_apis", 1)[0]
    ref = ado.get_wi(1258972)["fields"]
    nota = ("<div>Gherkin refinado: datos concretos (perfil, FHIR store QA, identifier único), "
            "verificación de persistencia por búsqueda y de publicación en Pub/Sub. "
            "Contenido derivado de los criterios de aceptación de la HT #%d.</div>" % HT)
    for tc_id, d in TCS.items():
        ops = [{"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print(tc_id, r.status_code)

    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": NUEVO["titulo"]},
        {"op": "add", "path": "/fields/System.Description", "value": a_html(NUEVO["gherkin"])},
        {"op": "add", "path": "/fields/System.AreaPath", "value": ref["System.AreaPath"]},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ref["System.IterationPath"]},
        {"op": "add", "path": "/fields/System.AssignedTo", "value": ref["System.AssignedTo"]["uniqueName"]},
        {"op": "add", "path": "/fields/Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390", "value": "Manual"},
        {"op": "add", "path": "/fields/Custom.Fase", "value": "Construcción"},
        {"op": "add", "path": "/fields/Custom.Niveldeprueba", "value": NUEVO["nivel"]},
        {"op": "add", "path": "/fields/Custom.Prioridaddecaso", "value": NUEVO["prioridad"]},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{org}/_apis/wit/workItems/{HT}"}},
    ]
    r = ado._req("POST", ado._wit("workitems/$Caso%20de%20prueba?api-version=7.1"),
                 headers=ado._headers(patch=True), json=ops, timeout=30)
    print("nuevo", r.status_code, r.json().get("id") if r.ok else r.text[:400])


if __name__ == "__main__":
    main()
