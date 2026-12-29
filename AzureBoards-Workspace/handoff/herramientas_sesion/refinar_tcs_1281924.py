"""Refines the TCs of HT 1281924 (* HT - Resolver Referencia al Composition: Obtención del Detalle del RDA) against the scenarios 3 and 4 of the
current acceptance criteria (revision of 2026-12-01). TCs 1303655 and 1303656 already match and are not touched.

Mapping: 1303657 -> scenario 4 (adds "marcar desacoplado y continuar"), new TC -> scenario 3 (HTTP 400).
Dry-run by default. Use --aplicar to write to ADO.
"""
import html
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1281924
FEATURE = "Feature: Obtención del detalle del RDA y resolución de la referencia al Composition"

TCS = {
    1303657: {
        "titulo": "Reintentos, envío al gestor de errores y marcado como desacoplado ante fallo transitorio en la consulta del detalle del RDA",
        "gherkin": [
            FEATURE, "",
            "Scenario: El error transitorio persiste después de 3 reintentos",
            "Given que el microservicio intenta consultar el endpoint de detalle del RDA",
            "When la respuesta es un error transitorio como timeout, HTTP 503 o HTTP 429",
            "Then debe ejecutar la política de reintentos configurada en 3 intentos",
            "And si el error persiste debe registrar el evento y enviar el mensaje al gestor de errores",
            "And no debe bloquear el procesamiento de otros mensajes",
            "And debe marcar el MedicationRequestAddressing como desacoplado y continuar el flujo",
        ],
    },
}

NUEVOS = [
    {
        "ht": 1281924,
        "titulo": "Marcación como desacoplado cuando el Composition.id no es válido en el gobierno (HTTP 400)",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            FEATURE, "",
            "Scenario: El gobierno responde 400 para el Composition.id consultado",
            "Given que el microservicio consulta el endpoint de detalle con un Composition.id",
            "When el gobierno retorna HTTP 400",
            "Then el microservicio debe registrar en logs el error de id con formato inválido incluyendo el Composition.id consultado",
            "And debe marcar el MedicationRequestAddressing como desacoplado y continuar el flujo normalmente",
        ],
    },
    {
        "ht": 1283001,
        "titulo": "Composition.id no encontrado en el gobierno (HTTP 404): error en logs y marcado como desacoplado",
        "nivel": "Integración",
        "prioridad": 2,
        "gherkin": [
            "Feature: Resolución de la referencia RDA (código vida) desde el Bundle del RDA", "",
            "Scenario: El gobierno responde 404 para el Composition.id consultado",
            "Given que el microservicio consulta el endpoint de detalle con un Composition.id",
            "When el gobierno retorna HTTP 404",
            "Then el microservicio debe registrar en logs el error incluyendo el Composition.id consultado",
            "And debe marcar el MedicationRequestAddressing como desacoplado y continuar el flujo normalmente",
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
        print(f"\n===== NUEVO TC (hijo de HT #{n['ht']}) · nivel {n['nivel']} · prioridad {n['prioridad']} =====")
        print("Título:", n["titulo"])
        print("\n".join(n["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    org = ado._wit("").rsplit("/_apis", 1)[0]
    ref = ado.get_wi(1303656)["fields"]
    nota = ("<div>Gherkin refinado según los criterios de aceptación vigentes de la HT #%d: obtención del detalle del RDA: "
            "el escenario de reintentos incluye marcar como desacoplado y continuar el flujo.</div>" % HT)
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
                "rel": "System.LinkTypes.Hierarchy-Reverse", "url": f"{org}/_apis/wit/workItems/{n['ht']}"}},
        ]
        r = ado._req("POST", ado._wit("workitems/$Caso%20de%20prueba?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print("nuevo", r.status_code, r.json().get("id") if r.ok else r.text[:400])


if __name__ == "__main__":
    main()
