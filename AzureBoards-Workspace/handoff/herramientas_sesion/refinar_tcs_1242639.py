"""Refines the TCs of HT 1242639 (Resolver Referencias a Recursos del Gobierno: Composition) against the 4 scenarios of the
current acceptance criteria (revision of 2026-12-01).

Mapping: 1258880 -> scenario 1, 1258878 -> scenario 2 (old local-cache design retired), 1258879 -> scenario 3, new TC -> scenario 4.
Dry-run by default. Use --aplicar to write to ADO.
"""
import html
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1242639
FEATURE = "Feature: Consulta del Composition (código vida) en los servicios gubernamentales desde el microservicio RDA-Medication"
PRECOND = [
    "Given que el microservicio RDA-Medication desencoló de Pub/Sub un MedicationRequestAddressing de SaludWeb del paciente CC "
    "\"1037600201\", EAPB \"EPS010\" y el rango de fechas de la prescripción original",
    "And el recurso superó la normalización",
    "And el microservicio tiene acceso válido a los servicios FHIR gubernamentales (Vulcano) a través de los proxies de Apigee",
]
ENDPOINT = "el endpoint /Composition/$consultar-rda-con-prescripcion-eapb con los parámetros disponibles"

TCS = {
    1258880: {
        "titulo": "Consulta exitosa: el Composition se encuentra en los servicios gubernamentales y se extrae su id",
        "gherkin": [
            FEATURE, "",
            "Scenario: Consulta exitosa - Composition encontrado", *PRECOND,
            f"When el microservicio consulta {ENDPOINT}",
            "Then el gobierno retorna HTTP 200 con al menos un recurso Composition",
            "And el microservicio extrae el Composition.id del resultado para usarlo como entrada en la obtención del detalle del RDA",
            "And registra en logs el Composition.id obtenido y los parámetros de búsqueda utilizados",
        ],
    },
    1258878: {
        "titulo": "Múltiples Compositions encontrados: selección del más relevante con registro de candidatos, elegido y criterio",
        "gherkin": [
            FEATURE, "",
            "Scenario: Múltiples Compositions encontrados - selección del más relevante",
            *PRECOND,
            "And el gobierno retorna más de un Composition para los parámetros de búsqueda",
            f"When el microservicio consulta {ENDPOINT} y procesa la lista de resultados",
            "Then aplica una lógica de desambiguación para seleccionar el Composition más relevante",
            "And registra en logs cuántos candidatos fueron encontrados, cuál fue seleccionado y bajo qué criterio",
            "And usa el Composition.id seleccionado como entrada para la obtención del detalle del RDA",
        ],
    },
    1258879: {
        "titulo": "Composition no encontrado (HTTP 404 o sin resultados): log de advertencia y marcado como desacoplado",
        "gherkin": [
            FEATURE, "",
            "Scenario: Composition no encontrado", *PRECOND,
            f"When consulta {ENDPOINT} y el gobierno retorna HTTP 404 o una respuesta vacía sin resultados",
            "Then el microservicio registra en logs un evento de advertencia indicando que no se encontró Composition, "
            "incluyendo los parámetros de búsqueda utilizados",
            "And marca internamente el MedicationRequestAddressing como desacoplado",
            "And continúa el flujo sin bloquear el procesamiento",
        ],
    },
}

NUEVOS = [
    {
        "titulo": "Error transitorio en los servicios gubernamentales: reintentos, marcado como desacoplado y continuidad del flujo",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            FEATURE, "",
            "Scenario: Error transitorio en la consulta del Composition - Reintento", *PRECOND,
            f"When consulta {ENDPOINT} y la respuesta es un error transitorio (timeout, HTTP 503 o HTTP 429)",
            "Then ejecuta la política de reintentos",
            "And si tras el número configurable de reintentos (3) el servicio sigue sin responder, registra el evento",
            "And marca el MedicationRequestAddressing como desacoplado",
            "And continúa el flujo sin descartar el mensaje",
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
    ref = ado.get_wi(1258880)["fields"]
    nota = ("<div>Gherkin refinado según los criterios de aceptación vigentes de la HT #%d: consulta del Composition en los "
            "servicios gubernamentales (se retira el diseño de caché local).</div>" % HT)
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
