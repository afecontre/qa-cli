# -*- coding: utf-8 -*-
"""
complemento_tc_1258906_20261228.py - Complemento de evidencia del TC 1258906 (HT 1242648), que ya esta Cerrado: ciclo completo del
reintento con un recurso presente en el store. El primer envio agota los reintentos del micro (4 x 503), el gestor de errores deja el
registro en PENDING, el gestor de reintentos (disparado con la API de reintentos) encuentra el recurso en el store, lo republica y
el micro lo reprocesa con exito (201); el registro queda en SENT.
Fuente: log del micro de la corrida 20261228_165726 (caso recurso_store, simulador con envio-503-4-luego-ok) y los registros de
gestor-errores-ms, gestor-reintentos-ms y del micro (reproceso) extraidos del cluster.
NO cambia el estado del TC. Por defecto es DRY-RUN. Con --aplicar sube adjuntos y comenta.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\complemento_tc_1258906_20261228.py [--aplicar]
"""
import json
import os
import re
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import fila  # noqa: E402
import cierre_tc_1346386_bug_1355764_20261216 as previo  # noqa: E402  (reutiliza redactar y adjuntar)
from qa_core import ADO, Config  # noqa: E402

TC = 1258906
FECHA = "20261228"
MARCA = "Complemento de evidencia QA 2026-12-28 - ciclo completo del reintento con un recurso presente en el store (registro SENT)"
m.MARCA = MARCA
CORRIDA = "20261228_165726"
ID = "594c3c72-a776-4fa0-97e2-b7d2bae7ca4e"
IMAGEN = "rda-medications-ms:Beta-Estable-d9bbc87ad88b93dc6377a9d21957e32ae77e4ab6"
CARPETA = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242648_" + FECHA)
LOG_GE = os.path.join(CARPETA, f"ciclo_SENT_gestor-errores-ms_{ID}.txt")
LOG_GR = os.path.join(CARPETA, f"ciclo_SENT_gestor-reintentos-ms_{ID}.txt")
LOG_REPROCESO = os.path.join(CARPETA, f"ciclo_SENT_micro_reproceso_{ID[:8]}.txt")


def leer(ruta):
    return open(ruta, encoding="utf-8", errors="replace").read()


