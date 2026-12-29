# -*- coding: utf-8 -*-
"""
evidencia_sin_referencias.py - Evidencia complementaria (Excel + JSON + log) y comentario en ADO de la corrida
04_casos_bundle.py --caso sin_referencias del 2026-11-26 (mensaje publicado SIN subject.reference, encounter, Composition ni
Practitioner.reference). TC ya Cerrados: solo agrega evidencia y comentario; NO cambia estados.

  TC 1258890  HT 1242643  Practitioner acoplado: el ms rellena la referencia aunque el mensaje no la traia
  TC 1258881  HT 1242640  Patient: el ms rellena subject.reference
  TC 1303658  HT 1282949  Encounter: el ms rellena encounter

Por defecto DRY-RUN; con --aplicar sube adjuntos y comenta. Uso:
  py handoff/herramientas_sesion/evidencia_sin_referencias.py [--aplicar] [--carpeta <ruta a .../sin_referencias>]
"""
import glob
import json
import os
import re
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
os.chdir(RAIZ)
import evidencia_casos_bundle as cb  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

cb.MARCA = "Ejecución QA 2026-11-26 (sin referencias gubernamentales)"
MARCA = cb.MARCA


def carpeta_por_defecto():
    c = glob.glob(os.path.join(RAIZ, "paquete_vicent", "Resultados", "**", "04_casos_bundle", "20261126_143504", "sin_referencias"), recursive=True)
    if not c:
        raise SystemExit("No encuentro la carpeta de la corrida 20261126_143504; usa --carpeta.")
    return c[0]


def f_practitioner(sp):
    lg, pub, ent = sp
    si = next(s for s in ent["supportingInformation"] if s.get("id") == "PrescriberPractitioner")
    f = [fila("El mensaje publicado NO trae la referencia del prescriptor (PrescriberPractitioner.reference)", "PrescriberPractitioner sin reference",
              f"reference en el recurso publicado: {si.get('reference')}", "reference" not in si)]
    f += base.tc_practitioner(lg, ent, pub)
    g = lg.buscar("rejected by government: status=")
    txt = next((re.search(r'"text": "([^"]+)"', x).group(1) for x in lg.lineas if '"text": "Los recursos' in x), "")
    f.append(fila("Resultado del envío al Ministerio (fuera del alcance de este TC)", "informativo",
                  (Log.msg(g)[:110] + " · " + txt[:150]) if g else "aceptado", False,
                  "El Ministerio rechazó con 400 porque el Composition del RDA llega sin 'identifier' y/o 'display' (el ms lo registra como detalle "
                  "parcialmente resuelto). No afecta la resolución del Practitioner que valida este TC.", estado="INFO"))
    return f


def main():
    aplicar = "--aplicar" in sys.argv
    carp = sys.argv[sys.argv.index("--carpeta") + 1] if "--carpeta" in sys.argv else carpeta_por_defecto()
    sp = cb.cargar(carp)
    lg, pub, ent = sp
    pub_txt = f"Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT (paciente CC {ent['subject']['identifier']['value']}, sin referencias gubernamentales)."
    plan = [(1258890, "HT 1242643 - Resolver Referencias Practitioner desde el Bundle del RDA", f_practitioner(sp),
             pub_txt + " Refuerza el cierre: el ms resuelve el Practitioner y lo acopla aunque el mensaje no traía la referencia."),
            (1258881, "HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", cb.f_complemento_patient(sp),
             "Evidencia complementaria. " + pub_txt),
            (1303658, "HT 1282949 - Resolver Referencia al Encounter desde el Bundle del RDA", cb.f_complemento_encounter(sp),
             "Evidencia complementaria. " + pub_txt)]
    out = os.path.join("output", "sin_referencias_20261126", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = lg.redactado()
    ruta_log = os.path.join(out, "Log_rda_medications_sin_referencias_20261126.txt")
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {os.path.abspath(out)}\n")
    resumen = []
    for tc, ht, filas, intro in plan:
        wi = ado.get_wi(tc)
        titulo, estado = wi["fields"]["System.Title"], wi["fields"]["System.State"]
        ver = cb.veredicto(filas)
        xl, js = f"Evidencia_TC_{tc}_sin_referencias.xlsx", f"TC_{tc}_sin_referencias.json"
        base.guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, f"TC_{tc}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · estado: sin cambio")
        for x in filas:
            print(f"   {x[3]:<9} {x[0][:100]}")
        resumen.append(tc)
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, {os.path.basename(ruta_log)} + comentario\n")
            continue
        adj = []
        for ruta, nombre in ((os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), xl), (os.path.join(out, f"TC_{tc}.json"), js),
                             (ruta_log, f"Log_rda_medications_TC_{tc}_sin_referencias_20261126.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, cb.comentario(tc, titulo, ht, intro, filas, ver, adj, "Comentario complementario: el estado del TC no cambia."))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}\n")
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios(resumen):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
