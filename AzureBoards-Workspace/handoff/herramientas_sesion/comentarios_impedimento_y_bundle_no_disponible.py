"""Adds ADO comments: (a) Impedimento reasons on HT 1242646 and HT 1242641, (b) the 2026-12-03 decision about the
"Bundle no disponible" scenario on TCs 1337761, 1337762 and 1303660. Does NOT change any state.

Dry-run by default. Use --aplicar to write to ADO.
"""
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

COMENTARIOS = {
    1242646: (
        "<div>Tras el ajuste de los criterios de aceptación realizado el 02/12/2026, los casos de prueba fueron rediseñados "
        "y alineados con los escenarios vigentes. Se retiraron las validaciones de notificación a SaludWeb, cola de mensajes "
        "fallidos y backoff exponencial.</div>"
        "<div>La HT permanece en Impedimento porque el escenario de reintentos ante falla transitoria (TC 1258901) no puede "
        "probarse de forma independiente: hoy una sola variable de URL base aplica a todas las llamadas al Gobierno, por lo que "
        "la falla se produce siempre en la primera fase. El impedimento se levantará cuando el equipo de desarrollo habilite "
        "variables independientes por flujo, o se construya un mock del Gobierno que permita simular errores por ruta.</div>"
    ),
    1242641: (
        "<div>Tras el ajuste de los criterios de aceptación realizado el 02/12/2026, los casos de prueba fueron rediseñados "
        "(dos Organizations: EAPB e IPS Prestadora).</div>"
        "<div>La HT permanece en Impedimento porque el escenario \"solo una de las dos Organizations se encuentra en el Bundle\" "
        "no tiene data disponible y está pendiente de definir con el equipo de RDA. Además se está aclarando con la analista si "
        "el criterio considera dos o tres campos de Organization.</div>"
    ),
}
NOTA_BUNDLE = (
    "<div>Decisión acordada con la analista el 03/12/2026: el escenario \"Bundle no disponible\" se da por cubierto con "
    "esta evidencia. Paciente sin RDA (CC 9999000111): la búsqueda del Composition no devuelve resultados "
    "(candidatesFound=0, documentAvailable=false), el microservicio continúa en modo desacoplado con las referencias "
    "construidas desde los datos de SaludWeb y no realiza consultas adicionales al Gobierno entre la búsqueda y el envío.</div>"
    "<div>Si más adelante se logra forzar el fallo del detalle del RDA (404, 400 o 500), se repetirá el escenario "
    "de forma literal.</div>"
)
TCS_BUNDLE = [1337761, 1337762, 1303660]


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    plan = [] if "--solo-tc" in sys.argv else [(i, c) for i, c in COMENTARIOS.items()]
    if "--solo-ht" not in sys.argv:
        plan += [(t, NOTA_BUNDLE) for t in TCS_BUNDLE]
    for wid, texto in plan:
        wi = ado.get_wi(wid)
        f = wi["fields"] if wi else {}
        print(f"\n===== #{wid} [{f.get('System.State')}] {f.get('System.Title')} =====")
        print(texto.replace("</div>", "\n").replace("<div>", ""))
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito (los estados no se cambian en ningún caso). Use --aplicar.")
        return
    for wid, texto in plan:
        print(wid, "comentario" , "OK" if ado.comentar(wid, texto) else "FALLO")


if __name__ == "__main__":
    main()
