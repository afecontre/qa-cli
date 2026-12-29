# -*- coding: utf-8 -*-
"""
evidencia_casos_bundle.py - Evidencia formal (JSON + Excel + log) y carga en ADO del lote "casos Bundle" del 2026-11-25
(corrida de 04_casos_bundle.py: caso sin_practitioner) mas la corrida base del flujo completo.

  TC 1258891  HT 1242643  Bundle sin Practitioner               -> propone CERRAR
  TC 1258886  HT 1242641  Resolucion parcial de Organizations    -> propone CERRAR (ej.1 natural; ej.2 emulado)
  TC 1258881  HT 1242640  (ya Cerrado) comentario complementario: con el mensaje SIN subject.reference el ms la rellena
  TC 1303658  HT 1282949  (ya Cerrado) comentario complementario: con el mensaje SIN encounter el ms lo rellena
  TC 1258900  HT 1242646  Rechazo del Ministerio (400)           -> evidencia PARCIAL, el estado NO cambia

Las validaciones se calculan del log, del recurso publicado y del detalle real del RDA (verifica_bundles.py): nada es PASA sin evidencia.
El log adjunto omite las lineas con el payload completo. Por defecto DRY-RUN; con --aplicar sube adjuntos, comenta y cambia estados.

Uso:
  py handoff/herramientas_sesion/evidencia_casos_bundle.py [--aplicar] [--tc 1258891]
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
import evidencia_flujo_completo as base  # noqa: E402  (Log, fila, guardar_xlsx, COLOR, RE_SLICE)
from evidencia_flujo_completo import Log, fila, COLOR, RE_SLICE  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

MARCA = "Ejecución QA 2026-11-25 (casos Bundle)"
CARP_SP = os.path.join(RAIZ, "paquete_vicent", "Resultados", "04_casos_bundle", "20261125_173005", "sin_practitioner")
CARP_R1 = os.path.expanduser(r"~\Downloads\01_flujo_completo\20261125_152741")
BUNDLES = sorted(glob.glob(os.path.join(RAIZ, "output", "bundles_verificados", "*.json")))[-1]


def cargar(carpeta):
    l = open(os.path.join(carpeta, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    return (Log(l), json.load(open(os.path.join(carpeta, "publicacion.json"), encoding="utf-8")),
            json.load(open(os.path.join(carpeta, "recurso_enviado.json"), encoding="utf-8")))


def cargar_r1():
    """Corrida base de las 15:27 COT (messageId 23614722241916486). Si la carpeta original ya no esta, usa la evidencia ya generada de esa corrida
    (log sin el payload + metadatos), que es suficiente para el ejemplo 2 (solo usa lineas de log y el messageId)."""
    if os.path.isdir(CARP_R1) and os.path.exists(os.path.join(CARP_R1, "log_del_mensaje.txt")):
        return cargar(CARP_R1)
    d = sorted(glob.glob(os.path.join(RAIZ, "output", "flujo_completo_20261125", "*")))[-1]
    lineas = open(glob.glob(os.path.join(d, "Log_rda_medications_flujo_completo_*.txt"))[0], encoding="utf-8").read().splitlines()
    meta = json.load(open(os.path.join(d, "TC_1258881.json"), encoding="utf-8"))
    pub = {"messageId": meta["messageId"], **meta["publicacion"]}
    assert pub["messageId"] == "23614722241916486", pub["messageId"]
    return Log(lineas), pub, {}


def orgs(lg):
    l = lg.buscar("Organization references resolved")
    return {s: (st, r.strip()) for s, st, r in RE_SLICE.findall(l or "")}, l


def tipos(b):
    return ", ".join(f"{k}×{v}" if v > 1 else k for k, v in b.get("tipos", {}).items() if k in ("Composition", "Patient", "Practitioner", "Encounter", "Organization"))


def sin_consulta(lg, resolutor, rol):
    d = lg.ms_entre("Composition detail processed", resolutor)
    return fila(f"No se realiza ninguna consulta adicional a servicios gubernamentales para resolver {rol}", "sin consultas extra",
                f"{d} ms entre el detalle del Composition y esta resolución" if d is not None else "no medible", False,
                "Inferencia por tiempos: el log del ms no registra todas las llamadas HTTP.", estado="INFO")


# ------------------------------------------------------------------ filas ----
def f_1258891(sp, B):
    lg, pub, ent = sp
    si = next(s for s in ent["supportingInformation"] if s["id"] == "PrescriberPractitioner")
    doc = si["identifier"]["value"]
    bun = B[next(c for c in B if c in (lg.buscar("Composition detail processed") or ""))]
    f = base.filas_base(lg, ent, ent["subject"]["identifier"]["value"])
    f[3][4] = "El texto del TC cita al paciente 1037600201; se usó el paciente CC 1037594346 porque su RDA en QA no trae Practitioner."
    f.append(fila("Precondición: el Bundle del RDA no contiene ningún Practitioner (verificado con GET /composition/{id}/document)",
                  "Bundle sin recurso Practitioner", f"HTTP {bun['http']} · recursos: {tipos(bun)}", "SIN_PRACTITIONER" in bun["etiquetas"] and "Practitioner" not in bun.get("tipos", {})))
    l = lg.buscar("PrescriberPractitioner decoupled")
    cid = re.search(r"compositionId=([\w-]+)", lg.buscar("Composition detail processed")).group(1)
    f.append(fila("Registra una advertencia indicando que el Bundle no contiene Practitioner, con el Composition.id consultado",
                  "línea WARN con compositionId", (" ".join(l.split()[2:3]) + " · " + Log.msg(l)[:230]) if l else "no aparece",
                  bool(l) and " WARN " in l and cid in l and "does not contain a Practitioner" in l))
    lb = lg.buscar("MedicationRequestAddressing built")
    f.append(fila("Marca el MedicationRequestAddressing como desacoplado para supportingInformation:PrescriberPractitioner",
                  "PRESCRIBER en unresolvedReferences, mode=DECOUPLED",
                  re.search(r"mode=\w+.*?unresolvedReferences=\[[^\]]*\]", lb).group(0) if lb else "no aparece",
                  bool(lb) and "mode=DECOUPLED" in lb and "PRESCRIBER" in re.search(r"unresolvedReferences=\[([^\]]*)\]", lb).group(1)))
    sal = lg.salida()
    ref = next((s for s in sal.get("supportingInformation", []) if s.get("id") == "PrescriberPractitioner"), {}).get("reference")
    f.append(fila("Construye la referencia con el formato «#tipoDocumento-numeroDocumento» con los identificadores de SaludWeb",
                  f"#CC-{doc}", str(ref), ref == f"#CC-{doc}", "El recurso publicado no traía referencia gubernamental del prescriptor."))
    refs = {s: st for s, st, _ in RE_SLICE.findall(lb or "")}
    f.append(fila("El flujo continúa con las referencias que sí se resolvieron", "PATIENT, EAPB, IPS y ENCOUNTER acopladas y envío al Ministerio",
                  ", ".join(f"{k}={v}" for k, v in refs.items() if k in ("PATIENT", "EAPB", "CARE_DELIVERY_ORGANIZATION", "ENCOUNTER", "PRESCRIBER")) +
                  (" · " + Log.msg(lg.buscar("Sending MedicationRequestAddressing to government"))[:90] if lg.buscar("Sending MedicationRequestAddressing") else ""),
                  all(refs.get(k) == "COUPLED" for k in ("PATIENT", "EAPB", "CARE_DELIVERY_ORGANIZATION", "ENCOUNTER")) and bool(lg.buscar("Sending MedicationRequestAddressing"))))
    g = lg.buscar("rejected by government: status=")
    txt = next((re.search(r'"text": "([^"]+)"', x).group(1) for x in lg.lineas if '"text": "Los recursos' in x), "")
    f.append(fila("Resultado del envío al Ministerio (fuera del alcance de este TC)", "informativo",
                  (Log.msg(g)[:110] + " · " + txt[:150]) if g else "aceptado", False,
                  "El Ministerio rechazó con 400 porque el Composition del RDA llega sin 'identifier' y/o 'display' (el ms lo registra como detalle parcialmente resuelto). "
                  "No afecta la resolución del Practitioner que valida este TC.", estado="INFO"))
    return f


def f_1258886(sp, r1, B):
    lgA, pubA, entA = sp
    lgB, pubB, entB = r1
    oA, lA = orgs(lgA)
    oB, lB = orgs(lgB)
    idA = re.search(r"compositionId=([\w-]+)", lgA.buscar("Composition detail processed")).group(1)
    idB = re.search(r"compositionId=([\w-]+)", lgB.buscar("Composition detail processed")).group(1)
    bA, bB = B[idA], B[idB]
    rolesA, rolesB = [o["rol"] for o in bA["organizaciones"]], [o["rol"] for o in bB["organizaciones"]]
    f = []
    f.append(fila(f"Ej.1 — Precondición: el Bundle contiene EAPB e IPS y no contiene gestor (mensaje {pubA['messageId']}, paciente CC 1037594346)",
                  "EAPB + IPS, sin gestor farmacéutico", f"Organizations del Bundle: {rolesA} (REPS {bA['mensaje']['ips_reps']})", sorted(rolesA) == ["EAPB", "IPS"]))
    for sl, esp, ref in (("EAPB", "COUPLED", "Organization/"), ("CARE_DELIVERY_ORGANIZATION", "COUPLED", "Organization/"), ("PHARMACY", "DECOUPLED", "#GFA-860007336")):
        v = oA.get(sl)
        f.append(fila(f"Ej.1 — {sl}", f"{esp} {ref}…" if esp == "COUPLED" else f"{esp} {ref}", f"{v[0]} {v[1]}" if v else "no aparece",
                      bool(v) and v[0] == esp and v[1].startswith(ref)))
    lbA = lgA.buscar("MedicationRequestAddressing built")
    f.append(fila("Ej.1 — Marca el recurso como desacoplado y registra qué quedó sin resolver", "mode=DECOUPLED; PHARMACY en unresolvedReferences",
                  re.search(r"mode=\w+.*?unresolvedReferences=\[[^\]]*\]", lbA).group(0) if lbA else "no aparece",
                  bool(lbA) and "mode=DECOUPLED" in lbA and "PHARMACY" in lbA))
    f.append(fila(f"Ej.2 (EMULADO) — Precondición: el Bundle no trae la IPS ni el gestor del mensaje (mensaje {pubB['messageId']}, paciente CC 1037600201)",
                  "sin IPS 0500104259 ni gestor 860007336 en el Bundle",
                  f"Organizations del Bundle: {rolesB}; la IPS del Bundle es REPS {bB['mensaje']['ips_reps']}, el mensaje envió 0500104259",
                  sorted(rolesB) == ["EAPB", "IPS"] and bB["mensaje"]["ips_reps"] != "0500104259",
                  "Emulación: el criterio pide un Bundle con solo la EAPB; en QA el Bundle trae otra IPS, y el mensaje usa un código de IPS que no coincide con ella."))
    for sl, esp, ref in (("EAPB", "COUPLED", "Organization/"), ("CARE_DELIVERY_ORGANIZATION", "DECOUPLED", "#0500104259"), ("PHARMACY", "DECOUPLED", "#GFA-860007336")):
        v = oB.get(sl)
        f.append(fila(f"Ej.2 — {sl}", f"{esp} {ref}…" if esp == "COUPLED" else f"{esp} {ref}", f"{v[0]} {v[1]}" if v else "no aparece",
                      bool(v) and v[0] == esp and v[1].startswith(ref)))
    lbB = lgB.buscar("MedicationRequestAddressing built")
    f.append(fila("Ej.2 — Marca el recurso como desacoplado y registra qué quedó sin resolver", "mode=DECOUPLED; IPS y PHARMACY en unresolvedReferences",
                  re.search(r"mode=\w+.*?unresolvedReferences=\[[^\]]*\]", lbB).group(0) if lbB else "no aparece",
                  bool(lbB) and "mode=DECOUPLED" in lbB and "CARE_DELIVERY_ORGANIZATION" in lbB and "PHARMACY" in lbB))
    f.append(sin_consulta(lgA, "Organization references resolved", "las Organizations (ej.1)"))
    f.append(sin_consulta(lgB, "Organization references resolved", "las Organizations (ej.2)"))
    return f


def f_complemento_patient(sp):
    lg, pub, ent = sp
    f = [fila("El mensaje publicado NO trae subject.reference (sin referencia gubernamental)", "subject sin reference",
              f"subject.reference en el recurso publicado: {ent['subject'].get('reference')}", "reference" not in ent["subject"])]
    l = lg.buscar("Patient resolved from RDA Bundle")
    m = re.search(r"patientId=(?P<id>[\w-]+), identifier=(?P<doc>[^,]+), reference=", l or "")
    f.append(fila("El ms resuelve el Patient desde el Bundle y registra id y documento", f"identifier={ent['subject']['identifier']['value']}",
                  Log.msg(l)[:230] if l else "no aparece", bool(m) and m["doc"] == ent["subject"]["identifier"]["value"]))
    sub = lg.salida().get("subject", {}).get("reference")
    f.append(fila("El ms rellena subject.reference con la referencia acoplada", f"Patient/{m['id'] if m else '{id}'}", str(sub), bool(m) and sub == f"Patient/{m['id']}",
                  "Cierra la salvedad del comentario anterior: aquí el recurso de entrada no traía la referencia."))
    return f


def f_complemento_encounter(sp):
    lg, pub, ent = sp
    f = [fila("El mensaje publicado NO trae el campo encounter", "sin encounter", f"encounter en el recurso publicado: {ent.get('encounter')}", "encounter" not in ent)]
    l = lg.buscar("Encounter resolved from RDA Bundle")
    m = re.search(r"encounterId=(?P<id>[\w-]+), identifier=(?P<ident>[^,]+), status=(?P<st>\w+), class=(?P<cl>\w+)", l or "")
    f.append(fila("El ms resuelve el Encounter y registra id, identifier, status y class", "encounterId, identifier, status, class", Log.msg(l)[:230] if l else "no aparece", bool(m)))
    ref = lg.salida().get("encounter", {}).get("reference")
    f.append(fila("El ms rellena el campo encounter con la referencia acoplada", f"Encounter/{m['id'] if m else '{id}'}", str(ref), bool(m) and ref == f"Encounter/{m['id']}",
                  "Cierra la salvedad del comentario anterior: aquí el recurso de entrada no traía el encounter. En los Bundles de QA el Encounter tiene el mismo id que su Composition."))
    return f


def f_1258900(sp):
    lg, pub, ent = sp
    g = lg.buscar("rejected by government: status=")
    st = re.search(r"status=(\d+)", g).group(1) if g else None
    txt = next((re.search(r'"text": "([^"]+)"', x).group(1) for x in lg.lineas if '"text": "Los recursos' in x), "")
    f = [fila("El Ministerio rechaza el recurso por validación y retorna HTTP 400", "HTTP 400", f"status={st}", st == "400"),
         fila("El Ministerio entrega un OperationOutcome con la descripción del error", "OperationOutcome con texto", txt[:200] or "no aparece", bool(txt)),
         fila("El ms registra el error detallado con el OperationOutcome", "línea ERROR 'rejected by government' con operationOutcome",
              " ".join(g.split()[2:3]) + " · " + Log.msg(g)[:110] if g else "no aparece", bool(g) and " ERROR " in g and "operationOutcome" in g)]
    n = lg.buscar("Notifying SaludWeb")
    f.append(fila("Notifica a SaludWeb la falla del envío", "outcome=REJECTED", Log.msg(n)[:200] if n else "no aparece", bool(n) and "outcome=REJECTED" in n))
    f.append(fila("La notificación a SaludWeb adjunta la descripción del error", "descripción del error en la notificación",
                  "el log solo muestra outcome=REJECTED y governmentId=null; el contenido enviado no se imprime", False,
                  "Verificar con el equipo de desarrollo o del lado de SaludWeb qué recibe en la notificación.", estado="PENDIENTE"))
    p = lg.buscar("Failed message published")
    f.append(fila("El mensaje se envía a la cola de fallidos", "publicación en rda-fhir-medication-routing-failed", Log.msg(p)[:200] if p else "no aparece",
                  bool(p) and "rda-fhir-medication-routing-failed" in p))
    return f


# ------------------------------------------------------------------- main ----
def veredicto(f):
    e = [x[3] for x in f]
    return "CON HALLAZGO" if "FALLA" in e else ("PARCIAL" if "PENDIENTE" in e else "EXITOSO")


def comentario(tc, titulo, ht, intro, filas, ver, adjuntos, destino_txt):
    trs = "".join(f'<tr style="background:#{COLOR[f[3]]}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td><td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in filas)
    notas = "".join(f"<li>{html.escape(f[4])} <i>({html.escape(f[0][:60])}…)</i></li>" for f in filas if f[4])
    links = " · ".join(f'<a href="{u}">{html.escape(n)}</a>' for n, u in adjuntos) if adjuntos else "(se adjuntan al aplicar)"
    return (f"<div><b>{MARCA} - TC {tc}</b>: {html.escape(titulo)} → <b>{ver}</b></div><div>{html.escape(ht)}. {intro}</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse"><tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido (log / RDA)</th><th>Resultado</th></tr>'
            f"{trs}</table><br>" + (f"<div><b>Notas:</b></div><ul>{notas}</ul>" if notas else "") +
            f"<div>{destino_txt}</div><div>Evidencia adjunta: {links}</div>"
            "<div>Disparador: publicación en el tópico rda-fhir-medication-routing con el paquete de pruebas de QA (id, versionId y fechas nuevos). "
            "La precondición del Bundle se verificó con GET /composition/{id}/document (solo lectura). El log adjunto omite el payload FHIR completo.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    solo = int(sys.argv[sys.argv.index("--tc") + 1]) if "--tc" in sys.argv else None
    sp, r1 = cargar(CARP_SP), cargar_r1()
    B = json.load(open(BUNDLES, encoding="utf-8"))
    ints = {
        1258891: (f"Mensaje {sp[1]['messageId']} publicado {sp[1]['publicado_cot']} COT (paciente CC 1037594346, recurso sin referencias gubernamentales).", "Cerrado"),
        1258886: (f"Ej.1: mensaje {sp[1]['messageId']} ({sp[1]['publicado_cot']} COT). Ej.2: mensaje {r1[1]['messageId']} ({r1[1]['publicado_cot']} COT).", "Cerrado"),
        1258881: (f"Evidencia complementaria con el mensaje {sp[1]['messageId']} ({sp[1]['publicado_cot']} COT), publicado sin referencias gubernamentales.", None),
        1303658: (f"Evidencia complementaria con el mensaje {sp[1]['messageId']} ({sp[1]['publicado_cot']} COT), publicado sin referencias gubernamentales.", None),
        1258900: (f"Mensaje {sp[1]['messageId']} ({sp[1]['publicado_cot']} COT): el Ministerio rechazó el envío con 400.", None),
    }
    plan = [(1258891, "HT 1242643 - Resolver Referencias Practitioner desde el Bundle del RDA", f_1258891(sp, B)),
            (1258886, "HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", f_1258886(sp, r1, B)),
            (1258881, "HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", f_complemento_patient(sp)),
            (1303658, "HT 1282949 - Resolver Referencia al Encounter desde el Bundle del RDA", f_complemento_encounter(sp)),
            (1258900, "HT 1242646 - Construir y Enviar MedicationRequestAddresing desacoplado", f_1258900(sp))]
    out = os.path.join("output", "casos_bundle_20261125", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = sp[0].redactado()
    ruta_log = os.path.join(out, "Log_rda_medications_sin_practitioner_20261125.txt")
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {os.path.abspath(out)}\n")
    resumen = []
    for tc, ht, filas in plan:
        if solo and tc != solo:
            continue
        wi = ado.get_wi(tc)
        titulo, estado = wi["fields"]["System.Title"], wi["fields"]["System.State"]
        ver = veredicto(filas)
        intro, destino = ints[tc]
        destino = destino if (destino and ver == "EXITOSO") else None
        dtxt = (f"El TC pasa a «{destino}»." if destino else
                ("Comentario complementario: el estado del TC no cambia." if tc in (1258881, 1303658) else "Evidencia parcial: el estado del TC no cambia."))
        xl, js = f"Evidencia_TC_{tc}_casos_bundle.xlsx", f"TC_{tc}_casos_bundle.json"
        base.guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), tc, titulo, ht, sp[1], filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensajes": [sp[1]["messageId"]] + ([r1[1]["messageId"]] if tc == 1258886 else []),
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, f"TC_{tc}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · estado propuesto: {destino or 'sin cambio'}")
        for x in filas:
            print(f"   {x[3]:<9} {x[0][:100]}")
        resumen.append(tc)
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, {os.path.basename(ruta_log)} + comentario" + (f" + estado «{destino}»" if destino else "") + "\n")
            continue
        adj = []
        for ruta, nombre in ((os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), xl), (os.path.join(out, f"TC_{tc}.json"), js),
                             (ruta_log, f"Log_rda_medications_TC_{tc}_sin_practitioner_20261125.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, comentario(tc, titulo, ht, intro, filas, ver, adj, dtxt))
        ok_e = ado.set_estado(tc, destino) if destino else None
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}" + (f" | estado «{destino}»: {'OK' if ok_e else 'ERROR'}" if destino else "") + "\n")
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios(resumen):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
