# -*- coding: utf-8 -*-
"""
comentario_impedimento_ht_20261210.py - Comentario corto en la Discussion de las HT 1242641 y 1242646 con el motivo por el que siguen en Impedimento.
No cambia el estado de las HT. Por defecto es DRY-RUN; con --aplicar publica los comentarios.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\comentario_impedimento_ht_20261210.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Actualización QA 2026-12-10 - motivo del impedimento"
TEXTOS = {
    1242641: [
        "Sigue en Impedimento por una duda abierta con el equipo de desarrollo sobre la EAPB.",
        "Observado en QA (corridas del 2026-12-04, TC 1258886): cuando el Bundle no trae la Organization de la EAPB, o el Bundle no está disponible, "
        "el micro deja la EAPB acoplada a Organization/67bdd41d-5be5-ea61-6099-0b3dd053c687. Los Escenarios 2 y 3 piden la referencia desacoplada (#EPS010).",
        "Pendiente de confirmar: (1) de dónde toma el micro ese id y si es el comportamiento esperado; (2) si las Organizations son 2 o 3 "
        "(la descripción menciona tres y los escenarios 1 y 2 hablan de dos).",
        "La IPS y el gestor farmacéutico sí se acoplan o desacoplan según el criterio, con evidencia en los TC.",
    ],
    1242646: [
        "Sigue en Impedimento por el TC 1346386 - Construcción de referencias desacopladas con formato #identificador y marcado del recurso como desacoplado.",
        "Con el Bundle no disponible, 4 de los 5 ejemplos cumplen (Paciente #CC-1037600201, Profesional Prescriptor, IPS #0500104259 y gestor #GFA-860007336). "
        "El de la EAPB (#EPS010) no se puede validar: el micro mantiene la EAPB acoplada a una Organization.",
        "Pendiente de confirmar con el equipo de desarrollo si ese comportamiento es el esperado (misma duda de la HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA). "
        "Los demás TC de QA de esta HT están cerrados.",
    ],
}


def cuerpo(parrafos):
    return f"<div><b>{MARCA}</b></div>" + "".join(f"<div>{html.escape(p)}</div>" for p in parrafos)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for ht, parrafos in TEXTOS.items():
        f = ado.get_wi(ht)["fields"]
        previos = ado._req("GET", ado._wit(f"workItems/{ht}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        print(f"HT {ht} - {f['System.Title']} [{f['System.State']}]")
        print("   " + MARCA)
        for p in parrafos:
            print("   " + p)
        if MARCA in previos:
            print("   OMITIDO: ya tiene este comentario.\n")
            continue
        if aplicar:
            print(f"   comentario: {'OK' if ado.comentar(ht, cuerpo(parrafos)) else 'NO PUBLICADO'}")
            print(f"   estado después: {ado.get_wi(ht)['fields']['System.State']}")
        print()
    if not aplicar:
        print("Para escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
