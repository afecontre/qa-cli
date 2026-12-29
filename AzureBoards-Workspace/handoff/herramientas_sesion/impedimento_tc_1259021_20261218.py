"""Pasa a Impedimento el TC 1259021 (HT 1242766, No Direccionamiento inválido) y comenta con enlaces a la HT y al Bug.

Dry-run por defecto. Con --aplicar cambia el estado y comenta. Solo toca el TC si está en New.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\impedimento_tc_1259021_20261218.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Impedimento QA 2026-12-18"
HT = 1242766
BUG = 1362871
TC = 1259021


def comentario(base, ht_titulo):
    return (f"<div><b>{MARCA}</b></div><br>"
            f"<div>Historia técnica: <a href=\"{base}/_workitems/edit/{HT}\">{HT} - {html.escape(ht_titulo)}</a>. "
            "La HT continúa en pruebas con los demás casos.</div><br>"
            f"<div>Motivo: el Bug <a href=\"{base}/_workitems/edit/{BUG}\">{BUG}</a> (el mensaje se reentrega en bucle cuando falla el envío "
            "al gestor de errores, porque se exige un Bundle id persistido y el mensaje es un MedicationRequest). Se observó que un No Direccionamiento "
            "inválido (statusReason sin codificar) falla en la normalización, el micro no logra entregarlo al gestor de errores y el mismo mensaje se "
            "reentrega en bucle. Para validar este caso hace falta que se desplieguen el ajuste del equipo de desarrollo del lado del microservicio y "
            "el ajuste del equipo de interoperabilidad.</div><br>"
            "<div>Cuando estén desplegados se reejecuta este caso y se levanta el impedimento.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    base = ado._wit("").rsplit("/_apis", 1)[0]
    ht = ado.get_wi(HT)["fields"]
    f = ado.get_wi(TC)["fields"]
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    print(f"HT {HT} [{ht['System.State']}] {ht['System.Title']} (no se modifica)")
    print(f"TC {TC} [{f['System.State']}] {f['System.Title']}")
    if f["System.State"] != "New":
        print("   OMITIDO: el TC no está en New.")
        return
    if aplicar:
        ok = ado.comentar(TC, comentario(base, ht["System.Title"]))
        ado.set_estado(TC, "Impedimento")
        print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado: {ado.get_wi(TC)['fields']['System.State']}")
    else:
        print("   (dry-run) estado New -> Impedimento y comentario con enlaces.")
        print("\nTexto del comentario:")
        print(f"  Historia técnica: [{HT} - {ht['System.Title']}](enlace). La HT continúa en pruebas con los demás casos.")
        print(f"  Motivo: el Bug [{BUG}](enlace) (bucle de reentregas al gestor de errores por exigir un Bundle id persistido). Se observó que un")
        print("  No Direccionamiento inválido (statusReason sin codificar) falla en la normalización, el micro no logra entregarlo al gestor de")
        print("  errores y el mismo mensaje se reentrega en bucle. Hacen falta el ajuste del equipo de desarrollo y el del equipo de interoperabilidad.")
        print("\nPara escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
