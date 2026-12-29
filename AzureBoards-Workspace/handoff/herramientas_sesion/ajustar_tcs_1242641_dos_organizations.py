"""Adjusts TCs 1258884 and 1258886 of HT 1242641 (HT - Resolver Referencias Organization desde el Bundle del RDA) to the
refined criteria: two Organizations (EAPB, IPS Prestadora). TC 1324031 already matches scenario 3 literally and is not touched.
State of the TCs is never changed here.

Dry-run by default. Use --aplicar to write to ADO.
"""
import html
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1242641
FEATURE = "Feature: Resolución de referencias Organization desde el Bundle del RDA en el MedicationRequestAddressing"
PRECOND = [
    "Given que el microservicio RDA-Medication desencoló de Pub/Sub un MedicationRequestAddressing de SaludWeb sin referencias "
    "gubernamentales, con requester EAPB \"EPS010\" y supportingInformation:CareDeliveryOrganization con CodigoPrestador \"0500104259\"",
    "And el recurso superó la normalización y la consulta del Composition del paciente CC \"1037600201\"",
    "And el microservicio tiene en memoria el Bundle (transaction-response) retornado por "
    "GET /Composition/{id}/$document para el Composition del RDA",
]
ROLES = ("| rol | campo del MedicationRequestAddressing | identificador en el Bundle | referencia desacoplada |",
         "| EAPB | requester | Organization.identifier con código EAPB | #EPS010 |",
         "| IPS Prestadora | supportingInformation:CareDeliveryOrganization | Organization.identifier con código CodigoPrestador | #0500104259 |")

TCS = {
    1258884: {
        "titulo": "Resolución exitosa de las dos Organizations (EAPB e IPS Prestadora) desde el Bundle del RDA",
        "gherkin": [
            FEATURE, "",
            "Scenario: Las dos Organizations se encuentran en el Bundle y se mapean en formato acoplado",
            *PRECOND,
            "And el Bundle contiene los dos recursos Organization: EAPB e IPS Prestadora",
            "When el microservicio recorre las entradas del Bundle buscando recursos con resourceType \"Organization\"",
            "Then localiza los dos recursos Organization diferenciándolos por su Organization.type y los códigos de su Organization.identifier",
            "And extrae de cada uno Organization.id, identifier, name y type",
            "And actualiza el MedicationRequestAddressing con la referencia acoplada \"Organization/{Organization.id}\" en requester "
            "y en supportingInformation:CareDeliveryOrganization",
            "And registra en logs el Organization.id resuelto y el rol asignado para cada una de las entidades", "",
            "Examples: tabla de roles", *ROLES,
        ],
    },
    1258886: {
        "titulo": "Resolución parcial de Organizations: acopla la encontrada en el Bundle y desacopla la faltante",
        "gherkin": [
            FEATURE, "",
            "Scenario Outline: Solo una de las dos Organizations se encuentra en el Bundle",
            *PRECOND,
            "And el Bundle contiene solo la Organization \"<encontrada>\" y no contiene \"<faltante>\"",
            "When el microservicio recorre las entradas del Bundle buscando las Organizations",
            "Then mapea la Organization encontrada con la referencia acoplada \"Organization/{Organization.id}\"",
            "And construye la referencia de la Organization faltante en formato desacoplado según la convención de la tabla de roles",
            "And marca el MedicationRequestAddressing como desacoplado",
            "And registra en logs cuáles Organizations fueron resueltas y cuáles no", "",
            "Examples:",
            "| encontrada | faltante |",
            "| EAPB | IPS Prestadora |",
            "| IPS Prestadora | EAPB |", "",
            "Examples: tabla de roles", *ROLES,
        ],
    },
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
    ado = ADO(Config())
    for tc_id, d in TCS.items():
        f = ado.get_wi(tc_id)["fields"]
        print(f"\n===== TC #{tc_id} [{f['System.State']}] (actualizar título y Description; el estado NO cambia) =====")
        print("Título actual:", f["System.Title"])
        print("Título nuevo: ", d["titulo"])
        print("\n".join(d["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return
    nota = ("<div>Gherkin ajustado a los criterios de aceptación vigentes de la HT #%d (refinamiento del 2026-12-02): "
            "las Organizations a resolver son dos (EAPB e IPS Prestadora).</div>" % HT)
    for tc_id, d in TCS.items():
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": d["titulo"]},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print(tc_id, r.status_code)


if __name__ == "__main__":
    main()
