"""Correccion del comentario de cierre del TC 1259023 (2026-12-29).

El comentario del 2026-12-28 marco PASA la validacion "el gestor de errores almacena el
MedicationRequest original en el bucket" sin haber abierto el objeto. El 2026-12-29 se abrio
el objeto y su contenido es el detalle del error + bundleId, no el MedicationRequest original.

Solo publica un comentario. NO cambia el estado del TC ni adjunta archivos.
Por defecto es DRY-RUN. Con --aplicar escribe en ADO y verifica.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\correccion_tc_1259023_20261229.py [--aplicar]
"""
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config, TIMEOUT  # noqa: E402

TC = 1259023
TITULO_TC = "Envío inmediato a la DLQ cuando el Ministerio responde con un error de negocio (4xx)"
MARCA = "Corrección de evidencia QA 2026-12-29"

CUERPO = f"""<div><b>{MARCA}</b> - TC {TC} : {TITULO_TC}</div>
<div><br/></div>
<div>Se corrige una validación del comentario de cierre del 2026-12-28. En ese comentario la validación
«El gestor de errores almacena el MedicationRequest original en el bucket de deadletter» quedó en PASA, pero el objeto
no se había abierto: se dio por válido solo con el log del gestor de errores que compartió el equipo de interoperabilidad.</div>
<div><br/></div>
<div><b>Lo observado el 2026-12-29</b> al abrir el objeto
<i>34fa5edd-0666-467f-97bc-035ed31c5a06_2026-12-23T21-46-54-696Z.json</i> del bucket de deadletter de QA:</div>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Validación</th><th>Esperado (criterio del TC)</th><th>Obtenido</th><th>Resultado</th></tr>
<tr><td>El objeto existe en el bucket de deadletter para el id enviado</td><td>Objeto con el id del mensaje</td>
<td>Existe un JSON válido nombrado con el id del MedicationRequest y la fecha</td><td>PASA</td></tr>
<tr><td>El objeto contiene el error del Ministerio</td><td>Detalle del error 4xx</td>
<td>Trae <i>message</i> con la respuesta del Ministerio, <i>issues</i>, <i>metadata.bundleId</i>, <i>origin</i>, <i>correlationId</i> y <i>dateTime</i></td><td>PASA</td></tr>
<tr><td>El objeto contiene el MedicationRequestAddressing original</td><td>«envía de forma inmediata el MedicationRequestAddressing original a la Dead Letter Queue»</td>
<td>No trae el recurso original (no tiene resourceType, id, paciente ni medicamento); solo lo referencia por <i>metadata.bundleId</i></td><td>PENDIENTE de confirmar con el equipo de desarrollo</td></tr>
</table>
<div><br/></div>
<div><b>Pendiente:</b> confirmar con el equipo de desarrollo si es intencional que el objeto guarde únicamente el detalle del error
(con el original recuperable desde el store por id) o si el criterio exige guardar el MedicationRequestAddressing completo.
Según esa respuesta, el TC se mantiene en «Cerrado» o se reabre para volver a ejecutarlo.</div>
<div><br/></div>
<div>El resto de la evidencia del comentario del 2026-12-28 no cambia (400 del Ministerio, 1 solo envío sin reintentos, ACK,
tipificación BUSINESS y comando al gestor de errores). El contenido del objeto se revisó sin copiar su texto completo a esta evidencia.</div>
"""


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    wi = ado.get_wi(TC)["fields"]
    print(f"TC {TC} [{wi['System.State']}] {wi['System.Title']}")
    r = ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=TIMEOUT)
    previos = [c for c in r.json().get("comments", []) if MARCA in c.get("text", "")]
    print(f"comentarios del TC: {len(r.json().get('comments', []))} | ya tiene esta corrección: {bool(previos)}")
    print("\n--- comentario a publicar ---\n" + CUERPO)
    if not aplicar:
        print("(dry-run) no se escribió nada. No cambia el estado del TC. Para escribir: --aplicar")
        return
    if previos:
        print("OMITIDO: ya existe el comentario de corrección.")
        return
    ok = ado.comentar(TC, CUERPO)
    print(f"comentario: {'OK' if ok else 'NO PUBLICADO'}")
    r = ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=TIMEOUT)
    txt = "".join(c.get("text", "") for c in r.json().get("comments", []))
    print("verificación -> estado:", ado.get_wi(TC)["fields"]["System.State"],
          "| corrección presente:", MARCA in txt, "| sin apikey:", "apikey" not in txt.lower())


if __name__ == "__main__":
    main()
