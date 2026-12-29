# -*- coding: utf-8 -*-
"""
cierre_tcs_1242647_20261214.py - Evidencia y cierre de los TC 1258902 y 1258903 (HT 1242647, envio desacoplado y error de negocio 4xx).
El TC 1258904 (5xx) NO se incluye: queda abierto hasta confirmar con el equipo de desarrollo que contenido recibe el gestor de errores.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si todas las validaciones pasan.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tcs_1242647_20261214.py [--aplicar]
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
MARCA = "Ejecución QA 2026-12-14 (envío desacoplado y error de negocio)"
m.MARCA = MARCA
CORRIDAS = {1258902: ("20261214_170521", "base_limpia"),
            1258903: ("20261214_165620", "base_limpia")}
INTROS = {
    1258902: ("Ejecutado con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010), con su URL base apuntando a un simulador del "
              "servicio gubernamental en el escenario base. Con el servicio real el Ministerio rechaza hoy el envío de este paciente, por lo que el camino "
              "exitoso se valida con el simulador."),
    1258903: ("Ejecutado con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010), con su URL base apuntando al servicio real "
              "(api.labsura.com). El rechazo HTTP 400 lo responde el Ministerio."),
}


def cargar(tc):
    carp = os.path.join(m.SALIDA, CORRIDAS[tc][0], CORRIDAS[tc][1])
    lineas = open(os.path.join(carp, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(carp, "publicacion.json"), encoding="utf-8"))
    return Log(lineas), pub


def fila_desacoplado(lg):
    b = lg.buscar("MedicationRequestAddressing built") or ""
    ok = "mode=DECOUPLED" in b and "unresolvedReferences=[]" not in b
    return fila("Construye el MedicationRequestAddressing desacoplado, con las referencias no resueltas marcadas",
                "Línea 'MedicationRequestAddressing built' con mode=DECOUPLED y unresolvedReferences no vacío",
                Log.msg(b)[:200] if b else "no aparece en el log", ok)


def filas_1258902(lg):
    env = lg.buscar("Sending MedicationRequestAddressing to government") or ""
    acc = lg.buscar("accepted by government") or ""
    ok_s = lg.buscar("sent successfully") or ""
    notif = lg.buscar("Notifying SaludWeb") or ""
    return [fila_desacoplado(lg),
            fila("Envía el recurso desacoplado al Ministerio a través de Apigee", "Línea 'Sending MedicationRequestAddressing to government: mode=DECOUPLED'",
                 Log.msg(env)[:200] if env else "no aparece en el log", "mode=DECOUPLED" in env),
            fila("El Ministerio acepta el envío", "Línea 'accepted by government' con el identificador gubernamental",
                 Log.msg(acc)[:200] if acc else "no aparece en el log", "governmentId=" in acc,
                 "Respuesta del simulador (el log del micro no muestra el código HTTP, solo que el Ministerio aceptó)."),
            fila("Registra en logs la operación exitosa indicando que se envió como desacoplado", "Línea 'sent successfully: mode=DECOUPLED'",
                 Log.msg(ok_s)[:220] if ok_s else "no aparece en el log", "mode=DECOUPLED" in ok_s and "governmentId=" in ok_s),
            fila("Reporta el éxito a SaludWeb incluyendo el identificador gubernamental", "Notifying SaludWeb con outcome=SENT y governmentId",
                 Log.msg(notif)[:230] if notif else "no aparece en el log", "outcome=SENT" in notif and "governmentId=null" not in notif and "governmentId=" in notif),
            fila("Confirma (ACK) el mensaje", "Línea 'Message processed and ACK sent'", m.ln(lg, "Message processed and ACK sent", 140), m.hay(lg, "Message processed and ACK sent"))]


def filas_1258903(lg):
    rej = lg.buscar("rejected by government: status=400") or ""
    rej2 = lg.buscar("rejected by government: mode=DECOUPLED") or ""
    notif = lg.buscar("Notifying SaludWeb") or ""
    fallido = lg.buscar("Failed message published") or ""
    envios = sum(1 for l in lg.lineas if "Sending MedicationRequestAddressing to government" in l)
    reint = sum(1 for l in lg.lineas if "retries" in l or "Retrying" in l)
    return [fila_desacoplado(lg),
            fila("El Ministerio rechaza con HTTP 400 y un OperationOutcome", "Línea 'rejected by government: status=400' con el operationOutcome",
                 Log.msg(rej)[:200] if rej else "no aparece en el log", "status=400" in rej and "OperationOutcome" in " ".join(lg.lineas)),
            fila("Registra el rechazo con el OperationOutcome y la trazabilidad del mensaje", "ERROR 'rejected by government: mode=DECOUPLED' con messageId",
                 Log.msg(rej2)[:200] if rej2 else "no aparece en el log", " ERROR " in rej2 and "messageId=" in rej2),
            fila("Publica el mensaje de error para SaludWeb", "Notifying SaludWeb con outcome=REJECTED", Log.msg(notif)[:230] if notif else "no aparece en el log",
                 "outcome=REJECTED" in notif, "El log solo muestra outcome=REJECTED; no se ve el contenido del mensaje que se publica en RabbitMQ."),
            fila("No ejecuta ningún reintento automático", "Un solo envío al Ministerio y ninguna línea de reintentos",
                 f"{envios} envío(s) al Ministerio, {reint} línea(s) de reintentos", envios == 1 and reint == 0),
            fila("Envía el mensaje original a la dead-letter queue (gestor de errores)", "Failed message published en rda-fhir-medication-routing-failed",
                 Log.msg(fallido)[:200] if fallido else "no aparece en el log", "rda-fhir-medication-routing-failed" in fallido),
            fila("Finaliza el procesamiento con estado de error de negocio y confirma (ACK)", "outcome=REJECTED y 'Message processed and ACK sent'",
                 m.ln(lg, "Message processed and ACK sent", 140), "outcome=REJECTED" in notif and m.hay(lg, "Message processed and ACK sent"))]


FILAS = {1258902: filas_1258902, 1258903: filas_1258903}


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242647_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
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
        ruta_log = os.path.join(out, f"Log_rda_medications_TC_{tc}.txt")
        open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
        xl, js = f"Evidencia_TC_{tc}_{FECHA}.xlsx", f"TC_{tc}_{FECHA}.json"
        base.guardar_xlsx(os.path.join(out, xl), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        intro = f"{INTROS[tc]} Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT."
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
