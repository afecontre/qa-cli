"""Crea los 4 casos de prueba de la HT 1322587 (Apigee – endpoints de Infinito: fechas de cargue y facturas por cursor),
uno por escenario del criterio de aceptación. Dry-run por defecto; --aplicar para escribir en ADO."""
import html
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from qa_core import ADO, Config  # noqa: E402

HT = 1322587
AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITER = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 3 Q4 2026"
QA = "afcontreras@sura.com.co"
BASE = "https://api.labsura.com/siifaintegrador/v1/facturas"

TCS = [
    {"clave": "E1", "titulo": "Consulta exitosa de fechas de cargue de facturas de Infinito a través de Apigee", "prioridad": 1,
     "gherkin": [
         "Feature: Consulta de fechas de cargue de Infinito expuesta en Apigee",
         "Scenario: Consumidor autorizado consulta las fechas de cargue",
         "Given que el endpoint GET /siifaintegrador/v1/facturas/cargue está publicado en Apigee (LAB)",
         "And el consumidor envía un x-apikey válido y el header Business-Line 800088702",
         f"When invoca GET {BASE}/cargue",
         "Then Apigee responde HTTP 200",
         "And retorna un arreglo no vacío con los campos fechaCargue y totalFacturas",
         "And las fechas vienen en orden descendente (la más reciente primero)",
         "And totalFacturas es un entero mayor a 0 en cada elemento"]},
    {"clave": "E2", "titulo": "Consulta exitosa de facturas por fecha de cargue a través de Apigee", "prioridad": 1,
     "gherkin": [
         "Feature: Consulta de facturas de Infinito por fecha de cargue expuesta en Apigee",
         "Scenario Outline: Consumidor consulta facturas de una fecha de cargue válida",
         "Given una fecha de cargue válida obtenida de GET /facturas/cargue",
         "And el consumidor envía un x-apikey válido y el header Business-Line 800088702",
         f"When invoca GET {BASE}?RegistrosPorPagina=<registros>&fechaCargue=<fecha>&TieneRadicado=<radicado>&NitAdquiriente=<nit>",
         "Then Apigee responde HTTP 200",
         "And retorna en resultado el listado de facturas con idFactura, numeroFactura, cufe, fechaEmision, valorFactura, emisor y adquiriente",
         "And retorna los metadatos proximoCursor, tieneProxima y registrosPorPagina",
         "And la cantidad de facturas respeta RegistrosPorPagina",
         "And los filtros TieneRadicado y NitAdquiriente se aplican al resultado",
         "Examples:",
         "| registros | fecha | radicado | nit | resultado esperado |",
         "| 20 | fecha válida | false | 800088702 | 20 facturas del adquiriente 800088702 |",
         "| (sin enviar) | fecha válida | false | 800088702 | tamaño por defecto |",
         "| 5 | fecha válida | true / false | 800088702 | resultados distintos según el filtro |",
         "| 5 | fecha válida | false | 999 (inexistente) | sin facturas de otro adquiriente |",
         "| 5 | 2026-11-08 (sin cargue) | false | 800088702 | 200, listado vacío, tieneProxima=false |"]},
    {"clave": "E3", "titulo": "Paginación por cursor (IdFacturaCursor) en la consulta de facturas a través de Apigee", "prioridad": 1,
     "gherkin": [
         "Feature: Manejo de cursor en la consulta de facturas de Infinito",
         "Scenario: El consumidor recorre las páginas con el cursor devuelto",
         "Given una consulta de facturas por fecha de cargue válida con RegistrosPorPagina=10",
         "When el consumidor envía en IdFacturaCursor el proximoCursor de la página anterior (3 páginas)",
         "Then Apigee propaga el cursor al backend y responde HTTP 200 en cada página",
         "And proximoCursor corresponde al último idFactura de cada página",
         "And cada página trae idFactura menores al cursor enviado, en orden descendente",
         "And no se repiten facturas entre páginas",
         "Scenario: Cursor sin más registros",
         "When el consumidor envía IdFacturaCursor=1",
         "Then responde HTTP 200 con listado vacío, tieneProxima=false y proximoCursor=null"]},
    {"clave": "E4", "titulo": "Respuesta controlada ante errores de autenticación y validación en los endpoints de facturas de Infinito", "prioridad": 2,
     "gherkin": [
         "Feature: Manejo de errores en los endpoints de facturas de Infinito expuestos en Apigee",
         "Scenario Outline: Error de autenticación o de formato del request",
         "When el consumidor invoca <endpoint> con <condición>",
         "Then Apigee responde <http> con el error estándar <id>",
         "Examples:",
         "| endpoint | condición | http | id |",
         "| /facturas y /facturas/cargue | sin x-apikey | 401 | Authentication-001 |",
         "| /facturas y /facturas/cargue | x-apikey inválida | 401 | Authentication-001 |",
         "| /facturas y /facturas/cargue | sin Business-Line o inválido | 400 | FORMAT-001 |",
         "Scenario Outline: Parámetro de consulta inválido",
         "When el consumidor invoca /facturas con <parámetro>",
         "Then Apigee responde 400 con un error controlado conforme al estándar de integración",
         "Examples:",
         "| parámetro |",
         "| RegistrosPorPagina=0 |",
         "| RegistrosPorPagina=101 (máximo 100) |",
         "| RegistrosPorPagina=abc |",
         "| IdFacturaCursor=abc |",
         "| TieneRadicado=xyz |",
         "| fechaCargue=2026-13-45 |",
         "Scenario: Error de conectividad con el backend",
         "When Infinito no responde o responde 5xx",
         "Then Apigee devuelve una respuesta controlada (no replicable desde QA sin apoyo del equipo de desarrollo)"]},
]


