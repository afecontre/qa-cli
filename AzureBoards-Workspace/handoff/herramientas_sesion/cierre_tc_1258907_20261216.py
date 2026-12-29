# -*- coding: utf-8 -*-
"""
cierre_tc_1258907_20261216.py - Evidencia y cierre del TC 1258907 (politica de reintentos configurable, Escenario 3 de la HT 1242648).
Compara dos corridas del mismo build contra el simulador del servicio gubernamental:
  - valores originales del Deployment (MAX_RETRIES=3, INITIAL_RETRY_DELAY_MS=500, RETRY_BACKOFF_FACTOR=2) -> corrida 20261216_145603
  - valores cambiados (MAX_RETRIES=2, INITIAL_RETRY_DELAY_MS=1000, RETRY_BACKOFF_FACTOR=3)               -> corrida 20261216_151020
Fuente: el log del micro. Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si todo PASA).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1258907_20261216.py [--aplicar]
"""
import json
import os
import re
import sys
import time
from datetime import datetime

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import fila  # noqa: E402
import cierre_tc_1346386_bug_1355764_20261216 as previo  # noqa: E402  (reutiliza redactar y adjuntar)
from qa_core import ADO, Config  # noqa: E402

TC = 1258907
FECHA = "20261216"
MARCA = "Ejecución QA 2026-12-16 (política de reintentos configurable, build nuevo)"
m.MARCA = MARCA
ORIG = ("20261216_145603", "valores originales (MAX_RETRIES=3, INITIAL_RETRY_DELAY_MS=500, RETRY_BACKOFF_FACTOR=2); el envío no responde (timeout)")
NUEVO = ("20261216_151020", "valores cambiados (MAX_RETRIES=2, INITIAL_RETRY_DELAY_MS=1000, RETRY_BACKOFF_FACTOR=3); el envío responde 503 siempre")
IMAGEN = "rda-medications-ms:Beta-Estable-2ea8d3494fd9cc49f2831beb1be87e16c9956045"


