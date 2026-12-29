"""Refina el TC 1303661 (HT 1283001) al criterio vigente: el codigo vida es Composition.id (confirmado por desarrollo 2026-12-21).

El Gherkin anterior decia "extraer Composition.identifier.value como codigo vida". El criterio de la HT dice Composition.id.
El TC esta Cerrado (evidencia 2026-12-04 con identifier.value=593324), asi que se reabre a "En progreso" hasta repetir la prueba.

Dry-run por defecto. Con --aplicar escribe en ADO.
"""
import html
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

TC = 1303661
HT = 1283001
TITULO = "Mapeo de la referencia RDA en supportingInformation con formato acoplado y código vida"
GHERKIN = [
    "Característica: Resolución de la referencia RDA (código vida) desde el Bundle del RDA",
    "",
    "Escenario: La referencia RDA se extrae del Composition y se mapea en supportingInformation",
    "Dado que el microservicio RDA-Medication cuenta con el Bundle del RDA en memoria",
    "Cuando localiza el recurso con resourceType \"Composition\" dentro del Bundle",
    "Entonces debe extraer el Composition.id como código vida",
    "Y debe construir y mapear en MedicationRequest.supportingInformation:ReferenceRDA la referencia con formato acoplado Composition/{{Composition.id}}",
    "Y debe incluir el Composition.id (código vida) como dato de soporte en ese campo",
    "Y debe registrar en logs el código vida extraído asociado al campo Composition.identifier.value",
]
NOTA = ("<div>Gherkin traducido a español y alineado con el criterio de aceptación vigente de la HT #%d: "
        "el código vida es el Composition.id (confirmado por el equipo de desarrollo el 2026-12-21). "
        "Antes decía que se extraía Composition.identifier.value como código vida; la evidencia del 2026-12-04 "
        "se tomó con ese criterio anterior, por lo que el caso se reabre para repetirlo.</div>" % HT)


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
    f = ado.get_wi(TC)["fields"]
    print(f"===== TC #{TC} [{f['System.State']}] =====")
    print("Título actual:", f["System.Title"])
    print("Título nuevo: ", TITULO)
    print("\n".join(GHERKIN))
    print("\nPasos: actualizar Description + nota en Discusión + pasar de %s a 'En progreso' (se cierra de nuevo con la evidencia de la corrida nueva)." % f["System.State"])
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")
        return
    ops = [{"op": "replace", "path": "/fields/System.Title", "value": TITULO},
           {"op": "replace", "path": "/fields/System.Description", "value": a_html(GHERKIN)},
           {"op": "add", "path": "/fields/System.History", "value": NOTA}]
    r = ado._req("PATCH", ado._wit(f"workitems/{TC}?api-version=7.1"),
                 headers=ado._headers(patch=True), json=ops, timeout=30)
    print("refinar", r.status_code)
    ado.set_estado(TC, "En progreso")
    print("estado ahora:", ado.get_wi(TC)["fields"]["System.State"])


if __name__ == "__main__":
    main()
