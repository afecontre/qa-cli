# -*- coding: utf-8 -*-
"""
desbloqueo_ht_1242641_1242646_20261216.py - Comentario de "Desbloqueo QA" en las HT 1242641 y 1242646 (hoy en Impedimento).
Solo comenta: NO cambia el estado de las HT (lo cambia el usuario). Se niega a comentar si algun TC hijo no esta Cerrado.
Por defecto es DRY-RUN. Con --aplicar publica los comentarios.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\desbloqueo_ht_1242641_1242646_20261216.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Desbloqueo QA 2026-12-16"
MOTIVOS = {
    1242641: [
        ("Duda sobre la EAPB (12-10 y 12-11)",
         "El equipo de desarrollo confirmó que la EAPB debe ir desacoplada cuando el Bundle no está disponible. El Bug 1355764 quedó corregido y se reprobó el "
         "2026-12-16 con el build nuevo: con el detalle 404, la búsqueda 404 y el detalle sin la Organization de la EAPB, la EAPB sale desacoplada (#EPS010); con el Bundle "
         "completo sigue saliendo acoplada con el ID gubernamental, sin regresión."),
        ("Organizations: ¿dos o tres? (12-03 y 12-10)",
         "El equipo de desarrollo indicó que son tres (EAPB, IPS y gestor farmacéutico): el gestor se acopla si el Bundle lo trae y, si no, va desacoplado (#GFA-NIT). "
         "Coincide con lo observado: con el servicio real el gestor sale desacoplado (#GFA-860007336) y con un simulador cuyo Bundle lo enlaza sale acoplado. "
         "Queda por confirmar con el equipo de desarrollo en qué punto del Bundle real llega el gestor; no afecta a los casos de prueba."),
        ("Escenario con solo una de las Organizations en el Bundle (12-03)",
         "Cubierto con el TC 1258886 (acopla la encontrada y desacopla la faltante), ejecutado con un simulador del servicio gubernamental."),
    ],
    1242646: [
        ("TC 1346386 y duda de la EAPB (12-10 y 12-11)",
         "El TC 1346386 pasó sus 10 validaciones el 2026-12-16 (los 5 ejemplos #identificador del criterio, el recurso marcado como desacoplado, las referencias resueltas con "
         "ID gubernamental completo y los datos originales de SaludWeb) y se cerró. El Bug 1355764 está corregido y cerrado."),
        ("Reintentos ante falla transitoria, TC 1258901 (12-03)",
         "El impedimento se levantaría con variables de URL por flujo o con un simulador del gobierno que simulara errores por ruta. El simulador ya existe y el TC 1258901 está cerrado."),
    ],
}


def tcs_hijos(ado, ht):
    w = ado.get_wi(ht, relations=True)
    r = []
    for x in w.get("relations", []):
        if x["rel"] == "System.LinkTypes.Hierarchy-Forward":
            i = int(x["url"].rsplit("/", 1)[-1])
            f = ado.get_wi(i)["fields"]
            if f["System.WorkItemType"] == "Caso de prueba":
                r.append((i, f["System.Title"], f["System.State"]))
    return w["fields"]["System.State"], w["fields"]["System.Title"], r


def comentario(ht, titulo, tcs):
    mot = "".join(f"<li><b>{html.escape(t)}:</b> {html.escape(d)}</li>" for t, d in MOTIVOS[ht])
    filas = "".join(f"<li>TC {i} - {html.escape(t)}: <b>{e}</b></li>" for i, t, e in tcs)
    return (f"<div><b>{MARCA}</b> - HT {ht} - {html.escape(titulo)}</div><br>"
            "<div>Se levantan los motivos del impedimento registrados en esta HT:</div>"
            f"<ul>{mot}</ul>"
            f"<div>Casos de prueba de la HT:</div><ul>{filas}</ul>"
            "<div>La HT puede volver a «En pruebas».</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for ht in MOTIVOS:
        estado, titulo, tcs = tcs_hijos(ado, ht)
        abiertos = [i for i, _, e in tcs if e != "Cerrado"]
        print(f"HT {ht} [{estado}] {titulo}")
        for i, t, e in tcs:
            print(f"   TC {i} [{e}] {t}")
        if abiertos:
            print(f"   NO se comenta: TC abiertos {abiertos}\n")
            continue
        previos = ado._req("GET", ado._wit(f"workItems/{ht}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene este comentario.\n")
            continue
        for t, d in MOTIVOS[ht]:
            print(f"   · {t}: {d}")
        if aplicar:
            ok = ado.comentar(ht, comentario(ht, titulo, tcs))
            print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado de la HT sin cambios: {ado.get_wi(ht)['fields']['System.State']}\n")
        else:
            print("   (dry-run) se publicaría el comentario; el estado de la HT no se toca.\n")
    if not aplicar:
        print("Para escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
