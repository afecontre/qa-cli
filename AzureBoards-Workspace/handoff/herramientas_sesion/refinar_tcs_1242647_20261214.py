"""Refina los 3 TC de la HT 1242647 (Identificar y Procesar Mensajes de Error y Notificarlos Vía Rabbit)
al criterio de aceptación vigente, con Gherkin 100% en español.

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1242647
CARACT = "Característica: Identificación y procesamiento del resultado del envío del MedicationRequestAddressing al Ministerio de Salud"
ARMADO = ("Dado que el microservicio RDA-Medication construyó un MedicationRequestAddressing desacoplado, "
          "listo para enviarse al Ministerio de Salud a través de Apigee")

TCS = {
    1258902: {
        "titulo": "Envío exitoso del MedicationRequestAddressing desacoplado cuando el Ministerio acepta la solicitud",
        "gherkin": [
            CARACT, "",
            "Escenario: Envío exitoso de un MedicationRequestAddressing desacoplado",
            "Dado que el microservicio RDA-Medication desencoló y transformó un MedicationRequestAddressing de SaludWeb",
            "Y no fue posible resolver una o más referencias gubernamentales obligatorias",
            "Y el MedicationRequestAddressing se construyó con los identificadores y la información original de SaludWeb "
            "para los campos no resueltos",
            "Cuando el microservicio envía el MedicationRequestAddressing al Ministerio a través de Apigee",
            "Entonces el Ministerio responde con una respuesta exitosa (HTTP 2xx)",
            "Y el microservicio registra en logs la operación exitosa indicando que el direccionamiento se envió como \"desacoplado\"",
            "Y el microservicio reporta el éxito a SaludWeb a través de RabbitMQ, incluyendo el identificador gubernamental "
            "si el Ministerio lo retorna",
        ],
    },
    1258903: {
        "titulo": "Notificación a SaludWeb por RabbitMQ y envío a la DLQ, sin reintentos, cuando el Ministerio rechaza el "
                  "MedicationRequestAddressing por error de negocio (4xx)",
        "gherkin": [
            CARACT, "",
            "Escenario: Error de negocio (HTTP 4xx) notificado a SaludWeb y enviado al gestor de errores sin reintentos",
            ARMADO,
            "Y el Ministerio de Salud responde con un error de negocio HTTP 400 junto con un OperationOutcome con el detalle funcional",
            "Cuando el microservicio recibe la respuesta de error y la clasifica como un error funcional o de validación",
            "Entonces construye un mensaje con la información del error recibido",
            "Y publica ese mensaje en RabbitMQ para que SaludWeb lo consuma",
            "Y registra en logs el rechazo con el OperationOutcome recibido y los datos de trazabilidad del mensaje",
            "Y no ejecuta ningún reintento automático",
            "Y envía el mensaje original al gestor de errores que implementa la Dead Letter Queue (DLQ)",
            "Y finaliza el procesamiento del mensaje con estado de error de negocio",
        ],
    },
    1258904: {
        "titulo": "Gestión de error de infraestructura (5xx o timeout) sin notificar a SaludWeb y envío al gestor de errores "
                  "para su reprocesamiento",
        "gherkin": [
            CARACT, "",
            "Escenario: Error de infraestructura (HTTP 5xx o timeout) clasificado como transitorio y enviado al gestor de errores",
            ARMADO,
            "Y la plataforma del gobierno presenta un error de infraestructura (HTTP 5xx o timeout de comunicación)",
            "Cuando el microservicio intenta enviar el MedicationRequestAddressing y no obtiene una respuesta exitosa del Ministerio",
            "Entonces clasifica el evento como error transitorio de infraestructura",
            "Y registra en logs la trazabilidad correspondiente",
            "Y no notifica el error a SaludWeb mediante RabbitMQ",
            "Y envía el mensaje al gestor de errores configurado para RDA-Medicamentos",
            "Y conserva la información necesaria para su posterior reprocesamiento mediante el mecanismo de reintentos",
            "Y mantiene la relación entre el direccionamiento original y el error registrado, para auditoría y seguimiento",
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
        out.append(f"<div>{sangria}{html.escape(ln, quote=True)} </div>")
    return "".join(out)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc_id, d in TCS.items():
        actual = ado.get_wi(tc_id)["fields"]["System.Title"]
        print(f"\n===== TC #{tc_id} =====")
        print("Título actual:", actual)
        print("Título nuevo: ", d["titulo"])
        print("\n".join(d["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    nota = ("<div>Gherkin refinado en español según los criterios de aceptación vigentes de la HT #%d: errores de negocio "
            "(4xx) se notifican a SaludWeb por RabbitMQ y van al gestor de errores sin reintentos; errores de "
            "infraestructura (5xx o timeout) no se notifican a SaludWeb y van al gestor de errores para reprocesamiento.</div>" % HT)
    for tc_id, d in TCS.items():
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": d["titulo"]},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print(tc_id, r.status_code)


if __name__ == "__main__":
    main()
