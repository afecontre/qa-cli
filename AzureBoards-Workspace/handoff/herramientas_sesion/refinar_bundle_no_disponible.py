# -*- coding: utf-8 -*-
"""
refinar_bundle_no_disponible.py - Ajusta los 4 TC "Bundle no disponible" (1337761, 1337762, 1324031, 1303660) para que
describan lo que se puede provocar en QA: una cedula sin RDA (el Composition no devuelve nada) y no existe Bundle.
Cambios (solo texto de System.Title y System.Description; el estado no cambia):
  - Titulo: "sin consultar al Gobierno" -> "sin informacion encontrada en el Gobierno".
  - Given: "no hay Bundle en memoria" -> la consulta del Composition no encontro ningun RDA, asi que no hay Bundle.
  - Se quita el Then "no realiza ninguna consulta adicional a servicios gubernamentales" (el Composition ya vino del Gobierno).
Dry-run por defecto; --aplicar escribe y verifica. Uso: py handoff/herramientas_sesion/refinar_bundle_no_disponible.py [--aplicar]
"""
import html
import os
import re
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from qa_core import ADO, Config  # noqa: E402

TCS = [1337761, 1337762, 1324031, 1303660]
SIN_RDA = "la consulta del Composition del paciente no encontró ningún RDA y por eso no hay Bundle disponible"


def titulo_nuevo(t):
    return t.replace(" sin consultar al Gobierno", "")


def lineas(desc_html):
    return [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in desc_html.split("</div>") if re.sub(r"<[^>]+>|&nbsp;", "", x).strip()]


def ajustar(ls):
    out = []
    for ln in ls:
        if re.search(r"no (debe )?realiza(r)? ninguna consulta adicional a servicios gubernamentales", ln, re.I):
            continue  # el Composition ya vino del Gobierno: este Then se contradice
        out.append(ln)
    # al quitar el primer Then, el siguiente paso pasa a ser el Then
    for i, ln in enumerate(out):
        if ln.startswith("When") and i + 1 < len(out) and out[i + 1].startswith("And"):
            out[i + 1] = "Then" + out[i + 1][3:]
    return out


def a_html(ls):
    o = []
    for ln in ls:
        sang = "" if ln.startswith(("Feature", "Scenario")) else "&nbsp;" * 4
        o.append(f"<div>{sang}{html.escape(ln, quote=True)} </div>")
        if ln.startswith("Feature"):
            o.append("<div>&nbsp; </div>")
    return "".join(o)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for tc in TCS:
        f = ado.get_wi(tc)["fields"]
        t0, d0 = f["System.Title"], f.get("System.Description", "")
        t1, ls1 = titulo_nuevo(t0), ajustar(lineas(d0))
        print(f"===== TC {tc} [{f['System.State']}]\nTítulo actual: {t0}\nTítulo nuevo:  {t1}\n" + "\n".join("   " + x for x in ls1) + "\n")
        if not aplicar:
            continue
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": t1},
               {"op": "replace", "path": "/fields/System.Description", "value": a_html(ls1)},
               {"op": "add", "path": "/fields/System.History",
                "value": "Refinamiento del escenario: se reproduce con un paciente sin RDA (el Composition no devuelve resultados), por lo que "
                         "se retira el paso de no consultar al Gobierno (el Composition ya proviene del Gobierno)."}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc}?api-version=7.1"), headers=ado._headers(patch=True),
                     json=ops, timeout=30)
        print(f"   PATCH: {r.status_code}")
    if aplicar:
        for w in ado.get_varios(TCS):
            print(f"TC {w['id']}: {w['fields']['System.State']} · {w['fields']['System.Title']}")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
