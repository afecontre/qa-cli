"""Pasa a Impedimento los TC que dependen del gestor de errores y deja en su Discussion la HT madre y el motivo.

Dry-run por defecto. Con --aplicar cambia el estado y comenta. Solo toca TC en estado New.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\impedimento_tcs_gestor_20261218.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Impedimento QA 2026-12-18"
BUG = 1362871
# TC -> HT madre
TCS = {1258906: 1242648, 1258904: 1242647, 1259023: 1242767, 1259024: 1242767}


def comentario(ht, ht_titulo):
    return (f"<div><b>{MARCA}</b></div><br>"
            f"<div>HT madre: <b>HT {ht} - {html.escape(ht_titulo)}</b>, que también quedó en Impedimento.</div><br>"
            f"<div>Motivo: el Bug {BUG} (el mensaje se reentrega en bucle cuando falla el envío al gestor de errores, porque se exige un Bundle id "
            "persistido y el mensaje es un MedicationRequest). Para validar este caso hace falta que se desplieguen el ajuste del equipo de desarrollo "
            "del lado del microservicio y el ajuste del equipo de interoperabilidad.</div><br>"
            "<div>Cuando estén desplegados se reejecuta este caso y se levanta el impedimento.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for tc, ht in TCS.items():
        f = ado.get_wi(tc)["fields"]
        h = ado.get_wi(ht)["fields"]
        print(f"TC {tc} [{f['System.State']}] {f['System.Title']}")
        print(f"   HT madre: {ht} [{h['System.State']}] {h['System.Title']}")
        if f["System.State"] != "New":
            print("   OMITIDO: el TC no está en New.\n")
            continue
        if aplicar:
            ok = ado.comentar(tc, comentario(ht, h["System.Title"]))
            ado.set_estado(tc, "Impedimento")
            print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado: {ado.get_wi(tc)['fields']['System.State']}\n")
        else:
            print("   (dry-run) estado New -> Impedimento y comentario con la HT madre.\n")
    print("Texto del comentario (ejemplo con el TC 1258906):")
    print("  HT madre: HT 1242648 - HT - Implementar reenvío de datos para errores 5xx, que también quedó en Impedimento.")
    print(f"  Motivo: el Bug {BUG} (bucle de reentregas al gestor de errores por exigir un Bundle id persistido) + ajuste del equipo de desarrollo y de interoperabilidad.")
    if not aplicar:
        print("\nPara escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
