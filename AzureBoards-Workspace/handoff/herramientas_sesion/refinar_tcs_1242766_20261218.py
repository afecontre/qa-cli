"""Refina los 3 TC de la HT 1242766 (Flujo de Reporte de No Direccionamiento en el Store Intermedio FHIR)
al criterio de aceptación vigente, con Gherkin 100% en español y sin la mención al caché local (el criterio solo habla del gobierno).

Dry-run por defecto. Con --aplicar escribe en ADO. Solo toca TC en estado New.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1242766
CARACT = "Característica: Flujo de reporte de No Direccionamiento en el Store Intermedio FHIR"
ENTRADA = ("Dado que SaludWeb envía un JSON FHIR de MedicationRequestAddressing con statusReason "
           "(por ejemplo, \"Paciente cambió de EPS\") y doNotPerform = true")
PERFIL = "Y que el JSON FHIR cumple con el perfil MedicationRequestAddressing y las terminologías definidas"
CUANDO = "Cuando el componente integrador recibe este JSON FHIR"

TCS = {
    1259020: {
        "titulo": "Procesamiento exitoso de un evento de No Direccionamiento con referencias completas (envío acoplado)",
        "gherkin": [
            CARACT, "",
            "Escenario: Recepción y procesamiento exitoso de un evento de No Direccionamiento con referencias completas",
            ENTRADA, PERFIL,
            "Y que todas las referencias a Patient, Practitioner, Organization, Location y MedicationRequest original son resolubles en el gobierno",
            CUANDO,
            "Entonces el JSON FHIR se ingesta y se persiste exitosamente en el Healthcare API",
            "Y el componente integrador construye un MedicationRequestAddressing acoplado con las referencias resueltas",
            "Y el MedicationRequestAddressing es enviado exitosamente al Ministerio",
            "Y se publica un mensaje en RabbitMQ a SaludWeb indicando el procesamiento exitoso, incluyendo el estado \"enviado acoplado\"",
        ],
    },
    1259022: {
        "titulo": "Procesamiento exitoso de un evento de No Direccionamiento con referencias parciales (envío desacoplado)",
        "gherkin": [
            CARACT, "",
            "Escenario: Recepción y procesamiento exitoso de un evento de No Direccionamiento con referencias parciales",
            ENTRADA, PERFIL,
            "Y que algunas referencias requeridas (por ejemplo, el MedicationRequest original) no son resolubles en el gobierno",
            CUANDO,
            "Entonces el JSON FHIR se ingesta y se persiste exitosamente en el Healthcare API",
            "Y el componente integrador construye un MedicationRequestAddressing desacoplado, utilizando los identificadores disponibles",
            "Y el MedicationRequestAddressing es enviado exitosamente al Ministerio",
            "Y se publica un mensaje en RabbitMQ a SaludWeb indicando el procesamiento exitoso, incluyendo el estado \"enviado desacoplado\"",
        ],
    },
    1259021: {
        "titulo": "Rechazo y registro en dead letter de un JSON FHIR de No Direccionamiento inválido",
        "gherkin": [
            CARACT, "",
            "Esquema del escenario: Falla en la validación del JSON FHIR de No Direccionamiento",
            "Dado que SaludWeb envía un JSON FHIR de MedicationRequestAddressing con una inconsistencia: <inconsistencia>",
            CUANDO,
            "Entonces el sistema no ingesta ni persiste el JSON inválido",
            "Y el sistema retorna un error HTTP 4XX (por ejemplo, Bad Request o Conflict) con un OperationOutcome que detalla la inconsistencia",
            "Y se publica un mensaje en RabbitMQ a SaludWeb indicando la falla en la validación",
            "Y el evento se envía al gestor de errores, que internamente lo envía a la cola de Dead Letter específica para su posterior revisión", "",
            "Ejemplos:",
            "| inconsistencia |",
            "| una terminología inválida en statusReason |",
            "| un campo obligatorio faltante |",
        ],
    },
}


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
        f = ado.get_wi(tc_id)["fields"]
        print(f"\n===== TC #{tc_id} [{f['System.State']}] (actualizar título y Description) =====")
        print("Título actual:", f["System.Title"])
        print("Título nuevo: ", d["titulo"])
        print("\n".join(d["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return
    nota = ("<div>Gherkin traducido a español y alineado con los criterios de aceptación vigentes de la HT #%d: "
            "se elimina la mención al caché local, que el criterio no contempla (solo habla de referencias resolubles en el gobierno).</div>" % HT)
    for tc_id, d in TCS.items():
        if ado.get_wi(tc_id)["fields"]["System.State"] != "New":
            print(tc_id, "OMITIDO: no está en New")
            continue
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": d["titulo"]},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print(tc_id, r.status_code)


if __name__ == "__main__":
    main()
