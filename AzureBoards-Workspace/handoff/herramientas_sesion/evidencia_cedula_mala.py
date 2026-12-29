# -*- coding: utf-8 -*-
"""
evidencia_cedula_mala.py - Evidencia (Excel + JSON + log) y comentario en ADO de la corrida 04_casos_bundle.py --caso cedula_mala
del 2026-11-26 (paciente CC 9999000111 sin RDA: el Composition no devuelve nada y no hay Bundle).

  Propone CERRAR (cobertura completa):
    TC 1337761  HT 1242640  Patient desacoplado sin Bundle
    TC 1337762  HT 1242643  Practitioner desacoplado sin Bundle
    TC 1324031  HT 1242641  Tres Organizations desacopladas sin Bundle
    TC 1303660  HT 1282949  Omision de la resolucion del Encounter sin Bundle
  Solo evidencia complementaria (el estado NO cambia; el TC pide un Bundle que exista pero venga incompleto):
    TC 1258882  HT 1242640  Bundle sin Patient
    TC 1258885  HT 1242641  Bundle sin ninguna Organization

Por defecto DRY-RUN; con --aplicar sube adjuntos, comenta y cambia estados. Uso:
  py handoff/herramientas_sesion/evidencia_cedula_mala.py [--aplicar] [--carpeta <ruta a .../cedula_mala>]
"""
import glob
import html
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

MARCA = "Ejecución QA 2026-11-26 (cédula sin RDA)"
cb.MARCA = MARCA
DOC = "9999000111"


def carpeta_por_defecto():
    c = glob.glob(os.path.join(RAIZ, "paquete_vicent", "Resultados", "**", "04_casos_bundle", "*", "cedula_mala"), recursive=True)
    if not c:
        raise SystemExit("No encuentro la carpeta de la corrida cedula_mala; usa --carpeta.")
    return sorted(c)[-1]


def f_comunes(lg):
    f = [fila("El ms desencola el mensaje de Pub/Sub", "línea 'Message received from Pub/Sub'", base.obtenido(lg, "Message received from Pub/Sub"),
              bool(lg.buscar("Message received from Pub/Sub"))),
         fila("El recurso supera la normalización", "línea 'normalized, ready for reference resolution'", base.obtenido(lg, "MedicationRequest normalized"),
              bool(lg.buscar("MedicationRequest normalized")))]
    l = lg.buscar("Consulting prescription composition")
    f.append(fila(f"Consulta del Composition del paciente CC {DOC} (sin RDA)", f"identifierValue={DOC}", Log.msg(l)[:200] if l else "no aparece",
                  bool(l) and f"identifierValue={DOC}" in l))
    l = lg.buscar("No Composition found, continuing decoupled")
    f.append(fila("No hay Composition ni Bundle: el ms continúa en modo desacoplado", "línea 'No Composition found, continuing decoupled'",
                  Log.msg(l)[:160] if l else "no aparece", bool(l)))
    return f


def f_construido(lg, clave):
    l = lg.buscar("MedicationRequestAddressing built")
    ok = bool(l) and "mode=DECOUPLED" in l and clave in l
    return fila(f"El MedicationRequestAddressing se construye DECOUPLED con {clave} sin resolver", f"mode=DECOUPLED, unresolvedReferences incluye {clave}",
                (re.search(r"mode=\w+", l).group(0) + " · " + (re.search(r"unresolvedReferences=\[[^\]]*\]", l).group(0) if "unresolvedReferences" in l else "")) if l else "no aparece", ok)


def f_patient(lg):
    f = f_comunes(lg)
    l = lg.buscar("Subject decoupled")
    f.append(fila(f"subject queda desacoplado con el formato «#tipoDocumento-numeroDocumento»: #CC-{DOC}", f"reference=#CC-{DOC}",
                  Log.msg(l)[:200] if l else "no aparece", bool(l) and f"reference=#CC-{DOC}" in l and "Bundle not available" in l))
    f.append(f_construido(lg, "PATIENT"))
    return f


def f_practitioner(lg, doc_prescriptor):
    f = f_comunes(lg)
    l = lg.buscar("PrescriberPractitioner decoupled")
    f.append(fila("supportingInformation:PrescriberPractitioner queda desacoplado con los datos originales de SaludWeb", f"reference=#CC-{doc_prescriptor}",
                  Log.msg(l)[:200] if l else "no aparece", bool(l) and f"reference=#CC-{doc_prescriptor}" in l))
    f.append(fila("Registra en logs que la resolución del Practitioner se omitió por indisponibilidad del Bundle", "'RDA Bundle not available in memory' en el log",
                  Log.msg(l)[:200] if l else "no aparece", bool(l) and "Bundle not available" in l))
    f.append(f_construido(lg, "PRESCRIBER"))
    return f


def f_orgs(lg):
    f = f_comunes(lg)
    o, l = cb.orgs(lg)
    esperado = {"EAPB": "#EPS010", "CARE_DELIVERY_ORGANIZATION": "#0500104259", "PHARMACY": "#GFA-860007336"}
    for slice_, ref in esperado.items():
        st = o.get(slice_)
        f.append(fila(f"{slice_} queda desacoplada con el identificador original de SaludWeb", f"DECOUPLED {ref}", f"{st[0]} {st[1]}" if st else "no aparece",
                      bool(st) and st[0] == "DECOUPLED" and st[1] == ref))
    l2 = lg.buscar("bundleAvailable") or ""
    f.append(fila("El ms reporta que no hay Bundle disponible", "bundleAvailable=false", "bundleAvailable=false" if "bundleAvailable=false" in (l or "") + l2 else "no aparece",
                  "bundleAvailable=false" in (l or "") + l2))
    for slice_ in ("EAPB", "CARE_DELIVERY_ORGANIZATION", "PHARMACY"):
        pass
    f.append(f_construido(lg, "EAPB"))
    return f


