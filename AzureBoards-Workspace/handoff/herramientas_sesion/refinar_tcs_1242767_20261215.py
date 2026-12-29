"""Refina los 3 TC de la HT 1242767 (Ajuste a envio de errores a Gestor de errores para DeadLetter)
al criterio de aceptación vigente, con Gherkin 100% en español.

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1242767
CARACT = "Característica: Manejo de la Dead Letter Queue (DLQ) para los MedicationRequestAddressing no enviados"
INTENTO = "Dado que el microservicio RDA-Medication intentó enviar un MedicationRequestAddressing al Ministerio de Salud"

TCS = {
    1259023: {
        "titulo": "Envío inmediato a la DLQ cuando el Ministerio responde con un error de negocio (4xx)",
        "gherkin": [
            CARACT, "",
            "Escenario: Error de negocio (HTTP 4xx) enviado de forma inmediata a la DLQ",
            INTENTO,
            "Y el Ministerio de Salud responde con un código HTTP 4xx (por ejemplo 400 Bad Request o 409 Conflict) que indica un error de negocio",
            "Cuando el microservicio RDA-Medication procesa esta respuesta de error",
            "Entonces envía de forma inmediata el MedicationRequestAddressing original a la Dead Letter Queue (DLQ)",
            "Y registra en sus logs estructurados el evento de envío a la DLQ, incluyendo el correlation_id del mensaje y el detalle del error 4xx",
            "Y no realiza reintentos de envío para este mensaje",
        ],
    },
    1259024: {
        "titulo": "Envío a la DLQ tras agotar los reintentos por error de infraestructura (5xx)",
        "gherkin": [
            CARACT, "",
            "Escenario: Error de infraestructura (HTTP 5xx) enviado a la DLQ después de agotar los reintentos",
            INTENTO,
            "Y recibe repetidamente un código HTTP 5xx (por ejemplo 500 Internal Server Error o 504 Gateway Timeout) o un error transitorio",
            "Y el microservicio agotó el número máximo de reintentos configurado para este tipo de error",
            "Cuando el microservicio RDA-Medication finaliza su política de reintentos",
            "Entonces envía el MedicationRequestAddressing original a la Dead Letter Queue (DLQ)",
            "Y registra en sus logs estructurados el evento de envío a la DLQ, incluyendo el correlation_id del mensaje, "
            "la notificación de agotamiento de reintentos y el detalle del último error 5xx recibido",
            "Y no continúa intentando el envío de este mensaje",
        ],
    },
    1259025: {
        "titulo": "Almacenamiento duradero y configuración parametrizable de la Dead Letter Queue",
        "gherkin": [
            CARACT, "",
            "Escenario: Infraestructura y configuración de la DLQ",
            "Dado que el microservicio RDA-Medication requiere una DLQ para gestionar los mensajes que no pudieron enviarse",
            "Cuando se configura la infraestructura para la DLQ",
            "Entonces existe una Dead Letter Queue (DLQ) para los MedicationRequestAddressing fallidos (posiblemente un Cloud Storage Bucket)",
            "Y la DLQ almacena los mensajes (MedicationRequestAddressing en formato JSON) de forma duradera",
            "Y la configuración de la DLQ es parametrizable (por ejemplo, mediante variables de entorno) para facilitar su gestión y monitoreo",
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

    nota = ("<div>Gherkin traducido a español según los criterios de aceptación vigentes de la HT #%d (sin cambios de fondo en los "
            "escenarios).</div>" % HT)
    for tc_id, d in TCS.items():
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": d["titulo"]},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(d["gherkin"])},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc_id}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print(tc_id, r.status_code)


if __name__ == "__main__":
    main()
