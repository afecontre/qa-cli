# -*- coding: utf-8 -*-
"""
cierre_tc_1258906_20261228.py - Evidencia y cierre del TC 1258906 (HT 1242648): error 5xx persistente, reintentos agotados,
reporte al gestor de errores / control de reintentos y registro de causa e intentos.
Fuente: log del micro de la corrida 20261228_115321 (servicio del Ministerio simulado con 503 persistente) y los registros de
gestor-errores-ms y gestor-reintentos-ms extraidos del cluster para el mismo id.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si el veredicto es EXITOSO).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1258906_20261228.py [--aplicar]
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
MARCA = "Ejecución QA 2026-12-28 (Ministerio simulado con 503 persistente) - reintentos agotados, reporte al gestor y registro de causa e intentos"
m.MARCA = MARCA
CORRIDA = "20261228_115321"
ID = "9fcfab03-2271-48a3-8d06-a5b4a36adbd2"
IMAGEN = "rda-medications-ms:Beta-Estable-d9bbc87ad88b93dc6377a9d21957e32ae77e4ab6"
CARPETA_GESTOR = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242648_" + FECHA)
LOG_GE = os.path.join(CARPETA_GESTOR, f"log_gestor-errores-ms_{ID}.txt")
LOG_GR = os.path.join(CARPETA_GESTOR, f"log_gestor-reintentos-ms_{ID}.txt")


def leer(ruta):
    return open(ruta, encoding="utf-8", errors="replace").read()


def main():
    aplicar = "--aplicar" in sys.argv
    c = os.path.join(m.SALIDA, CORRIDA, "base_limpia")
    lineas = leer(os.path.join(c, "log_del_mensaje.txt")).splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    texto = "\n".join(lineas).replace('\\"', '"')
    ge, gr = leer(LOG_GE), leer(LOG_GR)
    recep = texto.count("Message received from Pub/Sub")
    nack = texto.count("NACK sent")
    ack = len(re.findall(r"ACK sent", texto)) - nack
    envios = len(re.findall(r"\[HTTP\] REQUEST POST \S*/medication/addressing", texto))
    codigos = re.findall(r"attempt=(\d), maxRetries=3, httpStatus=(\d+)", texto)
    n503 = [a for a, s in codigos if s == "503"]
    agot = re.search(r"Government retries exhausted, reporting to error manager: [^\"]*?reason=(HTTP_\d+); attempts=(\d+)", texto)
    saludweb = len(re.findall(r"SaludWeb publication confirmed|Notifying SaludWeb", texto))
    tec = "Procesando error recuperable TECHNICAL" in ge
    creado = re.search(r"Creando nuevo ErrorRetryControl .* con status: (\w+) y retry_count: (\d+)", ge)
    guardados = re.findall(r"Saved/Updated ErrorRetryControl: .*?status=(\w+), retryCount=(\d+)", gr)
    st404 = gr.count("Error procesando retry")
    filas = [
        fila("El Ministerio responde con un error de infraestructura 5xx de forma persistente", "HTTP 5xx en todos los envíos",
             f"HTTP 503 en los intentos {', '.join(n503)} ({envios} envíos a /medication/addressing)", len(n503) == 4 and envios == 4),
        fila("Se consumen todos los reintentos configurados", "1 envío original + 3 reintentos (maxRetries=3)",
             f"attempts={agot.group(2) if agot else 'n/d'} (1 original + 3 reintentos)", bool(agot) and agot.group(2) == "4"),
        fila("Tras el último intento fallido se reporta al gestor de errores y el log registra la causa y el número de intentos",
             "Línea de log con causa y número de intentos + comando errores.recibidos",
             f"Government retries exhausted, reporting to error manager: reason={agot.group(1)}; attempts={agot.group(2)}" if agot else "no aparece",
             bool(agot) and "errores.recibidos" in texto),
        fila("El micro no vuelve a intentar el envío al Ministerio", "Un solo mensaje recibido, 4 envíos en total, sin NACK ni reentregas",
             f"recepciones={recep}, envíos={envios}, NACK={nack}, ACK={ack}", recep == 1 and envios == 4 and nack == 0),
        fila("No se envía una notificación de error a SaludWeb por RabbitMQ", "Ninguna publicación a SaludWeb en el log",
             f"publicaciones a SaludWeb: {saludweb}", saludweb == 0),
        fila("El gestor de errores recibe el error y lo registra en el control de reintentos", "Error tipificado TECHNICAL, registro PENDING con retry_count 0",
             f"TECHNICAL para MedicationRequest {ID}; registro creado con status={creado.group(1)} y retry_count={creado.group(2)}" if creado and tec else "no aparece",
             bool(creado) and tec and creado.group(1) == "PENDING"),
        fila("El gestor de reintentos toma el registro pendiente en cada pasada", "Pasadas sobre el registro, con contador creciente",
             "retry_count por pasada: " + " → ".join(f"{s}/{n}" for s, n in guardados) + f"; el store respondió 404 en {st404} pasadas",
             False, "Informativo: el recurso se publicó directo al Pub/Sub y no existe en el store intermedio, por eso cada pasada obtiene 404 y el registro termina en FAILED al llegar a 3. "
                    "El ciclo con un recurso presente en el store se validó aparte con un recurso compartido por el equipo de interoperabilidad.", estado="INFO"),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r2["url"].rsplit("/", 1)[-1] for r2 in w.get("relations", []) if r2["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(CARPETA_GESTOR, time.strftime("%Y%m%d_%H%M%S") + "_tc1258906")
    os.makedirs(out, exist_ok=True)
    red = previo.redactar(lineas)
    if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red + (ge + gr).splitlines()):
        raise SystemExit("[ABORTA] algún log contiene algo parecido a una credencial.")
    ruta = os.path.join(out, f"Log_rda_medications_{CORRIDA}.txt")
    open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
    logs = [(ruta, os.path.basename(ruta)),
            (LOG_GE, f"Log_gestor_errores_{FECHA}.txt"), (LOG_GR, f"Log_gestor_reintentos_{FECHA}.txt")]
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver,
               "corrida": {"carpeta": CORRIDA, "mensaje": pub["messageId"], "medicationRequestId": ID}, "imagen": IMAGEN,
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Ejecutado con el micro rda-medications-ms en el entorno QA, con el servicio del Ministerio simulado y configurado para responder 503 de forma persistente, "
             f"imagen {IMAGEN.split(':')[-1][:24]}…, mensaje {pub['messageId']}, MedicationRequest {ID}. "
             "Se adjuntan también los registros de gestor-errores-ms y gestor-reintentos-ms para el mismo id. "
             "Alcance: la causa y los intentos quedan en el log del micro y el error pasa al gestor, que lo registra en el control de reintentos.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:95]} -> {str(x[2])[:230]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl}, {js} y {len(logs)} logs + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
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
