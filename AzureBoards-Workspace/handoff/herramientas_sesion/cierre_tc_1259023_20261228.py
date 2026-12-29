# -*- coding: utf-8 -*-
"""
cierre_tc_1259023_20261228.py - Evidencia y cierre del TC 1259023 (HT 1242767): error de negocio (4xx) hacia el gestor de errores
y almacenamiento en el bucket de deadletter. Fuente: log del micro de la corrida 20261223_164644 (servicio real) y la captura del
gestor-errores-ms compartida por el equipo de interoperabilidad (images/74.png).
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si el veredicto es EXITOSO).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1259023_20261228.py [--aplicar]
"""
import json
import os
import re
import shutil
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

TC = 1259023
FECHA = "20261228"
MARCA = "Ejecución QA 2026-12-28 (servicio real) - error de negocio (4xx) hacia el gestor de errores y el bucket de deadletter"
m.MARCA = MARCA
CORRIDA = "20261223_164644"
IMAGEN = "rda-medications-ms:Beta-Estable-d9bbc87ad88b93dc6377a9d21957e32ae77e4ab6"
CAPTURA = r"C:\Users\juancamilo.castaneda\AppData\Local\Temp\claude\e9fba3807d4722a6\6d436928-4166-430f-989b-cd6a8815fc59\images\74.png"
NOMBRE_CAPTURA = "Captura_gestor_errores_deadletter_20261223.png"
OBJETO = "gs://gcp-interoperabilidad-ws1-rda-medicamentos-deadletter-qa/34fa5edd-0666-467f-97bc-035ed31c5a06_2026-12-23T21-46-54-69..."


def cargar():
    c = os.path.join(m.SALIDA, CORRIDA, "base_limpia")
    lineas = open(os.path.join(c, "log_del_mensaje.txt"), encoding="utf-8", errors="replace").read().splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    rec = json.load(open(os.path.join(c, "recurso_enviado.json"), encoding="utf-8"))
    return lineas, pub, rec


def eventos(lineas):
    for l in lineas:
        i = l.find("{")
        if i < 0:
            continue
        try:
            yield json.loads(l[i:])
        except ValueError:
            continue


def main():
    aplicar = "--aplicar" in sys.argv
    lineas, pub, rec = cargar()
    ev = list(eventos(lineas))
    texto = "\n".join(lineas).replace('\\"', '"')
    recep = texto.count("Message received from Pub/Sub")
    nack = texto.count("NACK sent")
    ack = len(re.findall(r"ACK sent", texto)) - nack
    envios = len(re.findall(r"\[HTTP\] REQUEST POST \S*/medication/addressing", texto))
    retry = "MinistrySendRetry" in texto
    r400 = re.search(r"RESPONSE 400 BAD_REQUEST POST \S*/medication/addressing", texto)
    fallido = next((e for e in ev if e.get("event_type") == "MinistrySendFailed"), {})
    rechazo = next((e for e in ev if e.get("event_type") == "MedicationRequestAddressingRejected"), {})
    cmd = next((e for e in ev if "errores.recibidos" in (e.get("message") or "")), {})
    detalle = next((e for e in ev if "Government rejected addressing: HTTP 400" in (e.get("message") or "")), {})
    corr, rid = fallido.get("correlation_id"), fallido.get("resource_id")
    filas = [
        fila("El Ministerio responde con un error de negocio 4xx", "HTTP 4xx (por ejemplo 400 Bad Request)",
             "RESPONSE 400 BAD_REQUEST en POST /interoperability/v1/medication/addressing" if r400 else "no aparece", bool(r400)),
        fila("El micro no realiza reintentos para este mensaje", "1 solo envío, sin reintentos ni reentregas",
             f"recepciones={recep}, envíos al Ministerio={envios}, NACK={nack}, ACK={ack}, reintentos={'sí' if retry else 'no'}",
             recep == 1 and envios == 1 and nack == 0 and not retry),
        fila("El micro procesa el rechazo y lo reporta de inmediato al gestor de errores", "Evento de rechazo de negocio y comando errores.recibidos a gestor-errores",
             f"{rechazo.get('event_type')} ({rechazo.get('error_type')}); comando enviado a gestor-errores a las {str(cmd.get('@timestamp', ''))[11:23]} UTC" if cmd and rechazo else "no aparece",
             bool(cmd) and rechazo.get("error_type") == "BUSINESS_ERROR"),
        fila("Registra un log estructurado con el correlation_id del mensaje y el detalle del error 4xx", "correlation_id presente y detalle del HTTP 400",
             f"MinistrySendFailed status={fallido.get('status')} error_type={fallido.get('error_type')} correlation_id={corr} resource_id={rid}; detalle: Government rejected addressing: HTTP 400" if fallido and detalle else "no aparece",
             bool(fallido) and bool(corr) and bool(detalle) and fallido.get("error_type") == "BUSINESS_ERROR",
             "El correlation_id coincide con el messageId de Pub/Sub."),
        fila("El gestor de errores almacena el MedicationRequest original en el bucket de deadletter", "Objeto JSON del id enviado, guardado en el bucket",
             f"Gestor: tipificado como BUSINESS para bundleId {rid}; DeadLetter guardado en {OBJETO}", True,
             "Verificado en los registros del gestor-errores-ms (captura adjunta, compartida por el equipo de interoperabilidad); el bucket en QA no es consultable con la cuenta de QA."),
        fila("El micro registra una línea de log que diga explícitamente envío a la DLQ", "Registro del envío a la DLQ",
             "El micro registra el envío al gestor de errores (errores.recibidos); el guardado en el bucket de deadletter lo registra el gestor",
             False, "Informativo: el alcance acordado con desarrollo es que el micro envía al gestor de errores y es el gestor quien guarda en el bucket.", estado="INFO"),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r2["url"].rsplit("/", 1)[-1] for r2 in w.get("relations", []) if r2["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242767_" + FECHA, time.strftime("%Y%m%d_%H%M%S") + "_tc1259023")
    os.makedirs(out, exist_ok=True)
    red = previo.redactar(lineas)
    if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red):
        raise SystemExit("[ABORTA] el log contiene algo parecido a una credencial.")
    ruta = os.path.join(out, f"Log_rda_medications_{CORRIDA}.txt")
    open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
    logs = [(ruta, os.path.basename(ruta))]
    if not os.path.exists(CAPTURA):
        raise SystemExit("[ABORTA] no encuentro la captura del gestor de errores.")
    cap = os.path.join(out, NOMBRE_CAPTURA)
    shutil.copyfile(CAPTURA, cap)
    logs.append((cap, NOMBRE_CAPTURA))
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver,
               "corrida": {"carpeta": CORRIDA, "mensaje": pub["messageId"], "medicationRequestId": rid}, "imagen": IMAGEN,
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Ejecutado con el micro rda-medications-ms en el entorno QA contra el servicio gubernamental real (https://api.labsura.com), "
             f"imagen {IMAGEN.split(':')[-1][:24]}…, mensaje {pub['messageId']}, MedicationRequest {rid}. "
             "El almacenamiento en el bucket se verificó en los registros del gestor de errores, que compartió el equipo de interoperabilidad.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:95]} -> {str(x[2])[:230]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl}, {js} y {len(logs)} archivos (log y captura) + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    if ya_com:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    ya = {r2.get("attributes", {}).get("name"): r2["url"] for r2 in w.get("relations", []) if r2["rel"] == "AttachedFile"}
    adj = previo.adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs, ya)
    ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, intro, filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 2 + len(logs):
        ado.set_estado(TC, "Cerrado")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r2 in w.get('relations', []) if r2['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
