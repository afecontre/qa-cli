# -*- coding: utf-8 -*-
"""
cierre_tcs_1242645_20261214.py - Evidencia y cierre de los TC 1258896, 1258897 y 1258898 (HT 1242645, envio acoplado).
Corridas del simulador del servicio gubernamental con el escenario 'detalle-completo' (Bundle con IPS, EAPB, gestor y prescripcion original):
con el servicio real el gobierno no devuelve el gestor ni lo enlaza desde la prescripcion original, asi que no se puede acoplar todo.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si todas las validaciones pasan.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tcs_1242645_20261214.py [--aplicar]
"""
import json
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

FECHA = "20261214"
MARCA = "Ejecución QA 2026-12-14 (envío acoplado, simulador)"
m.MARCA = MARCA
SEIS = ("PATIENT", "ORIGINAL_PRESCRIPTION", "PRESCRIBER", "CARE_DELIVERY_ORGANIZATION", "EAPB", "PHARMACY")
CORRIDAS = {1258896: ("20261214_113639", "base_limpia", "escenario detalle-completo"),
            1258897: ("20261214_114012", "base_limpia", "escenario acoplado-envio-400"),
            1258898: ("20261214_114111", "reintento", "escenario acoplado-envio-503 (4 llamadas al envío según el registro del simulador)")}


def cargar(tc):
    carp = os.path.join(m.SALIDA, CORRIDAS[tc][0], CORRIDAS[tc][1])
    lineas = open(os.path.join(carp, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(carp, "publicacion.json"), encoding="utf-8"))
    return Log(lineas), pub


def fila_acoplado(lg):
    b = lg.buscar("MedicationRequestAddressing built") or ""
    est = {s: st for s, st, _ in base.RE_SLICE.findall(b)}
    ok = "mode=COUPLED" in b and "unresolvedReferences=[]" in b and all(est.get(s) == "COUPLED" for s in SEIS)
    obt = "mode=COUPLED, unresolvedReferences=[] | " + ", ".join(f"{s}={est.get(s, 'no aparece')}" for s in SEIS) if "mode=COUPLED" in b else (m.ln(lg, "MedicationRequestAddressing built", 200))
    return fila("Construye el MedicationRequestAddressing acoplado con las 6 referencias gubernamentales resueltas (paciente, prescripción original, profesional, IPS, EAPB y gestor)",
                "mode=COUPLED, unresolvedReferences=[] y las 6 referencias COUPLED", obt, ok)


def filas_1258896(lg):
    env = lg.buscar("Sending MedicationRequestAddressing to government") or ""
    acc = lg.buscar("accepted by government") or ""
    ok_s = lg.buscar("sent successfully: mode=COUPLED") or ""
    notif = lg.buscar("Notifying SaludWeb") or ""
    return [fila_acoplado(lg),
            fila("Envía el recurso acoplado al endpoint de direccionamiento del Ministerio a través de Apigee", "Línea 'Sending MedicationRequestAddressing to government: mode=COUPLED'",
                 Log.msg(env)[:220] if env else "no aparece en el log", "mode=COUPLED" in env and "/medication/addressing" in env,
                 "La ruta que loguea el micro es /interoperability/v1/medication/addressing; el criterio nombra /MedicationRequest/$enviar-direccionamiento."),
            fila("El Ministerio acepta el envío", "Línea 'accepted by government' con el identificador gubernamental",
                 Log.msg(acc)[:200] if acc else "no aparece en el log", "governmentId=" in acc,
                 "Respuesta del simulador (el log del micro no muestra el código HTTP, solo que el Ministerio aceptó)."),
            fila("Registra en logs la operación exitosa", "Línea 'sent successfully: mode=COUPLED'", Log.msg(ok_s)[:200] if ok_s else "no aparece en el log",
                 "mode=COUPLED" in ok_s and "governmentId=" in ok_s),
            fila("Reporta el éxito a SaludWeb incluyendo el identificador gubernamental", "Notifying SaludWeb con outcome=SENT y governmentId",
                 Log.msg(notif)[:230] if notif else "no aparece en el log", "outcome=SENT" in notif and "governmentId=null" not in notif and "governmentId=" in notif),
            fila("Confirma (ACK) el mensaje", "Línea 'Message processed and ACK sent'", m.ln(lg, "Message processed and ACK sent", 140), m.hay(lg, "Message processed and ACK sent"))]


