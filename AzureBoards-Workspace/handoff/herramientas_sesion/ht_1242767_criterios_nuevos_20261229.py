"""HT 1242767 (Ajuste a envio de errores a Gestor de errores para DeadLetter) - criterios ajustados el 2026-12-29.

Los criterios quedaron con 2 escenarios (4xx a la DLQ y almacenamiento/configuracion de la DLQ); el escenario de
errores 5xx hacia la DLQ ya no esta. Este script hace, en orden:
  1) Refina el TC 1259025 al criterio nuevo (solo si esta en New).
  2) Cierra el TC 1259024 como "no aplica" (con comentario) y verifica el estado.
  3) Levanta el impedimento de la HT 1242767: comentario + Impedimento -> Disponible pruebas -> En pruebas.
Por defecto es DRY-RUN. Con --aplicar escribe en ADO y verifica. Cada paso es idempotente (por marca en comentarios / estado).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\ht_1242767_criterios_nuevos_20261229.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config, TIMEOUT  # noqa: E402

HT = 1242767
HT_NOMBRE = "HT - Ajuste a envio de errores a Gestor de errores para DeadLetter"
TC_REFINAR = 1259025
TC_NO_APLICA = 1259024
TC_NO_APLICA_NOMBRE = "Envío a la DLQ tras agotar los reintentos por error de infraestructura (5xx)"
TC_4XX = 1259023
TC_4XX_NOMBRE = "Envío inmediato a la DLQ cuando el Ministerio responde con un error de negocio (4xx)"
BUG = 1362871
MARCA_TC = "Cierre QA 2026-12-29 - no aplica"
MARCA_HT = "Levantamiento de impedimento QA 2026-12-29"

TITULO_NUEVO = "Almacenamiento de los mensajes de error con el id del recurso en la Dead Letter Queue"
GHERKIN = [
    "Característica: Almacenamiento en la Dead Letter Queue (DLQ) de los mensajes de error", "",
    "Escenario: Existe la DLQ y almacena los mensajes de error con el id del recurso MedicationRequestAddressing",
    "Dado que el microservicio RDA-Medication requiere una DLQ para gestionar los mensajes que no pudieron enviarse",
    "Cuando se configura la infraestructura para la DLQ según la configuración del gestor de reintentos",
    "Entonces existe una Dead Letter Queue (DLQ) para los MedicationRequestAddressing fallidos (un Cloud Storage Bucket)",
    "Y la DLQ es capaz de almacenar los mensajes de los errores con el id del recurso MedicationRequestAddressing",
    "Y el objeto almacenado se puede identificar por el id del recurso",
]
NOTA_TC = ("<div>Gherkin alineado con los criterios de aceptación vigentes de la HT #%d (ajustados el 2026-12-29): el escenario 2 "
           "habla de una DLQ capaz de almacenar los mensajes de los errores con el id del recurso, según la configuración del gestor de reintentos. "
           "Se retira la mención a la configuración parametrizable por variables de entorno, que el criterio ya no contempla.</div>" % HT)


def a_html(lineas):
    out = []
    for ln in lineas:
        if not ln:
            out.append("<div>&nbsp; </div>")
            continue
        sangria = "" if ln.startswith(("Característica", "Escenario")) else "&nbsp;" * 4
        out.append(f"<div>{sangria}{html.escape(ln, quote=True)} </div>")
    return "".join(out)


COMENTARIO_TC = f"""<div><b>{MARCA_TC}</b> - TC {TC_NO_APLICA} : {TC_NO_APLICA_NOMBRE}</div>
<div><br/></div>
<div>Los criterios de aceptación de la HT {HT} - {HT_NOMBRE} se ajustaron el 2026-12-29 y quedaron con dos escenarios:
el envío a la DLQ por error de negocio (4xx) y el almacenamiento y configuración de la DLQ. El escenario de errores de infraestructura (5xx)
enviados a la DLQ tras agotar los reintentos <b>ya no figura</b> en los criterios.</div>
<div><br/></div>
<div>Por lo anterior este caso ya no tiene criterio que lo respalde y se cierra como <b>no aplica</b>. No se ejecutó contra un criterio vigente.
El comportamiento de los errores 5xx (4 envíos, registro en el gestor de errores y ciclo de reintentos) se validó y quedó documentado en los casos de la
HT 1242648 - HT - Implementar reenvío de datos para errores 5xx.</div>"""

COMENTARIO_HT = f"""<div><b>{MARCA_HT}</b> - HT {HT} - {HT_NOMBRE}</div>
<div><br/></div>
<div>El impedimento se había puesto por el Bug {BUG} (el mensaje se reentregaba en bucle cuando fallaba el envío al gestor de errores). QA verificó el ajuste
el 2026-12-28 y el bug ya está cerrado. Además, los criterios de aceptación de la HT se ajustaron el 2026-12-29 y quedaron con dos escenarios.
La HT pasa a «En pruebas».</div>
<div><br/></div>
<table border="1" cellpadding="4" cellspacing="0">
<tr><th>Caso de prueba</th><th>Estado</th><th>Nota</th></tr>
<tr><td>TC {TC_4XX} - {TC_4XX_NOMBRE}</td><td>Cerrado</td><td>Ejecutado el 2026-12-28 con el servicio real. Queda una confirmación pendiente con el equipo de desarrollo sobre el contenido del objeto en la DLQ (ver el comentario del TC).</td></tr>
<tr><td>TC {TC_NO_APLICA} - {TC_NO_APLICA_NOMBRE}</td><td>Cerrado (no aplica)</td><td>El escenario ya no figura en los criterios.</td></tr>
<tr><td>TC {TC_REFINAR} - {TITULO_NUEVO}</td><td>New</td><td>Gherkin refinado al criterio vigente; se ejecuta ahora que la HT está en pruebas.</td></tr>
</table>"""


def tiene_marca(ado, wid, marca):
    r = ado._req("GET", ado._wit(f"workItems/{wid}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=TIMEOUT)
    return any(marca in c.get("text", "") for c in r.json().get("comments", []))


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    s = lambda i: ado.get_wi(i)["fields"]["System.State"]  # noqa: E731
    print(f"Estado actual: HT {HT} [{s(HT)}] | TC {TC_REFINAR} [{s(TC_REFINAR)}] | TC {TC_NO_APLICA} [{s(TC_NO_APLICA)}]")
    print(f"\n===== PASO 1: refinar TC {TC_REFINAR} =====")
    print("Título actual:", ado.get_wi(TC_REFINAR)["fields"]["System.Title"])
    print("Título nuevo: ", TITULO_NUEVO)
    print("\n".join(GHERKIN))
    print(f"\n===== PASO 2: cerrar TC {TC_NO_APLICA} como no aplica (comentario + estado Cerrado) =====")
    print(html.unescape(COMENTARIO_TC))
    print(f"\n===== PASO 3: levantar impedimento de la HT {HT} (comentario + Disponible pruebas -> En pruebas) =====")
    print(html.unescape(COMENTARIO_HT))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Para escribir: --aplicar")
        return

    # Paso 1
    if s(TC_REFINAR) != "New":
        print(f"\n1) TC {TC_REFINAR}: OMITIDO, no está en New ({s(TC_REFINAR)})")
    else:
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": TITULO_NUEVO},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(GHERKIN)},
               {"op": "add", "path": "/fields/System.History", "value": NOTA_TC}]
        r = ado._req("PATCH", ado._wit(f"workitems/{TC_REFINAR}?api-version=7.1"), headers=ado._headers(patch=True), json=ops, timeout=TIMEOUT)
        print(f"\n1) TC {TC_REFINAR} refinado: HTTP {r.status_code}")
    # Paso 2
    if tiene_marca(ado, TC_NO_APLICA, MARCA_TC):
        print(f"2) TC {TC_NO_APLICA}: comentario ya existe, se omite")
    else:
        print(f"2) TC {TC_NO_APLICA} comentario:", "OK" if ado.comentar(TC_NO_APLICA, COMENTARIO_TC) else "NO PUBLICADO")
    if s(TC_NO_APLICA) != "Cerrado":
        ok = ado.set_estado(TC_NO_APLICA, "Cerrado")
        print(f"   TC {TC_NO_APLICA} -> Cerrado: {'OK' if ok else 'RECHAZADO por ADO'} | estado real: {s(TC_NO_APLICA)}")
    # Paso 3
    if tiene_marca(ado, HT, MARCA_HT):
        print(f"3) HT {HT}: comentario ya existe, se omite")
    else:
        print(f"3) HT {HT} comentario:", "OK" if ado.comentar(HT, COMENTARIO_HT) else "NO PUBLICADO")
    if s(HT) == "Impedimento":
        ok1 = ado.set_estado(HT, "Disponible pruebas")
        print(f"   HT {HT} -> Disponible pruebas: {'OK' if ok1 else 'RECHAZADO'} | estado real: {s(HT)}")
        if s(HT) == "Disponible pruebas":
            ok2 = ado.set_estado(HT, "En pruebas")
            print(f"   HT {HT} -> En pruebas: {'OK' if ok2 else 'RECHAZADO'} | estado real: {s(HT)}")
    # Verificación
    print("\nVERIFICACIÓN EN ADO")
    f = ado.get_wi(TC_REFINAR)["fields"]
    print(f"  TC {TC_REFINAR} [{f['System.State']}] {f['System.Title'][:90]}")
    print(f"  TC {TC_NO_APLICA} [{s(TC_NO_APLICA)}] comentario: {tiene_marca(ado, TC_NO_APLICA, MARCA_TC)}")
    print(f"  HT {HT} [{s(HT)}] comentario: {tiene_marca(ado, HT, MARCA_HT)}")


if __name__ == "__main__":
    main()
