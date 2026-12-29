"""Refina los TC de HT 1242640 (Resolver Referencias Patient) y HT 1242643 (Resolver Referencias Practitioner)
según los criterios de aceptación vigentes (resolución desde el Bundle del RDA en memoria, sin caché local) y crea
los TC nuevos para los escenarios que no tenían cobertura.

Dry-run por defecto. Con --aplicar escribe en ADO.  Solo una HT:  --ht 1242640  |  --ht 1242643
Patrón: refinar_tcs_1242641.py
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from qa_core import ADO, Config  # noqa: E402

BUNDLE = ("And el microservicio tiene en memoria el Bundle (transaction-response) retornado por "
          "GET /Composition/{id}/$document para el Composition del RDA")
SIN_GOBIERNO = "And no se realiza ninguna consulta adicional a servicios gubernamentales"
NORMALIZADO = "And el recurso superó la normalización y la consulta del Composition del paciente CC \"1037600201\""

# ------------------------------------------------------------------ HT 1242640 · Patient
FEAT_P = "Feature: Resolución de la referencia al recurso Patient desde el Bundle del RDA en el MedicationRequestAddressing"
PRE_P = [
    "Given que el microservicio RDA-Medication desencoló de Pub/Sub un MedicationRequestAddressing de SaludWeb sin referencias "
    "gubernamentales, con paciente identificado por el documento CC \"1037600201\"",
    NORMALIZADO,
]

PATIENT = {
    "ht": 1242640,
    "existentes": {
        1258881: {
            "titulo": "Resolución exitosa del Patient desde el Bundle del RDA en formato acoplado",
            "gherkin": [
                FEAT_P, "",
                "Scenario: El Patient se encuentra en el Bundle y se mapea en formato acoplado",
                *PRE_P, BUNDLE,
                "And el Bundle contiene un recurso con resourceType \"Patient\"",
                "When el microservicio recorre las entradas del Bundle buscando el recurso con resourceType \"Patient\"",
                "Then localiza el Patient y extrae Patient.id, identifier, name, gender y birthDate",
                "And actualiza MedicationRequest.subject.reference con la referencia acoplada \"Patient/{Patient.id}\"",
                "And registra en logs el Patient.id resuelto y el número de documento asociado",
                SIN_GOBIERNO,
            ],
        },
        1258883: {
            "titulo": "Patient con campos obligatorios incompletos: se mapean solo los campos disponibles",
            "gherkin": [
                FEAT_P, "",
                "Scenario Outline: El Patient del Bundle llega con un campo obligatorio ausente o vacío",
                *PRE_P, BUNDLE,
                "And el Bundle contiene el recurso Patient, pero \"<campo>\" está ausente o vacío",
                "When el microservicio extrae los datos del Patient",
                "Then mapea en el MedicationRequestAddressing únicamente los campos disponibles",
                "And registra en logs el campo incompleto \"<campo>\" y el Patient.id afectado si está disponible", "",
                "Examples:",
                "| campo |",
                "| Patient.id |",
                "| Patient.identifier |",
                "| Patient.name |",
            ],
        },
        1258882: {
            "titulo": "Bundle sin recurso Patient: referencia desacoplada y continuidad del flujo",
            "gherkin": [
                FEAT_P, "",
                "Scenario: El Bundle no contiene un recurso Patient",
                *PRE_P, BUNDLE,
                "And el Bundle no contiene ningún recurso con resourceType \"Patient\"",
                "When el microservicio recorre las entradas del Bundle buscando el recurso Patient",
                "Then registra en logs una advertencia indicando que el Bundle no contiene un recurso Patient, con el Composition.id consultado",
                "And marca el MedicationRequestAddressing como desacoplado, porque MedicationRequest.subject es obligatorio (1..1)",
                "And construye la referencia al Patient con el formato \"#tipoDocumento-numeroDocumento\" usando los identificadores "
                "originales de SaludWeb: subject \"#CC-1037600201\"",
                "And el flujo continúa sin interrupciones con las referencias que sí pudieron resolverse",
            ],
        },
    },
    "nuevos": [
        {
            "titulo": "Consistencia entre el Patient del Bundle y el paciente del MedicationRequestAddressing de SaludWeb",
            "nivel": "Integración", "prioridad": 2,
            "gherkin": [
                FEAT_P, "",
                "Scenario: Los identificadores del Patient del Bundle y de SaludWeb coinciden",
                *PRE_P, BUNDLE,
                "And Patient.identifier[0].value del Bundle es \"1037600201\", igual al documento del paciente de SaludWeb",
                "When el microservicio compara ambos identificadores",
                "Then procede con el enriquecimiento normalmente, con la referencia acoplada \"Patient/{Patient.id}\"", "",
                "Scenario: Los identificadores del Patient del Bundle y de SaludWeb no coinciden",
                *PRE_P, BUNDLE,
                "And Patient.identifier[0].value del Bundle es \"TEST123456\", distinto del documento \"1037600201\" del paciente de SaludWeb",
                "When el microservicio compara ambos identificadores",
                "Then registra en logs una advertencia de inconsistencia indicando ambos valores",
                "And prioriza el identificador gubernamental del Bundle para el enriquecimiento",
                "And registra en logs la decisión tomada",
            ],
        },
        {
            "titulo": "Bundle del RDA no disponible: el Patient se construye desacoplado sin consultar al Gobierno",
            "nivel": "Integración", "prioridad": 2,
            "gherkin": [
                FEAT_P, "",
                "Scenario: La obtención del detalle del RDA no se completó y no hay Bundle en memoria",
                *PRE_P,
                "And la HT anterior (Resolver Referencia al Composition: Obtención del Detalle del RDA) no pudo completarse y no hay Bundle en memoria",
                "When el microservicio intenta ejecutar la resolución del Patient",
                "Then no realiza ninguna consulta adicional a servicios gubernamentales",
                "And marca el MedicationRequestAddressing como desacoplado para el campo subject",
                "And construye la referencia al Patient con el formato \"#tipoDocumento-numeroDocumento\" usando los datos originales "
                "de SaludWeb: subject \"#CC-1037600201\"",
            ],
        },
    ],
}

# ------------------------------------------------------------------ HT 1242643 · Practitioner
FEAT_R = "Feature: Resolución de la referencia al recurso Practitioner desde el Bundle del RDA en el MedicationRequestAddressing"
PRE_R = [
    "Given que el microservicio RDA-Medication desencoló de Pub/Sub un MedicationRequestAddressing de SaludWeb sin referencias "
    "gubernamentales, con supportingInformation:PrescriberPractitioner identificado por el documento del prescriptor CC \"71391945\"",
    NORMALIZADO,
]

PRACTITIONER = {
    "ht": 1242643,
    "existentes": {
        1258890: {
            "titulo": "Resolución exitosa del Practitioner prescriptor desde el Bundle del RDA en formato acoplado",
            "gherkin": [
                FEAT_R, "",
                "Scenario: El Practitioner se encuentra en el Bundle y se mapea en formato acoplado",
                *PRE_R, BUNDLE,
                "And el Bundle contiene un recurso con resourceType \"Practitioner\"",
                "When el microservicio recorre las entradas del Bundle buscando el recurso con resourceType \"Practitioner\"",
                "Then localiza el Practitioner y extrae Practitioner.id, identifier, name y qualification",
                "And actualiza MedicationRequest.supportingInformation:PrescriberPractitioner con la referencia acoplada "
                "\"Practitioner/{Practitioner.id}\"",
                "And registra en logs el Practitioner.id resuelto y el número de documento asociado",
                SIN_GOBIERNO,
            ],
        },
        1258892: {
            "titulo": "Practitioner con campos obligatorios incompletos: resolución parcial sin bloquear el flujo",
            "gherkin": [
                FEAT_R, "",
                "Scenario Outline: El Practitioner del Bundle llega con un campo obligatorio ausente o vacío",
                *PRE_R, BUNDLE,
                "And el Bundle contiene el recurso Practitioner, pero \"<campo>\" está ausente o vacío",
                "When el microservicio extrae los datos del Practitioner",
                "Then mapea en el MedicationRequestAddressing únicamente los campos disponibles",
                "And registra en logs el campo incompleto \"<campo>\" y el Practitioner.id afectado si está disponible",
                "And marca la referencia al Practitioner como parcialmente resuelta sin bloquear el flujo general", "",
                "Examples:",
                "| campo |",
                "| Practitioner.id |",
                "| Practitioner.identifier |",
                "| Practitioner.qualification |",
            ],
        },
        1258891: {
            "titulo": "Bundle sin recurso Practitioner: referencia desacoplada y continuidad del flujo",
            "gherkin": [
                FEAT_R, "",
                "Scenario: El Bundle no contiene un recurso Practitioner",
                *PRE_R, BUNDLE,
                "And el Bundle no contiene ningún recurso con resourceType \"Practitioner\"",
                "When el microservicio recorre las entradas del Bundle buscando el recurso Practitioner",
                "Then registra en logs una advertencia indicando que el Bundle no contiene un recurso Practitioner, con el Composition.id consultado",
                "And marca el MedicationRequestAddressing como desacoplado para el campo supportingInformation:PrescriberPractitioner",
                "And construye la referencia al Practitioner con el formato \"#tipoDocumento-numeroDocumento\" usando los identificadores "
                "originales de SaludWeb: \"#CC-71391945\"",
                "And el flujo continúa sin interrupciones con las referencias que sí pudieron resolverse",
            ],
        },
    },
    "nuevos": [
        {
            "titulo": "Bundle del RDA no disponible: el Practitioner se construye desacoplado sin consultar al Gobierno",
            "nivel": "Integración", "prioridad": 2,
            "gherkin": [
                FEAT_R, "",
                "Scenario: La obtención del detalle del RDA no se completó y no hay Bundle en memoria",
                *PRE_R,
                "And la HT de Obtención del Detalle del RDA no pudo completarse y no hay Bundle en memoria",
                "When el microservicio intenta ejecutar la resolución del Practitioner",
                "Then no realiza ninguna consulta adicional a servicios gubernamentales",
                "And marca el MedicationRequestAddressing como desacoplado para el campo supportingInformation:PrescriberPractitioner",
                "And construye la referencia con el formato \"#tipoDocumento-numeroDocumento\" usando los datos originales de SaludWeb: "
                "\"#CC-71391945\"",
                "And registra en logs que la resolución del Practitioner fue omitida por indisponibilidad del Bundle",
            ],
        },
    ],
}

PLAN = {1242640: PATIENT, 1242643: PRACTITIONER}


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
    solo = int(sys.argv[sys.argv.index("--ht") + 1]) if "--ht" in sys.argv else None
    ado = ADO(Config())
    yo = ado.cfg.get("user_email")
    fhts = [h for h in PLAN if solo in (None, h)]

    for ht in fhts:
        p = PLAN[ht]
        hijos = {int(r["url"].rsplit("/", 1)[1]) for r in ado.get_wi(ht, relations=True).get("relations", [])
                 if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"}
        print(f"\n################ HT {ht} ################")
        for tc_id, d in p["existentes"].items():
            if tc_id not in hijos:
                raise SystemExit(f"[ERROR] El TC {tc_id} no es hijo de la HT {ht}. Se aborta sin escribir.")
            actual = ado.get_wi(tc_id)["fields"]["System.Title"]
            print(f"\n===== TC #{tc_id} (actualizar título y Description) =====")
            print("Título actual:", actual)
            print("Título nuevo: ", d["titulo"])
            print("\n".join(d["gherkin"]))
        for n in p["nuevos"]:
            print(f"\n===== NUEVO TC (hijo de HT #{ht}) · nivel {n['nivel']} · prioridad {n['prioridad']} · asignado a {yo} =====")
            print("Título:", n["titulo"])
            print("\n".join(n["gherkin"]))

    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    for ht in fhts:
        p = PLAN[ht]
        ref_id = next(iter(p["existentes"]))
        ref = ado.get_wi(ref_id)["fields"]
        nota = ("<div>Gherkin refinado según los criterios de aceptación vigentes de la HT #%d: resolución desde el Bundle del RDA "
                "en memoria (sin caché local ni consultas adicionales al Gobierno).</div>" % ht)
        for tc_id, d in p["existentes"].items():
            ops = [{"op": "replace", "path": "/fields/System.Title", "value": d["titulo"]},
                   {"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
                   {"op": "add", "path": "/fields/System.History", "value": nota}]
            r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                         headers=ado._headers(patch=True), json=ops, timeout=30)
            print(tc_id, r.status_code)
        for n in p["nuevos"]:
            ops = [
                {"op": "add", "path": "/fields/System.Title", "value": n["titulo"]},
                {"op": "add", "path": "/fields/System.Description", "value": a_html(n["gherkin"])},
                {"op": "add", "path": "/fields/System.AreaPath", "value": ref["System.AreaPath"]},
                {"op": "add", "path": "/fields/System.IterationPath", "value": ref["System.IterationPath"]},
                {"op": "add", "path": "/fields/System.AssignedTo", "value": yo},
                {"op": "add", "path": "/fields/Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390", "value": "Manual"},
                {"op": "add", "path": "/fields/Custom.Fase", "value": "Construcción"},
                {"op": "add", "path": "/fields/Custom.Niveldeprueba", "value": n["nivel"]},
                {"op": "add", "path": "/fields/Custom.Prioridaddecaso", "value": n["prioridad"]},
                {"op": "add", "path": "/relations/-", "value": {
                    "rel": "System.LinkTypes.Hierarchy-Reverse", "url": f"{ado.cfg.base}/_apis/wit/workItems/{ht}"}},
            ]
            r = ado._req("POST", ado._wit("workitems/$Caso%20de%20prueba?api-version=7.1"),
                         headers=ado._headers(patch=True), json=ops, timeout=30)
            print("nuevo", r.status_code, r.json().get("id") if r.ok else r.text[:400])


if __name__ == "__main__":
    main()