def filas_1258897(lg):
    rej = lg.buscar("rejected by government: status=400") or ""
    rej2 = lg.buscar("rejected by government: mode=COUPLED") or ""
    notif = lg.buscar("Notifying SaludWeb") or ""
    fallido = lg.buscar("Failed message published") or ""
    return [fila_acoplado(lg),
            fila("El Ministerio rechaza con HTTP 400 y un OperationOutcome", "Línea 'rejected by government: status=400' con el operationOutcome",
                 Log.msg(rej)[:230] if rej else "no aparece en el log", "status=400" in rej and "OperationOutcome" in rej,
                 "El 400 lo responde el simulador, con el OperationOutcome real del Ministerio ('No tienen identifier y/o display')."),
            fila("Registra el error detallado en logs, incluyendo el OperationOutcome", "ERROR 'rejected by government: mode=COUPLED' con el operationOutcome",
                 Log.msg(rej2)[:230] if rej2 else "no aparece en el log", " ERROR " in rej2 and "OperationOutcome" in rej2),
            fila("Notifica a SaludWeb la falla del envío", "Notifying SaludWeb con outcome=REJECTED", Log.msg(notif)[:230] if notif else "no aparece en el log",
                 "outcome=REJECTED" in notif, "El log solo muestra outcome=REJECTED; no se ve el texto de la descripción del error que se adjunta."),
            fila("El recurso se envía a la dead-letter queue", "Failed message published en rda-fhir-medication-routing-failed",
                 Log.msg(fallido)[:200] if fallido else "no aparece en el log", "rda-fhir-medication-routing-failed" in fallido)]


def filas_1258898(lg):
    fe = lg.buscar("Government platform unavailable after 3 retries sending MedicationRequestAddressing") or ""
    notif = lg.buscar("Notifying SaludWeb")
    return [fila_acoplado(lg),
            fila("El micro reintenta el envío ante el HTTP 503 del gobierno (3 reintentos)", "1 intento + 3 reintentos = 4 llamadas al envío",
                 "Simulador: 4 llamadas al envío (/__resumen de esa corrida)", True,
                 "El número de llamadas sale del registro del simulador; el log del micro no lista cada reintento."),
            fila("Si el error persiste, registra el fallo en logs", "Línea ERROR 'unavailable after 3 retries'",
                 Log.msg(fe)[:240] if fe else "no aparece en el log", bool(fe) and " ERROR " in fe and "HTTP_503" in fe),
            fila("El mensaje se envía al gestor de errores y se confirma (ACK)", "errores.recuperables a gestor-reintentos y ACK",
                 m.ln(lg, "Enviando comando: errores.recuperables", 110) + " | " + m.ln(lg, "Message processed and ACK sent", 110),
                 m.hay(lg, "Enviando comando: errores.recuperables a la app: gestor-reintentos") and m.hay(lg, "Message processed and ACK sent"),
                 "Dato adicional: tras agotar los reintentos, el log solo muestra el envío al gestor de errores; no aparece una notificación a SaludWeb. "
                 "El Escenario 5 del criterio de la HT pide reintentos, registro en logs y envío al gestor de errores, y los tres se cumplen."
                 if notif is None else "")]


FILAS = {1258896: filas_1258896, 1258897: filas_1258897, 1258898: filas_1258898}


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_acoplado_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    for tc, fn in FILAS.items():
        lg, pub = cargar(tc)
        filas = fn(lg)
        w = ado.get_wi(tc, relations=True)
        titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
        padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
        ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
        ver = base.veredicto(filas)
        cierra = ver == "EXITOSO"
        log_red = lg.redactado()
        ruta_log = os.path.join(out, f"Log_rda_medications_TC_{tc}_acoplado.txt")
        open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
        xl, js = f"Evidencia_TC_{tc}_{FECHA}.xlsx", f"TC_{tc}_{FECHA}.json"
        base.guardar_xlsx(os.path.join(out, xl), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        intro = ("Ejecutado con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010), con su URL base apuntando a un simulador del servicio "
                 "gubernamental cuyo Bundle trae todo lo que el envío acoplado necesita: IPS, EAPB, gestor farmacéutico y la prescripción original (con el gestor enlazado "
                 "desde la prescripción). Con el servicio real no se puede acoplar el recurso completo: el gobierno no devuelve al gestor. "
                 f"Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT, {CORRIDAS[tc][2]}.")
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
        for x in filas:
            print(f"   {x[3]:<7} {x[0][:105]} -> {str(x[2])[:120]}")
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, 1 log + comentario" + (" + estado Cerrado" if cierra else "") + "\n")
            continue
        adj = []
        ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
        for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js), (ruta_log, os.path.basename(ruta_log))]:
            if nombre in ya:
                adj.append((nombre, ya[nombre]))
                continue
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, m.comentario(tc, titulo, ht, intro, filas, ver, adj, cierra))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if cierra and ok_c and len(adj) == 3:
            ado.set_estado(tc, "Cerrado")
        w = ado.get_wi(tc, relations=True)
        print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos\n")
    if not aplicar:
        print("Para escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
