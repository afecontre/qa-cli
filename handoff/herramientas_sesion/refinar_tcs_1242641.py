"""Refina los 3 TCs de HT 1242641 (Resolver Referencias Organization desde el Bundle del RDA) según los 5 escenarios
del criterio de aceptación vigente, y crea 2 TCs nuevos (escenarios 4 y 5).

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1242641
FEATURE = "Feature: Resolución de referencias Organization desde el Bundle del RDA en el MedicationRequestAddressing"

PRECOND = [
    "Given que el microservicio RDA-Medication desencoló de Pub/Sub un MedicationRequestAddressing de SaludWeb sin referencias "
    "gubernamentales, con requester EAPB \"EPS010\", supportingInformation:CareDeliveryOrganization con CodigoPrestador "
    "\"0500104259\" y dispenseRequest.performer con NIT \"860007336\"",
    "And el recurso superó la normalización y la consulta del Composition del paciente CC \"1037600201\"",
]
BUNDLE = ("And el microservicio tiene en memoria el Bundle (transaction-response) retornado por "
          "GET /Composition/{id}/$document para el Composition del RDA")
ROLES = ("| rol | campo del MedicationRequestAddressing | identificador en el Bundle | referencia desacoplada |",
         "| EAPB | requester | Organization.identifier con código EAPB | #EPS010 |",
         "| IPS Prestadora | supportingInformation:CareDeliveryOrganization | Organization.identifier con código CodigoPrestador | #0500104259 |",
         "| Gestor Farmacéutico | dispenseRequest.performer | Organization.identifier con código NIT y perfil GestorFarmaceutico | #GFA-860007336 |")
SIN_GOBIERNO = "And no se realiza ninguna consulta adicional a servicios gubernamentales para resolver las Organizations"

TCS = {
    1258884: {
        "titulo": "Resolución exitosa de las tres Organizations (EAPB, IPS Prestadora y Gestor Farmacéutico) desde el Bundle del RDA",
        "gherkin": [
            FEATURE, "",
            "Scenario: Las tres Organizations se encuentran en el Bundle y se mapean en formato acoplado",
            *PRECOND, BUNDLE,
            "And el Bundle contiene los tres recursos Organization: EAPB, IPS Prestadora y Gestor Farmacéutico",
            "When el microservicio recorre las entradas del Bundle buscando recursos con resourceType \"Organization\"",
            "Then identifica cada Organization por su Organization.type y los códigos de su Organization.identifier según la tabla de roles",
            "And extrae de cada una Organization.id, identifier, name y type",
            "And actualiza el MedicationRequestAddressing con la referencia acoplada \"Organization/{Organization.id}\" en requester, "
            "supportingInformation:CareDeliveryOrganization y dispenseRequest.performer",
            "And registra en logs el Organization.id resuelto y el rol asignado para cada una de las tres entidades",
            SIN_GOBIERNO, "",
            "Examples: tabla de roles", *ROLES,
        ],
    },
    1258886: {
        "titulo": "Resolución parcial de Organizations: acopla las encontradas en el Bundle y desacopla las faltantes",
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: Solo algunas Organizations se encuentran en el Bundle",
            *PRECOND, BUNDLE,
            "And el Bundle contiene solo las Organizations \"<encontradas>\" y no contiene \"<faltantes>\"",
            "When el microservicio recorre las entradas del Bundle buscando los tres recursos Organization",
            "Then mapea las Organizations encontradas con la referencia acoplada \"Organization/{Organization.id}\"",
            "And construye la referencia de las Organizations faltantes en formato desacoplado según la tabla de roles",
            "And marca el MedicationRequestAddressing como desacoplado",
            "And registra en logs cuáles Organizations fueron resueltas y cuáles no",
            SIN_GOBIERNO, "",
            "Examples:",
            "| encontradas | faltantes |",
            "| EAPB, IPS Prestadora | Gestor Farmacéutico |",
            "| EAPB | IPS Prestadora, Gestor Farmacéutico |", "",
            "Examples: tabla de roles", *ROLES,
        ],
    },
    1258885: {
        "titulo": "Ninguna Organization en el Bundle: referencias desacopladas y continuidad del flujo",
        "gherkin": [
            FEATURE, "",
            "Scenario: El Bundle no contiene recursos Organization",
            *PRECOND, BUNDLE,
            "And el Bundle no contiene ningún recurso con resourceType \"Organization\"",
            "When el microservicio recorre las entradas del Bundle buscando recursos Organization",
            "Then registra en logs una advertencia indicando que el Bundle no contiene recursos Organization, con el Composition.id consultado",
            "And marca el MedicationRequestAddressing como desacoplado",
            "And construye las referencias de las tres Organizations en formato desacoplado con los identificadores originales de SaludWeb "
            "(#EPS010, #0500104259, #GFA-860007336)",
            "And el flujo continúa sin interrupciones con las referencias resueltas en las demás HT (Patient, Practitioner, Encounter)",
            "And el MedicationRequestAddressing no se marca como fallido ni se publica en el tópico de fallidos por esta causa",
        ],
    },
}

NUEVOS = [
    {
        "titulo": "Organization encontrada con campos obligatorios incompletos: resolución parcial sin afectar las demás",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: Una Organization del Bundle llega con un campo obligatorio ausente o vacío",
            *PRECOND, BUNDLE,
            "And el Bundle contiene las tres Organizations, pero la Organization \"<rol>\" tiene \"<campo>\" ausente o vacío",
            "When el microservicio extrae los datos de las Organizations",
            "Then mapea en el MedicationRequestAddressing únicamente los campos disponibles de la Organization \"<rol>\"",
            "And registra en logs el campo incompleto \"<campo>\" y la Organization afectada \"<rol>\"",
            "And marca esa referencia específica como parcialmente resuelta",
            "And las otras dos Organizations se resuelven en formato acoplado sin verse afectadas", "",
            "Examples:",
            "| rol | campo |",
            "| Gestor Farmacéutico | Organization.id |",
            "| IPS Prestadora | Organization.identifier |",
            "| EAPB | Organization.name |",
        ],
    },
    {
        "titulo": "Bundle del RDA no disponible: las tres Organizations se construyen desacopladas sin consultar al Gobierno",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            FEATURE, "",
            "Scenario: La obtención del detalle del RDA no se completó y no hay Bundle en memoria",
            *PRECOND,
            "And la HT anterior (Resolver Referencia al Composition: Obtención del Detalle del RDA) no pudo completarse y no hay Bundle en memoria",
            "When el microservicio ejecuta la resolución de las Organizations",
            "Then no realiza ninguna consulta adicional a servicios gubernamentales",
            "And marca el MedicationRequestAddressing como desacoplado para los tres campos de Organization",
            "And construye las referencias desacopladas con los datos originales de SaludWeb: requester \"#EPS010\", "
            "CareDeliveryOrganization \"#0500104259\" y dispenseRequest.performer \"#GFA-860007336\"",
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
    ref = ado.get_wi(1258884)["fields"]
    nota = ("<div>Gherkin refinado según los criterios de aceptación vigentes de la HT #%d: resolución de las Organizations "
            "desde el Bundle del RDA en memoria (sin caché local ni consultas adicionales al Gobierno).</div>" % HT)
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
