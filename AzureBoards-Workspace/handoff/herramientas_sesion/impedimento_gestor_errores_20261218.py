"""Comenta el motivo de impedimento en las HT 1242648, 1242647 y 1242767 (dependencia del gestor de errores).

Solo comenta: NO cambia el estado de las HT (lo cambia el usuario).
Por defecto es DRY-RUN. Con --aplicar publica los comentarios.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\impedimento_gestor_errores_20261218.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Impedimento QA 2026-12-18"
BUG = 1362871
# HT -> TC que quedan pendientes por la dependencia
PENDIENTES = {
    1242648: [1258906],
    1242647: [1258904],
    1242767: [1259023, 1259024],
}

MOTIVO = [
    "Se creó el Bug %d: cuando el mensaje que publica QA (un MedicationRequest, sin Bundle id) falla y debe ir al gestor de errores, "
    "el micro exige un Bundle id persistido, no logra entregarlo y el mensaje se reentrega en bucle." % BUG,
    "En la reunión con el equipo de desarrollo se socializaron los ajustes requeridos. El equipo de desarrollo puede hacer el ajuste del lado del "
    "microservicio, pero existe una dependencia con el equipo de interoperabilidad, que también debe hacer un ajuste.",
    "Hasta que ambos ajustes estén desplegados no se puede validar en QA el envío de los mensajes al gestor de errores.",
]


def comentario(ht, titulo, tcs):
    mot = "".join(f"<li>{html.escape(t)}</li>" for t in MOTIVO)
    filas = "".join(f"<li>TC {i} - {html.escape(t)}: <b>{e}</b></li>" for i, t, e in tcs)
    return (f"<div><b>{MARCA}</b> - HT {ht} - {html.escape(titulo)}</div><br>"
            "<div>Motivo del impedimento:</div>"
            f"<ul>{mot}</ul>"
            f"<div>Casos de prueba que dependen del gestor de errores:</div><ul>{filas}</ul>"
            "<div>Cuando estén desplegados los ajustes se reejecutan estos casos y se levanta el impedimento.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for ht, tc_ids in PENDIENTES.items():
        w = ado.get_wi(ht)["fields"]
        tcs = []
        for i in tc_ids:
            f = ado.get_wi(i)["fields"]
            tcs.append((i, f["System.Title"], f["System.State"]))
        print(f"HT {ht} [{w['System.State']}] {w['System.Title']}")
        for i, t, e in tcs:
            print(f"   TC {i} [{e}] {t}")
        previos = ado._req("GET", ado._wit(f"workItems/{ht}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene este comentario.\n")
            continue
        if aplicar:
            ok = ado.comentar(ht, comentario(ht, w["System.Title"], tcs))
            print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado de la HT sin cambios: {ado.get_wi(ht)['fields']['System.State']}\n")
        else:
            print("   (dry-run) se publicaría el comentario; el estado de la HT no se toca.\n")
    print("Texto del motivo (igual en las tres HT):")
    for t in MOTIVO:
        print("  -", t)
    if not aplicar:
        print("\nPara escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