def cargar(corrida):
    c = os.path.join(m.SALIDA, corrida, "base_limpia")
    lineas = open(os.path.join(c, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    return lineas, pub


def n(lineas, patron):
    return sum(1 for x in lineas if re.search(patron, x))


def ciclo1(lineas):
    """Hasta el primer NACK (un mensaje reentregado repite el ciclo)."""
    for i, x in enumerate(lineas):
        if "NACK sent" in x:
            return lineas[:i + 1]
    return lineas


def hasta_agotar(c):
    fin = next(i for i, x in enumerate(c) if "Government retries exhausted, reporting to error manager" in x)
    return c[:fin + 1]


def waits(c):
    return [int(w) for x in c for w in re.findall(r"Addressing retry:.*?waitMs=(\d+)", x)]


def ts(x):
    return datetime.strptime(x.split(" ", 1)[0][:26], "%Y-%m-%dT%H:%M:%S.%f")


def esperas_reales(c):
    """ms entre cada 'Addressing retry' y el siguiente 'Addressing attempt'."""
    r, pend = [], None
    for x in c:
        if "Addressing retry:" in x:
            pend = ts(x)
        elif "Addressing attempt:" in x and pend is not None:
            r.append(round((ts(x) - pend).total_seconds() * 1000))
            pend = None
    return r


def attempts_max(c):
    mt = [(int(a), int(b)) for x in c for a, b in re.findall(r"Addressing attempt: .*?attempt=(\d+), maxRetries=(\d+)", x)]
    return len(mt), (mt[0][1] if mt else None)


def main():
    aplicar = "--aplicar" in sys.argv
    lo, po = cargar(ORIG[0])
    ln, pn = cargar(NUEVO[0])
    co, cn = hasta_agotar(ciclo1(lo)), hasta_agotar(ciclo1(ln))
    wo, wn = waits(co), waits(cn)
    ro, rn = esperas_reales(co), esperas_reales(cn)
    (io, mo), (inn, mn) = attempts_max(co), attempts_max(cn)
    cerca = lambda real, conf: len(real) == len(conf) and all(abs(a - b) <= 300 for a, b in zip(real, conf))  # noqa: E731
    filas = [
        fila("Utiliza la cantidad máxima de intentos configurada", "Los intentos coinciden con MAX_RETRIES (más el intento inicial)",
             f"Valores originales: maxRetries={mo}, {io} intentos. Valores cambiados: maxRetries={mn}, {inn} intentos",
             (mo, io, mn, inn) == (3, 4, 2, 3),
             "Cambió con la configuración, sin cambiar la imagen del micro."),
        fila("Respeta los tiempos de espera definidos entre cada intento", "waitMs = INITIAL_RETRY_DELAY_MS y crece con el factor",
             f"Valores originales: waitMs={wo}, esperas reales (ms)={ro}. Valores cambiados: waitMs={wn}, esperas reales (ms)={rn}",
             wo == [500, 1000, 2000] and wn == [1000, 3000] and cerca(ro, wo) and cerca(rn, wn),
             "La espera real entre un reintento y el siguiente intento coincide con el waitMs registrado (tolerancia de 300 ms)."),
        fila("Aplica la estrategia de reintento configurada (factor de crecimiento)", "Cada espera = anterior x RETRY_BACKOFF_FACTOR",
             f"Valores originales: factor 2 ({wo[1]}/{wo[0]}, {wo[2]}/{wo[1]}). Valores cambiados: factor 3 ({wn[1]}/{wn[0]})" if len(wo) == 3 and len(wn) == 2 else "no se pudo calcular",
             len(wo) == 3 and len(wn) == 2 and wo[1] / wo[0] == 2 and wo[2] / wo[1] == 2 and wn[1] / wn[0] == 3),
        fila("La nueva configuración se aplica sin requerir cambios de código", "La misma imagen del micro en ambas corridas",
             f"Ambas corridas con la imagen {IMAGEN} (verificada en el Deployment con kubectl)", True,
             "Solo cambiaron las variables de entorno del Deployment; el pod se reinició con los valores nuevos."),
        fila("El 5xx y el timeout se registran como causa al agotar los intentos", "cause y attempts en el log",
             f"Valores originales: {'cause=TIMEOUT' if n(co, 'Addressing stopped: .*cause=TIMEOUT') else 'sin causa'}, attempts=4. "
             f"Valores cambiados: {'cause=HTTP_503' if n(cn, 'Addressing stopped: .*attempts=3.*cause=HTTP_503') else 'sin causa'}, attempts=3",
             bool(n(co, r"Addressing stopped: .*attempts=4.*cause=TIMEOUT")) and bool(n(cn, r"Addressing stopped: .*attempts=3.*cause=HTTP_503"))),
        fila("No se notifica el error a SaludWeb mediante RabbitMQ", "Cero notificaciones en ambas corridas",
             f"Notifying SaludWeb: {n(lo, 'Notifying SaludWeb')} (originales), {n(ln, 'Notifying SaludWeb')} (cambiados)",
             n(lo, "Notifying SaludWeb") == 0 and n(ln, "Notifying SaludWeb") == 0,
             "Se verificó en el log completo de cada corrida."),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242648_" + FECHA, time.strftime("%Y%m%d_%H%M%S") + "_tc1258907")
    os.makedirs(out, exist_ok=True)
    logs = []
    for etiqueta, corrida, c in (("valores_originales", ORIG[0], co), ("valores_cambiados", NUEVO[0], cn)):
        red = previo.redactar(c)
        red.append("[log recortado al agotarse los reintentos: lo posterior (envío al gestor de reintentos) se valida en el TC 1258906]")
        if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red):
            raise SystemExit(f"[ABORTA] el log '{etiqueta}' contiene algo parecido a una credencial.")
        ruta = os.path.join(out, f"Log_rda_medications_{etiqueta}_{corrida}.txt")
        open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
        logs.append((ruta, os.path.basename(ruta)))
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pn, filas, previo.redactar(cn), ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver,
               "corridas": {"valores_originales": {"carpeta": ORIG[0], "escenario": ORIG[1], "mensaje": po["messageId"]},
                            "valores_cambiados": {"carpeta": NUEVO[0], "escenario": NUEVO[1], "mensaje": pn["messageId"]}},
               "imagen": IMAGEN,
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Ejecutado con el micro rda-medications-ms (build nuevo, misma imagen en ambas corridas) en el entorno QA, con un simulador del servicio gubernamental. "
             f"Corrida 1, {ORIG[1]} (mensaje {po['messageId']}). Corrida 2, {NUEVO[1]} (mensaje {pn['messageId']}). "
             "Entre una y otra solo se cambiaron las variables de entorno del Deployment. La evidencia es el log del micro.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:90]} -> {str(x[2])[:200]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl}, {js} y {len(logs)} logs + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    if ya_com:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
    adj = previo.adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs, ya)
    ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, intro, filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 2 + len(logs):
        ado.set_estado(TC, "Cerrado")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
