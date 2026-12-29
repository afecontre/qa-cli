"""Refina los 3 TC de la HT 1242648 (Implementar reenvío de datos para errores 5xx) al criterio de aceptación vigente,
con Gherkin 100% en español, y crea 1 TC nuevo para el Escenario 2 (timeout / error de conexión / indisponibilidad).

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1242648
REF = 1258905
CARACT = "Característica: Reintento de envío de direccionamientos al Ministerio de Salud ante errores de infraestructura"

TCS = {
    1258905: {
        "titulo": "Clasificar el error 5xx como transitorio, reintentar automáticamente y continuar el procesamiento cuando el reintento es exitoso",
        "gherkin": [
            CARACT, "",
            "Escenario: Activación de reintentos ante una respuesta 5xx y recuperación en un reintento posterior",
            "Dado que el microservicio RDA-Medication envía un MedicationRequestAddressing al Ministerio de Salud",
            "Y el Ministerio responde con un error de infraestructura (HTTP 5xx, por ejemplo 503 Service Unavailable)",
            "Y la política de reintentos configurada permite reintentos adicionales",
            "Cuando el microservicio identifica la respuesta",
            "Entonces clasifica el evento como error transitorio",
            "Y inicia automáticamente el proceso de reintentos configurado",
            "Y registra en sus logs cada intento realizado con su resultado, incluida la respuesta 5xx inicial",
            "Y no notifica el error a SaludWeb mediante RabbitMQ",
            "Y si un reintento recibe una respuesta exitosa (2xx), el procesamiento continúa normalmente",
            "Y el log registra el éxito del reintento",
        ],
    },
    1258907: {
        "titulo": "Aplicar la política de reintentos configurada (intentos, esperas y estrategia) sin requerir cambios de código",
        "gherkin": [
            CARACT, "",
            "Escenario: Uso de los parámetros configurados para la política de reintentos",
            "Dado que existe una configuración definida para la política de reintentos mediante variables de entorno",
            "| variable | significado |",
            "| MAX_RETRIES | cantidad máxima de intentos |",
            "| INITIAL_RETRY_DELAY_MS | espera inicial entre intentos |",
            "| RETRY_BACKOFF_FACTOR | factor de la estrategia de reintento |",
            "Y el Ministerio responde con un error de infraestructura (HTTP 5xx)",
            "Cuando el microservicio ejecuta el reproceso por error de infraestructura",
            "Entonces utiliza la cantidad máxima de intentos configurada",
            "Y respeta los tiempos de espera definidos entre cada intento",
            "Y aplica la estrategia de reintento configurada",
            "Y al cambiar los valores de la configuración, el comportamiento cambia sin modificar el código",
        ],
    },
    1258906: {
        "titulo": "Enviar el mensaje al gestor de reintentos (DLQ) y registrar causa e intentos cuando se agotan los reintentos ante un error 5xx persistente",
        "gherkin": [
            CARACT, "",
            "Escenario: Fallo definitivo después de consumir todos los intentos configurados",
            "Dado que un MedicationRequestAddressing continúa presentando errores de infraestructura (HTTP 5xx)",
            "Y se han ejecutado todos los reintentos configurados",
            "Cuando el último intento finaliza sin éxito",
            "Entonces el mensaje se envía al gestor de reintentos que implementa internamente la Dead Letter Queue (DLQ)",
            "Y el microservicio no vuelve a intentar el envío al Ministerio",
            "Y el log registra la causa del fallo y el número de intentos ejecutados",
            "Y no se envía una notificación de error a SaludWeb mediante RabbitMQ",
        ],
    },
}

NUEVOS = [
    {
        "nivel": None,       # se toma del TC de referencia
        "prioridad": None,   # se toma del TC de referencia
        "titulo": "Reintentar automáticamente ante timeout, error de conexión o indisponibilidad temporal del Ministerio sin notificar a SaludWeb",
        "gherkin": [
            CARACT, "",
            "Escenario: Activación de reintentos por timeout o indisponibilidad de red",
            "Dado que el microservicio RDA-Medication intenta enviar un MedicationRequestAddressing al Ministerio de Salud",
            "Cuando ocurre un timeout, un error de conexión o una indisponibilidad temporal del servicio externo",
            "Entonces el evento se trata como un error de infraestructura",
            "Y se ejecuta la política de reintentos configurada",
            "Y el log registra cada intento realizado con su resultado",
            "Y no se notifica el error a SaludWeb mediante RabbitMQ",
        ],
    },
]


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
    ref = ado.get_wi(REF)["fields"]
    nivel_ref = ref.get("Custom.Niveldeprueba")
    prio_ref = ref.get("Custom.Prioridaddecaso")
    for tc_id, d in TCS.items():
        actual = ado.get_wi(tc_id)["fields"]["System.Title"]
        print(f"\n===== TC #{tc_id} (actualizar título y Description) =====")
        print("Título actual:", actual)
        print("Título nuevo: ", d["titulo"])
        print("\n".join(d["gherkin"]))
    for n in NUEVOS:
        n["nivel"] = n["nivel"] or nivel_ref
        n["prioridad"] = n["prioridad"] or prio_ref
        print(f"\n===== NUEVO TC (hijo de HT #{HT}) · nivel {n['nivel']} · prioridad {n['prioridad']} =====")
        print("Título:", n["titulo"])
        print("\n".join(n["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    org = ado._wit("").rsplit("/_apis", 1)[0]
    nota = ("<div>Gherkin traducido a español y alineado con los criterios de aceptación vigentes de la HT #%d "
            "(escenarios 1, 3 y 4). El Escenario 2 (timeout o indisponibilidad de red) se cubre con un caso nuevo. "
            "Se quitó «sin redespliegue» del TC de configuración: el criterio pide «sin requerir cambios de código».</div>" % HT)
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