def a_html(lineas):
    out = []
    for ln in lineas:
        sangria = "" if ln.startswith(("Feature", "Scenario", "Examples")) else "&nbsp;" * 4
        if ln.startswith("|"):
            sangria = "&nbsp;" * 8
        out.append(f"<div>{sangria}{html.escape(ln, quote=True)} </div>")
    return "".join(out)


def main():
    aplicar = "--aplicar" in sys.argv
    for t in TCS:
        print(f"\n===== NUEVO TC {t['clave']} (hijo de HT #{HT}) | prioridad {t['prioridad']} =====")
        print("Título:", t["titulo"])
        print("\n".join(t["gherkin"]))
    print(f"\nCampos: Area={AREA} | Iteración={ITER} | Asignado={QA} | Manual | Construcción | Integración | Estado inicial por defecto")
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return
    ado = ADO(Config())
    org = ado._wit("").rsplit("/_apis", 1)[0]
    ids = {}
    for t in TCS:
        ops = [
            {"op": "add", "path": "/fields/System.Title", "value": t["titulo"]},
            {"op": "add", "path": "/fields/System.Description", "value": a_html(t["gherkin"])},
            {"op": "add", "path": "/fields/System.AreaPath", "value": AREA},
            {"op": "add", "path": "/fields/System.IterationPath", "value": ITER},
            {"op": "add", "path": "/fields/System.AssignedTo", "value": QA},
            {"op": "add", "path": "/fields/Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390", "value": "Manual"},
            {"op": "add", "path": "/fields/Custom.Fase", "value": "Construcción"},
            {"op": "add", "path": "/fields/Custom.Niveldeprueba", "value": "Integración"},
            {"op": "add", "path": "/fields/Custom.Prioridaddecaso", "value": t["prioridad"]},
            {"op": "add", "path": "/relations/-", "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse", "url": f"{org}/_apis/wit/workItems/{HT}"}},
        ]
        r = ado._req("POST", ado._wit("workitems/$Caso%20de%20prueba?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        ids[t["clave"]] = r.json().get("id") if r.ok else None
        print(t["clave"], r.status_code, ids[t["clave"]] if r.ok else r.text[:400])
    print("--tcs " + ",".join(f"{k}={v}" for k, v in ids.items()))


if __name__ == "__main__":
    main()