def f_encounter(lg):
    f = f_comunes(lg)
    l = lg.buscar("Encounter resolution skipped")
    f.append(fila("El ms omite la resolución del Encounter y lo deja desacoplado", "'Encounter resolution skipped, RDA Bundle not available; encounter decoupled'",
                  Log.msg(l)[:200] if l else "no aparece", bool(l) and "Bundle not available" in l and "encounter decoupled" in l))
    f.append(f_construido(lg, "ENCOUNTER"))
    return f


def f_continuidad(lg):
    """Filas para TC cuyo escenario pide un Bundle existente pero incompleto: aqui solo se muestra el comportamiento sin Bundle."""
    g = lg.buscar("rejected by government: status=")
    txt = next((re.search(r'"text": "([^"]+)"', x).group(1) for x in lg.lineas if '"text": "No se encuentra' in x), "")
    n, p = lg.buscar("Notifying SaludWeb"), lg.buscar("Failed message published")
    return [fila("El flujo continúa tras la resolución: envío al Ministerio en modo DECOUPLED", "línea 'Sending MedicationRequestAddressing to government: mode=DECOUPLED'",
                 base.obtenido(lg, "Sending MedicationRequestAddressing to government"), bool(lg.buscar("Sending MedicationRequestAddressing to government: mode=DECOUPLED"))),
            fila("Resultado del envío al Ministerio (fuera del alcance de este TC)", "informativo",
                 ((Log.msg(g)[:80] + " · " + txt[:120]) if g else "aceptado"), False,
                 "El Ministerio rechazó porque el paciente de prueba no existe; es esperado con una cédula inexistente.", estado="INFO"),
            fila("Notifica a SaludWeb y publica en el tópico de fallidos sin detener el proceso", "outcome=REJECTED y publicación en rda-fhir-medication-routing-failed",
                 (Log.msg(n)[:100] if n else "no aparece") + " · " + (Log.msg(p)[:90] if p else "no aparece"), bool(n) and bool(p))]


def complemento(filas_tc, motivo):
    return filas_tc + [fila("Alcance de esta evidencia", "-", motivo, False, estado="INFO")]


def main():
    aplicar = "--aplicar" in sys.argv
    carp = sys.argv[sys.argv.index("--carpeta") + 1] if "--carpeta" in sys.argv else carpeta_por_defecto()
    lg, pub, ent = cb.cargar(carp)
    doc_presc = next(s for s in ent["supportingInformation"] if s.get("id") == "PrescriberPractitioner")["identifier"]["value"]
    pub_txt = f"Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT (paciente CC {DOC}, sin RDA en el store, sin referencias gubernamentales)."
    solo_sin_bundle = ("Con una cédula sin RDA no existe Bundle; el TC requiere un Bundle que exista pero no traiga el recurso. "
                       "Evidencia complementaria del comportamiento desacoplado; el TC sigue abierto a la espera de un paciente con ese RDA.")
    plan = [  # (tc, ht, filas, intro, estado destino)
        (1337761, "HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", f_patient(lg), pub_txt, "Cerrado"),
        (1337762, "HT 1242643 - Resolver Referencias Practitioner desde el Bundle del RDA", f_practitioner(lg, doc_presc), pub_txt, "Cerrado"),
        (1324031, "HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", f_orgs(lg), pub_txt, "Cerrado"),
        (1303660, "HT 1282949 - Resolver Referencia al Encounter desde el Bundle del RDA", f_encounter(lg), pub_txt, "Cerrado"),
        (1258882, "HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", complemento(f_patient(lg) + f_continuidad(lg), solo_sin_bundle), pub_txt, None),
        (1258885, "HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", complemento(f_orgs(lg) + f_continuidad(lg), solo_sin_bundle), pub_txt, None),
    ]
    out = os.path.join("output", "cedula_mala_20261126", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = lg.redactado()
    ruta_log = os.path.join(out, "Log_rda_medications_cedula_mala_20261126.txt")
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {os.path.abspath(out)}\n")
    for tc, ht, filas, intro, destino in plan:
        wi = ado.get_wi(tc)
        titulo, estado = wi["fields"]["System.Title"], wi["fields"]["System.State"]
        ver = cb.veredicto(filas)
        destino_ef = destino if (destino and ver == "EXITOSO") else None
        xl, js = f"Evidencia_TC_{tc}_cedula_sin_RDA.xlsx", f"TC_{tc}_cedula_sin_RDA.json"
        base.guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, f"TC_{tc}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · propuesta: {('→ ' + destino_ef) if destino_ef else 'estado sin cambio (complemento)'}")
        for x in filas:
            print(f"   {x[3]:<9} {x[0][:105]}")
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print("   (dry-run) se subirían Excel + JSON + log y el comentario\n")
            continue
        adj = []
        for ruta, nombre in ((os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), xl), (os.path.join(out, f"TC_{tc}.json"), js),
                             (ruta_log, f"Log_rda_medications_TC_{tc}_cedula_sin_RDA_20261126.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        txt = (f"Se propone el estado {destino_ef}." if destino_ef else "Comentario complementario: el estado del TC no cambia.")
        ok_c = ado.comentar(tc, cb.comentario(tc, titulo, ht, intro, filas, ver, adj, txt))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if destino_ef and ok_c and adj:
            print(f"   estado → {destino_ef}: {'OK' if ado.set_estado(tc, destino_ef) else 'ERROR'}")
        print()
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios([p[0] for p in plan]):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
