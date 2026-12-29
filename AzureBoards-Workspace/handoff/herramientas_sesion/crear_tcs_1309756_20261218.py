"""Crea los TC de la HT 1309756 (Implementación de envío de respuesta a SaludWeb), uno por escenario del criterio,
con Gherkin 100% en español. Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1309756
CARACT = "Característica: Envío de la respuesta del procesamiento a SaludWeb mediante RabbitMQ"

NUEVOS = [
    {
        "nivel": "Integración",
        "prioridad": 1,
        "titulo": "Publicar en la cola de RabbitMQ de SaludWeb el resultado exitoso cuando el Ministerio acepta el MedicationRequestAddressing",
        "gherkin": [
            CARACT, "",
            "Escenario: Publicación de la respuesta tras un envío exitoso",
            "Dado que el microservicio RDA-Medication envió el MedicationRequestAddressing al Ministerio de Salud y recibió una respuesta exitosa",
            "Cuando finaliza el procesamiento del mensaje",
            "Entonces publica un mensaje en la cola de RabbitMQ de SaludWeb con el resultado exitoso y la información acordada",
            "Y registra en los logs que la respuesta fue publicada",
        ],
    },
    {
        "nivel": "Integración",
        "prioridad": 1,
        "titulo": "Publicar en la cola de RabbitMQ de SaludWeb el resultado fallido con la descripción del error y el direccionamiento afectado",
        "gherkin": [
            CARACT, "",
            "Esquema del escenario: Publicación de la respuesta tras un envío fallido",
            "Dado que el envío del MedicationRequestAddressing al Ministerio de Salud falló por <causa>",
            "Cuando finaliza el procesamiento del mensaje",
            "Entonces publica un mensaje en la cola de RabbitMQ de SaludWeb con el resultado fallido y la descripción del error",
            "Y el mensaje permite a SaludWeb identificar el direccionamiento afectado", "",
            "Ejemplos:",
            "| causa |",
            "| un error de validación del Ministerio |",
            "| una falla persistente del Ministerio tras agotar los reintentos |",
        ],
    },
    {
        "nivel": "Integración",
        "prioridad": 2,
        "titulo": "Construir el mensaje de respuesta a SaludWeb conforme al contrato acordado, con la estructura centralizada y documentada",
        "gherkin": [
            CARACT, "",
            "Escenario: Estructura del mensaje conforme al contrato acordado",
            "Dado que la estructura del mensaje de respuesta se definió entre el equipo de desarrollo y SaludWeb",
            "Cuando el microservicio construye el mensaje de respuesta",
            "Entonces el mensaje respeta exactamente el contrato acordado en campos, tipos y formato",
            "Y la estructura del mensaje queda centralizada y documentada para facilitar cambios futuros sin afectar la lógica de negocio",
        ],
    },
    {
        "nivel": "Integración",
        "prioridad": 2,
        "titulo": "Reintentar con backoff exponencial la publicación a RabbitMQ y enviar la respuesta al gestor de errores cuando la falla persiste",
        "gherkin": [
            CARACT, "",
            "Escenario: Falla en la publicación a RabbitMQ",
            "Dado que el microservicio intenta publicar la respuesta en la cola de RabbitMQ de SaludWeb",
            "Cuando RabbitMQ no está disponible o rechaza el mensaje",
            "Entonces ejecuta la política de reintentos con backoff exponencial",
            "Y si tras los reintentos configurados la publicación sigue fallando, registra el error",
            "Y envía la respuesta al gestor de errores para que la procese",
        ],
    },
    {
        "nivel": "Integración",
        "prioridad": 2,
        "titulo": "Registrar en logs la trazabilidad de la respuesta publicada a SaludWeb sin exponer datos sensibles del paciente",
        "gherkin": [
            CARACT, "",
            "Esquema del escenario: Trazabilidad de la respuesta enviada",
            "Dado que el microservicio publica una respuesta a SaludWeb con resultado <resultado>",
            "Cuando finaliza la publicación",
            "Entonces queda registrado en los logs el identificador del direccionamiento, el resultado reportado, la cola destino y la fecha y hora de publicación",
            "Y no se registran datos sensibles del paciente más allá de lo necesario para la trazabilidad", "",
            "Ejemplos:",
            "| resultado |",
            "| exitoso |",
            "| fallido |",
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
    ht = ado.get_wi(HT, relations=True)
    f = ht["fields"]
    hijos_tc = []
    for r in ht.get("relations", []):
        if r.get("rel") == "System.LinkTypes.Hierarchy-Forward":
            g = ado.get_wi(int(r["url"].rsplit("/", 1)[-1]))["fields"]
            if g["System.WorkItemType"] == "Caso de prueba":
                hijos_tc.append(g["System.Title"])
    print(f"HT #{HT} [{f['System.State']}] {f['System.Title']}")
    print(f"TC existentes: {len(hijos_tc)}")
    if hijos_tc:
        print("ABORTA: la HT ya tiene TC; no se crean duplicados.")
        return
    for i, n in enumerate(NUEVOS, 1):
        print(f"\n===== NUEVO TC {i}/{len(NUEVOS)} · nivel {n['nivel']} · prioridad {n['prioridad']} =====")
        print("Título:", n["titulo"])
        print("\n".join(n["gherkin"]))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return

    org = ado._wit("").rsplit("/_apis", 1)[0]
    asignado = f["System.AssignedTo"]["uniqueName"]
    for n in NUEVOS:
        ops = [
            {"op": "add", "path": "/fields/System.Title", "value": n["titulo"]},
            {"op": "add", "path": "/fields/System.Description", "value": a_html(n["gherkin"])},
            {"op": "add", "path": "/fields/System.AreaPath", "value": f["System.AreaPath"]},
            {"op": "add", "path": "/fields/System.IterationPath", "value": f["System.IterationPath"]},
            {"op": "add", "path": "/fields/System.AssignedTo", "value": asignado},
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
