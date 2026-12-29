# -*- coding: utf-8 -*-
"""
evidencia_base_limpia.py - Evidencia de las corridas del 2026-11-27 de 04_casos_bundle.py:
  base_limpia  (paciente 1037600201, mensaje como lo manda SaludWeb: cero 'reference')  -> complemento en TC 1258886, 1258881, 1258890, 1303658
  cedula_ceros (documento 000000, el Ministerio responde 400)                            -> evidencia PARCIAL en TC 1258900 (estado sin cambio)
Ademas publica en cada HT un comentario con los TC que no se pueden ejecutar hasta tener datos de prueba (ver HTS_BLOQUEO).
No cambia estados. Por defecto DRY-RUN; con --aplicar escribe. Uso:
  py handoff/herramientas_sesion/evidencia_base_limpia.py [--aplicar]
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

MARCA = "Ejecución QA 2026-11-27 (mensaje sin referencias y documento inválido)"
cb.MARCA = MARCA
MARCA_HT = "Estado de pruebas QA 2026-11-27: casos que dependen de datos de prueba"

# (ht, nombre, [(tc, nombre del TC, dato que se necesita)])
HTS_BLOQUEO = [
    (1242640, "HT - Resolver Referencias Patient desde el Bundle del RDA",
     [(1258882, "Bundle sin recurso Patient: referencia desacoplada y continuidad del flujo", "un paciente cuyo RDA exista pero no traiga el recurso Patient"),
      (1258883, "Patient con campos obligatorios incompletos", "un paciente cuyo RDA traiga el Patient con algún campo obligatorio vacío"),
      (1337760, "Consistencia entre el Patient del Bundle y el paciente del MedicationRequestAddressing de SaludWeb (escenario «no coinciden»)",
       "un RDA cuyo Patient.identifier sea distinto del documento del mensaje (TEST123456)")]),
    (1242641, "HT - Resolver Referencias Organization desde el Bundle del RDA",
     [(1258884, "Resolución exitosa de las tres Organizations (EAPB, IPS Prestadora y Gestor Farmacéutico) desde el Bundle del RDA",
       "un paciente cuyo RDA traiga las tres Organizations (EAPB, IPS y gestor), con el REPS de la IPS y el NIT del gestor"),
      (1258885, "Ninguna Organization en el Bundle: referencias desacopladas y continuidad del flujo", "un paciente cuyo RDA exista pero no traiga ninguna Organization"),
      (1324030, "Organization encontrada con campos obligatorios incompletos", "un paciente cuyo RDA traiga una Organization con algún campo obligatorio vacío")]),
    (1242643, "HT - Resolver Referencias Practitioner desde el Bundle del RDA",
     [(1258892, "Practitioner con campos obligatorios incompletos", "un paciente cuyo RDA traiga el Practitioner con algún campo obligatorio vacío")]),
    (1282949, "* HT - Resolver Referencia al Encounter desde el Bundle del RDA",
     [(1303659, "Bundle sin recurso Encounter", "un paciente cuyo RDA exista pero no traiga el recurso Encounter")]),
    (1242646, "HT - Construir y Enviar MedicationRequestAddresing desacoplado",
     [(1258901, "Falla transitoria del Ministerio (reintentos)", "simular una falla transitoria (por ejemplo un 500) del Ministerio, con un cambio controlado en el despliegue de QA"),
      (1258900, "Registrar y notificar el rechazo del Ministerio por errores de validación al enviar un desacoplado",
       "confirmar qué contenido recibe SaludWeb en la notificación del rechazo (el log solo muestra outcome=REJECTED)")]),
]


def carpeta(caso):
    c = sorted(glob.glob(os.path.join(RAIZ, "paquete_vicent", "Resultados", "**", "04_casos_bundle", "20261127_*", caso), recursive=True))
    if not c:
        raise SystemExit(f"No encuentro la corrida {caso} del 2026-11-27.")
    return c[-1]


def f_orgs_limpia(lg, ent):
    o, _ = cb.orgs(lg)
    req = ent["requester"].get("reference")
    f = [fila("El mensaje publicado NO trae referencias en las Organizations (requester, IPS, performer)", "sin 'reference'",
              f"requester.reference={req}", req is None)]
    st = o.get("EAPB")
    f.append(fila("EAPB: el ms la resuelve desde el Bundle («Organization/{id}») aunque el mensaje no traía la referencia", "COUPLED Organization/{id}",
                  f"{st[0]} {st[1]}" if st else "no aparece", bool(st) and st[0] == "COUPLED" and st[1].startswith("Organization/")))
    for sl, ref in (("CARE_DELIVERY_ORGANIZATION", "#0500104259"), ("PHARMACY", "#GFA-860007336")):
        s = o.get(sl)
        f.append(fila(f"{sl}: no está en el Bundle de este paciente, queda desacoplada con el identificador de SaludWeb", f"DECOUPLED {ref}",
                      f"{s[0]} {s[1]}" if s else "no aparece", bool(s) and s[0] == "DECOUPLED" and s[1] == ref))
    return f


def f_practitioner_limpia(sp):
    lg, pub, ent = sp
    si = next(s for s in ent["supportingInformation"] if s.get("id") == "PrescriberPractitioner")
    return [fila("El mensaje publicado NO trae la referencia del prescriptor", "sin 'reference'", f"reference={si.get('reference')}", "reference" not in si)] \
        + base.tc_practitioner(lg, ent, pub)


def f_1258900(lg):
    g = lg.buscar("rejected by government: status=")
    st = re.search(r"status=(\d+)", g).group(1) if g else None
    txt = next((re.search(r'"text": "([^"]+)"', x).group(1) for x in lg.lineas if '"text": "' in x and "documento" in x), "")
    cod = next((re.search(r'"code": "(MPI-\d+)"', x).group(1) for x in lg.lineas if '"code": "MPI-' in x), "")
    f = [fila("El Ministerio rechaza el recurso por validación y retorna HTTP 400", "HTTP 400", f"status={st}", st == "400"),
         fila("El Ministerio entrega un OperationOutcome con la descripción del error", "OperationOutcome con texto", (cod + " · " + txt)[:230] or "no aparece", bool(txt)),
         fila("El ms registra el error detallado con el OperationOutcome", "línea ERROR 'rejected by government' con operationOutcome",
              Log.msg(g)[:110] if g else "no aparece", bool(g) and " ERROR " in g and "operationOutcome" in g)]
    n = lg.buscar("Notifying SaludWeb")
    f.append(fila("Notifica a SaludWeb la falla del envío", "outcome=REJECTED", Log.msg(n)[:200] if n else "no aparece", bool(n) and "outcome=REJECTED" in n))
    f.append(fila("La notificación a SaludWeb adjunta la descripción del error", "descripción del error en la notificación",
                  "el log solo muestra outcome=REJECTED y governmentId=null; el contenido enviado no se imprime", False,
                  "Pendiente de confirmar con el equipo de desarrollo o del lado de SaludWeb qué recibe en la notificación.", estado="PENDIENTE"))
    p = lg.buscar("Failed message published")
    f.append(fila("El mensaje se envía a la cola de fallidos", "publicación en rda-fhir-medication-routing-failed", Log.msg(p)[:200] if p else "no aparece",
                  bool(p) and "rda-fhir-medication-routing-failed" in p))
    return f


def comentario_ht(ht, nombre, items):
    li = "".join(f"<li><b>TC {tc}</b> - {html.escape(n)}: requiere {html.escape(dato)}.</li>" for tc, n, dato in items)
    return (f"<div><b>{MARCA_HT}</b></div><div>HT {ht} - {html.escape(nombre)}.</div><br>"
            "<div>Los casos que ya se pueden provocar en QA (RDA existente, paciente sin RDA y rechazo del Ministerio) están ejecutados y con evidencia. "
            "Los siguientes no se pueden ejecutar todavía: dependen de datos de prueba que QA no puede generar, porque el RDA vive en el store del Ministerio "
            "y el mensaje que publicamos solo identifica al paciente.</div>"
            f"<ul>{li}</ul>"
            "<div>Hasta que el equipo de desarrollo y SaludWeb entreguen esos datos (o un mock equivalente) estos casos no se pueden cerrar y, con ellos, tampoco la HT. "
            "Se retoma la ejecución en cuanto lleguen los datos.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    sp_b, sp_c = cb.cargar(carpeta("base_limpia")), cb.cargar(carpeta("cedula_ceros"))
    lg_b, pub_b, ent_b = sp_b
    lg_c, pub_c, ent_c = sp_c
    pub_txt_b = f"Mensaje {pub_b['messageId']} publicado {pub_b['publicado_cot']} COT (paciente CC 1037600201, mensaje como lo manda SaludWeb: sin ninguna 'reference')."
    pub_txt_c = f"Mensaje {pub_c['messageId']} publicado {pub_c['publicado_cot']} COT (documento 000000 para provocar el rechazo del Ministerio)."
    plan = [
        (1258886, "HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", f_orgs_limpia(lg_b, ent_b), pub_txt_b + " Confirma que la EAPB la resuelve el ms.", sp_b, "base_limpia"),
        (1258881, "HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", cb.f_complemento_patient(sp_b), "Evidencia complementaria. " + pub_txt_b, sp_b, "base_limpia"),
        (1258890, "HT 1242643 - Resolver Referencias Practitioner desde el Bundle del RDA", f_practitioner_limpia(sp_b), "Evidencia complementaria. " + pub_txt_b, sp_b, "base_limpia"),
        (1303658, "HT 1282949 - Resolver Referencia al Encounter desde el Bundle del RDA", cb.f_complemento_encounter(sp_b), "Evidencia complementaria. " + pub_txt_b, sp_b, "base_limpia"),
        (1258900, "HT 1242646 - Construir y Enviar MedicationRequestAddresing desacoplado", f_1258900(lg_c), pub_txt_c, sp_c, "cedula_ceros"),
    ]
    out = os.path.join("output", "base_limpia_20261127", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    logs = {}
    for k, lg in (("base_limpia", lg_b), ("cedula_ceros", lg_c)):
        logs[k] = os.path.join(out, f"Log_rda_medications_{k}_20261127.txt")
        open(logs[k], "w", encoding="utf-8").write("\n".join(lg.redactado()) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {os.path.abspath(out)}\n")
    for tc, ht, filas, intro, sp, caso in plan:
        wi = ado.get_wi(tc)
        titulo, estado = wi["fields"]["System.Title"], wi["fields"]["System.State"]
        ver = cb.veredicto(filas)
        sfx = f"{caso}_20261127"
        xl, js = f"Evidencia_TC_{tc}_{caso}.xlsx", f"TC_{tc}_{caso}.json"
        base.guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), tc, titulo, ht, sp[1], filas, sp[0].redactado(), ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": sp[1]["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, f"TC_{tc}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · estado: sin cambio")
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
                             (logs[caso], f"Log_rda_medications_TC_{tc}_{sfx}.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, cb.comentario(tc, titulo, ht, intro, filas, ver, adj, "Comentario complementario: el estado del TC no cambia."))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}\n")
    print("Comentarios por HT (casos que dependen de datos de prueba):")
    for ht, nombre, items in HTS_BLOQUEO:
        previos = ado._req("GET", ado._wit(f"workItems/{ht}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        print(f"   HT {ht} {nombre}: {len(items)} TC" + (" · OMITIDO (ya comentada)" if MARCA_HT in previos else ""))
        if aplicar and MARCA_HT not in previos:
            print(f"      comentario: {'OK' if ado.comentar(ht, comentario_ht(ht, nombre, items)) else 'NO PUBLICADO'}")
    if aplicar:
        print("\nVerificación en ADO:")
        for w in ado.get_varios([p[0] for p in plan]):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("\nPara escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
