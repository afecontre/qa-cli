"""Pone en Impedimento las HT 1309756 y 1242766 (todo lo ejecutable con el simulador ya se corrio; lo que queda depende del equipo de desarrollo).

Comenta el motivo con enlaces al Bug y a los TC, y cambia el estado de la HT a Impedimento.
Dry-run por defecto. Con --aplicar escribe en ADO.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\impedimento_ht_1309756_1242766_20261221.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Impedimento QA 2026-12-21"
BUG = 1362871
MOTIVOS = {
    1309756: [
        "Los casos que se podían ejecutar con el simulador del Ministerio ya se ejecutaron: con el envío exitoso el micro publica la respuesta a SaludWeb "
        "(resultado exitoso, cola y hora de publicación quedan en el log).",
        "Falta, y depende del equipo de desarrollo: (1) el contrato acordado del mensaje de respuesta (campos, tipos y formato) y una forma de ver el "
        "mensaje en la cola de RabbitMQ para validar la \"información acordada\"; (2) cómo simular que RabbitMQ no está disponible; (3) la respuesta sobre el "
        "rechazo err-000 que da el Ministerio real al enviar (\"No tienen 'identifier' y/o 'display'\" en el Composition).",
        "Los casos de falla dependen además del Bug {bug}: cuando el envío falla, el micro no logra entregar el mensaje al gestor de errores y lo reintenta en bucle.",
    ],
    1242766: [
        "Los casos que se podían ejecutar con el simulador del Ministerio ya se ejecutaron: el No Direccionamiento (doNotPerform = true, status stopped, causa ND07) "
        "se procesa acoplado cuando todas las referencias están en el Bundle y desacoplado cuando son parciales, y se publica a SaludWeb.",
        "Falta, y depende del equipo de desarrollo: (1) cómo se ve en el mensaje a SaludWeb el estado \"enviado acoplado\" / \"enviado desacoplado\" que pide el criterio "
        "(en el log solo vemos status=SUCCESS); (2) dónde se verifica la persistencia en el Healthcare API; (3) el código del catálogo para \"Paciente cambió de EPS\"; "
        "(4) cómo se envía un No Direccionamiento por la vía que devuelve el error HTTP 4XX del escenario 3.",
        "El escenario 3 depende además del Bug {bug}: un JSON inválido falla en la normalización y el mismo mensaje se reentrega en bucle.",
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
    return w["fields"]["System.State"], w["fields"]["System.Title"], sorted(r)


def comentario(base, ht, titulo, tcs):
    bug = f"<a href=\"{base}/_workitems/edit/{BUG}\">{BUG}</a>"
    mot = "".join(f"<li>{html.escape(t).replace('{bug}', str(BUG)).replace(str(BUG), bug, 1) if '{bug}' in t else html.escape(t)}</li>" for t in MOTIVOS[ht])
    filas = "".join(f"<li>TC <a href=\"{base}/_workitems/edit/{i}\">{i}</a> - {html.escape(t)}: <b>{e}</b></li>" for i, t, e in tcs)
    return (f"<div><b>{MARCA}</b> - HT {ht} - {html.escape(titulo)}</div><br>"
            f"<div>Motivo del impedimento:</div><ul>{mot}</ul>"
            f"<div>Casos de prueba de la HT:</div><ul>{filas}</ul>"
            "<div>Cuando el equipo de desarrollo responda y se desplieguen los ajustes se retoman los casos pendientes y se levanta el impedimento.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    base = ado._wit("").rsplit("/_apis", 1)[0]
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for ht in MOTIVOS:
        estado, titulo, tcs = tcs_hijos(ado, ht)
        print(f"HT {ht} [{estado}] {titulo}")
        for i, t, e in tcs:
            print(f"   TC {i} [{e}] {t[:95]}")
        previos = ado._req("GET", ado._wit(f"workItems/{ht}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene este comentario.\n")
            continue
        print("   Motivo:")
        for m in MOTIVOS[ht]:
            print("    -", m.replace("{bug}", str(BUG)))
        if aplicar:
            ok = ado.comentar(ht, comentario(base, ht, titulo, tcs))
            ado.set_estado(ht, "Impedimento")
            print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado: {ado.get_wi(ht)['fields']['System.State']}\n")
        else:
            print(f"   (dry-run) comentario + estado {estado} -> Impedimento.\n")
    if not aplicar:
        print("Para escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