def main():
    aplicar = "--aplicar" in sys.argv
    c = os.path.join(m.SALIDA, CORRIDA, "recurso_store")
    lineas = leer(os.path.join(c, "log_del_mensaje.txt")).splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    rec = json.load(open(os.path.join(c, "recurso_enviado.json"), encoding="utf-8"))
    if rec.get("id") != ID:
        raise SystemExit(f"[ABORTA] la corrida {CORRIDA} no publico el recurso {ID}.")
    texto = "\n".join(lineas).replace('\\"', '"')
    ge, gr = leer(LOG_GE), leer(LOG_GR)
    rp = leer(LOG_REPROCESO).replace('\\"', '"')
    recep = texto.count("Message received from Pub/Sub")
    nack = texto.count("NACK sent")
    envios1 = len(re.findall(r"\[HTTP\] REQUEST POST \S*/medication/addressing", texto))
    n503 = [a for a, s in re.findall(r"attempt=(\d), maxRetries=3, httpStatus=(\d+)", texto) if s == "503"]
    agot = re.search(r"Government retries exhausted, reporting to error manager: [^\"]*?reason=(HTTP_\d+); attempts=(\d+)", texto)
    ge_enc = re.search(r"Registro encontrado con status: (\w+)", ge)
    ge_pend = re.findall(r"Saved/Updated ErrorRetryControl: .*?status=(\w+), retryCount=(\d+)", ge)
    gr_enc = "encontrado para UUID" in gr
    gr_pub = "publicado exitosamente" in gr
    gr_sent = re.findall(r"Saved/Updated ErrorRetryControl: .*?status=(\w+), retryCount=(\d+)", gr)
    ok201 = re.search(r"attempt=1, maxRetries=3, httpStatus=201, result=SUCCESS", rp)
    acept = "accepted by government" in rp
    sw = re.search(r"SaludWeb publication confirmed: .*?status=(\w+)", rp)
    sub = re.search(r"Retry message processed: subscription=([\w-]+)", rp)
    gid = re.search(r"governmentId=([0-9a-f-]{36})", rp)
    filas = [
        fila("El primer procesamiento agota los reintentos del micro con un 5xx", "1 original + 3 reintentos, todos con HTTP 5xx",
             f"HTTP 503 en los intentos {', '.join(n503)} ({envios1} envíos); reason={agot.group(1)}; attempts={agot.group(2)}" if agot else "no aparece",
             len(n503) == 4 and envios1 == 4 and bool(agot) and agot.group(2) == "4"),
        fila("El micro no reentrega el mensaje original", "1 recepción, sin NACK", f"recepciones={recep}, NACK={nack}", recep == 1 and nack == 0),
        fila("El gestor de errores registra el error y deja el registro pendiente de reintento", "Tipificado TECHNICAL; registro SENT pasa a PENDING",
             f"registro encontrado con status {ge_enc.group(1) if ge_enc else 'n/d'}; queda {ge_pend[-1][0]}/{ge_pend[-1][1]}" if ge_pend else "no aparece",
             bool(ge_enc) and ge_enc.group(1) == "SENT" and bool(ge_pend) and ge_pend[-1][0] == "PENDING" and "TECHNICAL" in ge),
        fila("El gestor de reintentos encuentra el recurso en el store y lo republica", "Recurso encontrado en el store y publicado en el tópico de reintentos",
             "recurso encontrado en el store: " + ("sí" if gr_enc else "no") + "; publicado exitosamente: " + ("sí" if gr_pub else "no"), gr_enc and gr_pub),
        fila("El registro de control de reintentos queda en SENT", "status SENT con el contador incrementado",
             f"{gr_sent[-1][0]} con retryCount={gr_sent[-1][1]}" if gr_sent else "no aparece", bool(gr_sent) and gr_sent[-1][0] == "SENT"),
        fila("El micro reprocesa el mensaje republicado y el Ministerio lo acepta", "HTTP 201 y mensaje de reintento procesado",
             f"HTTP 201 en el primer intento; aceptado por el Ministerio; suscripción {sub.group(1)}; governmentId={gid.group(1)}" if ok201 and acept and sub and gid else "no aparece",
             bool(ok201) and acept and bool(sub)),
        fila("Se notifica el resultado a SaludWeb", "Publicación a SaludWeb con SUCCESS", f"SaludWeb status={sw.group(1)}" if sw else "no aparece",
             bool(sw) and sw.group(1) == "SUCCESS"),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r2["url"].rsplit("/", 1)[-1] for r2 in w.get("relations", []) if r2["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    out = os.path.join(CARPETA, time.strftime("%Y%m%d_%H%M%S") + "_tc1258906_ciclo_SENT")
    os.makedirs(out, exist_ok=True)
    red = previo.redactar(lineas)
    red_rp = previo.redactar(leer(LOG_REPROCESO).splitlines())
    if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red + red_rp + (ge + gr).splitlines()):
        raise SystemExit("[ABORTA] algún log contiene algo parecido a una credencial.")
    r1 = os.path.join(out, f"Log_rda_medications_primer_envio_{CORRIDA}.txt")
    r2 = os.path.join(out, f"Log_rda_medications_reproceso_{FECHA}.txt")
    open(r1, "w", encoding="utf-8").write("\n".join(red) + "\n")
    open(r2, "w", encoding="utf-8").write("\n".join(red_rp) + "\n")
    logs = [(r1, os.path.basename(r1)), (r2, os.path.basename(r2)),
            (LOG_GE, f"Log_gestor_errores_ciclo_SENT_{FECHA}.txt"), (LOG_GR, f"Log_gestor_reintentos_ciclo_SENT_{FECHA}.txt")]
    xl, js = f"Evidencia_TC_{TC}_ciclo_SENT_{FECHA}.xlsx", f"TC_{TC}_ciclo_SENT_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver,
               "corrida": {"carpeta": CORRIDA, "mensaje": pub["messageId"], "medicationRequestId": ID}, "imagen": IMAGEN,
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Complementa la evidencia ya cargada. Ejecutado con el micro rda-medications-ms en el entorno QA, con el servicio del Ministerio simulado "
             "(falla 4 veces con 503 y la 5.ª responde bien), con un recurso que sí existe en el store intermedio "
             f"(MedicationRequest {ID}). Imagen {IMAGEN.split(':')[-1][:24]}…, mensaje {pub['messageId']}. "
             "El gestor de reintentos se disparó con la API de reintentos, sin esperar la pasada programada.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto del complemento: {ver} (el estado del TC no se toca)")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:95]} -> {str(x[2])[:230]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl}, {js} y {len(logs)} logs + comentario, sin cambiar el estado\nPara escribir en ADO: agregar --aplicar.")
        return
    if ya_com:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    ya = {r3.get("attributes", {}).get("name"): r3["url"] for r3 in w.get("relations", []) if r3["rel"] == "AttachedFile"}
    adj = previo.adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs, ya)
    cuerpo = m.comentario(TC, titulo, ht, intro, filas, ver, adj, True).replace(
        "TC pasa a «Cerrado».", "El TC ya estaba «Cerrado»; este comentario complementa la evidencia y no cambia su estado.")
    ok_c = ado.comentar(TC, cuerpo)
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r3 in w.get('relations', []) if r3['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
