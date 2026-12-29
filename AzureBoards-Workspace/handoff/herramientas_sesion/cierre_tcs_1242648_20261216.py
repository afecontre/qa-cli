# -*- coding: utf-8 -*-
"""
cierre_tcs_1242648_20261216.py - Evidencia y cierre de los TC 1258905 (reintento exitoso tras 5xx, Escenario 1) y
1361188 (reintento por timeout, Escenario 2) de la HT 1242648 (Implementar reenvio de datos para errores 5xx).
Fuente: el log del micro (build nuevo) de las corridas del 2026-12-16 contra el simulador del servicio gubernamental.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si todas las validaciones PASAN).
Los TC 1258907 y 1258906 no se tocan.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tcs_1242648_20261216.py [--aplicar]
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

FECHA = "20261216"
MARCA = "Ejecución QA 2026-12-16 (reintentos ante errores de infraestructura, build nuevo)"
m.MARCA = MARCA
RUNS = {
    1258905: ("20261216_145403", "Simulador: el envío responde 503 dos veces y la 3.ª bien"),
    1361188: ("20261216_145603", "Simulador: el envío no responde (timeout)"),
}


def cargar(tc):
    c = os.path.join(m.SALIDA, RUNS[tc][0], "base_limpia")
    lineas = open(os.path.join(c, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    return lineas, pub


def n(lineas, patron):
    return sum(1 for x in lineas if re.search(patron, x))


def waits(lineas):
    return [int(w) for x in lineas for w in re.findall(r"Addressing retry:.*?waitMs=(\d+)", x)]


def primer_ciclo(lineas):
    """Lineas hasta el primer NACK (un mensaje reentregado repite el ciclo; la validacion es del primer ciclo)."""
    for i, x in enumerate(lineas):
        if "NACK sent" in x:
            return lineas[:i + 1]
    return lineas


def filas_1258905(L):
    esp = waits(L)
    return [
        fila("El 5xx del Ministerio se identifica y activa el proceso de reintentos", "Se reintenta automáticamente el envío",
             f"{n(L, 'Addressing retry:.*httpStatus=503')} reintentos por httpStatus=503; {n(L, 'MinistrySendRetry.*RETRYING')} eventos MinistrySendRetry con status=RETRYING",
             n(L, r"Addressing retry:.*httpStatus=503") == 2 and n(L, r"MinistrySendRetry.*RETRYING") == 2,
             "El log no usa la palabra «transitorio»; el tratamiento como error transitorio se ve en status=RETRYING y en el reintento automático."),
        fila("Se registra la trazabilidad de cada intento realizado", "Una línea por intento, con maxRetries",
             f"{n(L, 'Addressing attempt: .*result=STARTED')} intentos registrados (attempt=1, 2 y 3, maxRetries=3)",
             n(L, r"Addressing attempt: .*attempt=1,") == 1 and n(L, r"Addressing attempt: .*attempt=2,") == 1 and n(L, r"Addressing attempt: .*attempt=3,") == 1),
        fila("Se respetan los tiempos de espera configurados entre intentos", "waitMs creciente con el factor configurado",
             f"waitMs = {esp}", esp == [500, 1000],
             "Coincide con INITIAL_RETRY_DELAY_MS=500 y RETRY_BACKOFF_FACTOR=2 del Deployment."),
        fila("Si un reintento tiene éxito, el procesamiento continúa normalmente", "El envío se acepta y el procesamiento termina",
             f"RESPONSE 201 CREATED: {'sí' if n(L, 'RESPONSE 201 CREATED') else 'no'}; accepted by government: {n(L, 'accepted by government')}; "
             f"ProcessingFinished: {n(L, 'MedicationRequestAddressingProcessingFinished')}",
             n(L, "RESPONSE 201 CREATED") > 0 and n(L, "accepted by government") == 1 and n(L, "MedicationRequestAddressingProcessingFinished") == 1),
        fila("No se notifica el error a SaludWeb mediante RabbitMQ", "Cero notificaciones por los 5xx",
             f"Notifying SaludWeb: {n(L, 'Notifying SaludWeb')}; Failed message published: {n(L, 'Failed message published')}",
             n(L, "Notifying SaludWeb") == 0 and n(L, "Failed message published") == 0),
        fila("El mensaje se procesa una sola vez", "Una recepción, un ACK, ningún NACK",
             f"recepciones {n(L, 'Message received from Pub/Sub')}, ACK {n(L, 'ACK sent')}, NACK {n(L, 'NACK sent')}",
             n(L, "Message received from Pub/Sub") == 1 and n(L, "ACK sent") == 1 and n(L, "NACK sent") == 0),
    ]


def filas_1361188(C):
    esp = waits(C)
    return [
        fila("El timeout se trata como un error de infraestructura", "El evento se clasifica como falla de infraestructura (timeout)",
             f"errorType=TimeoutException en {n(C, 'errorType=TimeoutException')} líneas; {n(C, 'cause=TIMEOUT')} con cause=TIMEOUT",
             n(C, "errorType=TimeoutException") >= 4 and n(C, "cause=TIMEOUT") >= 1),
        fila("Se ejecuta la política de reintentos configurada", "El intento inicial y los reintentos configurados (maxRetries=3)",
             f"{n(C, 'Addressing attempt: .*result=STARTED')} intentos (1 inicial + 3 reintentos); waitMs = {esp}",
             n(C, r"Addressing attempt: .*result=STARTED") == 4 and esp == [500, 1000, 2000],
             "Cada intento terminó por timeout a los 10 s; las esperas siguen el factor 2 configurado."),
        fila("Cada intento queda registrado con su resultado", "Una línea de intento y una de resultado por intento",
             f"{n(C, 'Addressing result: .*result=FAILED')} resultados FAILED con httpStatus=0",
             n(C, r"Addressing result: .*httpStatus=0.*result=FAILED") == 4),
        fila("Al agotar los intentos queda registrada la causa y el número de intentos", "causa y attempts en el log",
             "Addressing stopped: attempts=4, maxRetries=3, cause=TIMEOUT, result=EXHAUSTED" if n(C, "Addressing stopped: .*attempts=4.*cause=TIMEOUT.*EXHAUSTED") else "no encontrado",
             n(C, "Addressing stopped: .*attempts=4.*cause=TIMEOUT.*EXHAUSTED") == 1),
        fila("No se notifica el error a SaludWeb mediante RabbitMQ", "Cero notificaciones por el timeout",
             f"Notifying SaludWeb: {n(C, 'Notifying SaludWeb')}", n(C, "Notifying SaludWeb") == 0,
             "Se verificó en el log completo de la corrida, no solo en el primer ciclo."),
    ]


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242648_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}")
    for tc in (1258905, 1361188):
        lineas, pub = cargar(tc)
        if tc == 1258905:
            filas, cuerpo_log = filas_1258905(lineas), lineas
        else:
            ciclo = primer_ciclo(lineas)
            # la validacion de este TC termina cuando se agotan los reintentos; lo posterior es del envio al gestor (TC 1258906)
            fin = next(i for i, x in enumerate(ciclo) if "Government retries exhausted, reporting to error manager" in x)
            filas, cuerpo_log = filas_1361188(ciclo[:fin + 1] if False else ciclo), ciclo[:fin + 1]
            # el conteo de notificaciones se hace sobre el log completo
            filas[-1] = fila("No se notifica el error a SaludWeb mediante RabbitMQ", "Cero notificaciones por el timeout",
                             f"Notifying SaludWeb: {n(lineas, 'Notifying SaludWeb')}", n(lineas, "Notifying SaludWeb") == 0,
                             "Se verificó en el log completo de la corrida.")
        w = ado.get_wi(tc, relations=True)
        titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
        padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
        ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
        ver = base.veredicto(filas)
        cierra = ver == "EXITOSO"
        red = previo.redactar(cuerpo_log)
        if tc == 1361188:
            red.append("[log recortado al agotarse los reintentos: lo posterior (envío al gestor de reintentos) se valida en el TC 1258906]")
        if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red):
            raise SystemExit(f"[ABORTA] el log del TC {tc} contiene algo parecido a una credencial.")
        lg = os.path.join(out, f"Log_rda_medications_TC_{tc}_{RUNS[tc][0]}.txt")
        open(lg, "w", encoding="utf-8").write("\n".join(red) + "\n")
        xl, js = f"Evidencia_TC_{tc}_{FECHA}.xlsx", f"TC_{tc}_{FECHA}.json"
        base.guardar_xlsx(os.path.join(out, xl), tc, titulo, ht, pub, filas, red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "corrida": RUNS[tc][0], "escenario": RUNS[tc][1],
                   "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        intro = ("Ejecutado con el micro rda-medications-ms (build nuevo) en el entorno QA, con un simulador del servicio gubernamental: " + RUNS[tc][1] +
                 f" (mensaje {pub['messageId']}, {pub['publicado_cot']} COT). La evidencia es el log del micro.")
        print(f"\nTC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
        for x in filas:
            print(f"   {x[3]:<7} {x[0][:100]} -> {str(x[2])[:150]}")
        ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if not aplicar:
            print(f"   (dry-run) se subirían {xl}, {js} y el log + comentario" + (" + estado Cerrado" if cierra else ""))
            continue
        if ya_com:
            print("   OMITIDO: ya tiene el comentario de este lote.")
            continue
        ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
        adj = previo.adjuntar(ado, tc, [(os.path.join(out, xl), xl), (os.path.join(out, js), js), (lg, os.path.basename(lg))], ya)
        ok_c = ado.comentar(tc, m.comentario(tc, titulo, ht, intro, filas, ver, adj, cierra))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if cierra and ok_c and len(adj) == 3:
            ado.set_estado(tc, "Cerrado")
        w = ado.get_wi(tc, relations=True)
        print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    if not aplicar:
        print("\nPara escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
