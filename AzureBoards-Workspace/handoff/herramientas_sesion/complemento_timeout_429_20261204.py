# -*- coding: utf-8 -*-
"""
complemento_timeout_429_20261204.py - Comentario complementario (timeout y HTTP 429) en los TC ya cerrados 1303657, 1346156 y 1258901.
NO cambia el estado de ningun TC. Por defecto es DRY-RUN. Con --aplicar sube adjuntos (reutiliza los ya vinculados) y comenta.
Variables de entorno: REGISTROS = carpeta con mocklog_<escenario>.json y la salida de la corrida de timeouts (TIMEOUTS_TXT).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\complemento_timeout_429_20261204.py [--aplicar]
"""
import html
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
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

TOKEN = "Complemento (timeout y HTTP 429)"
REGISTROS = os.environ.get("REGISTROS", "")
TIMEOUTS_TXT = os.environ.get("TIMEOUTS_TXT", "")

# escenario -> carpeta de la corrida del micro; el registro del simulador esta en mocklog_<escenario>.json o en la salida de timeouts
CORRIDAS = {
    "detalle-timeout": "20261204_155658", "detalle-429": "20261204_165606",
    "busqueda-timeout": "20261204_160128", "busqueda-429": "20261204_170324",
    "envio-timeout": "20261204_160558", "envio-429": "20261204_170514",
}


def cargar(esc):
    carp = os.path.join(m.SALIDA, CORRIDAS[esc], "base_limpia")
    lineas = open(os.path.join(carp, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    return Log(lineas), json.load(open(os.path.join(carp, "publicacion.json"), encoding="utf-8"))


def registro_simulador(esc):
    """(texto del registro, [rutas llamadas]) tal como lo registro el simulador en esa corrida."""
    f = os.path.join(REGISTROS, f"mocklog_{esc}.json")
    if os.path.exists(f):
        datos = json.load(open(f, encoding="utf-8"))
        return json.dumps(datos, ensure_ascii=False, indent=1), [x["ruta"] for x in datos]
    # salida de la corrida de timeouts: un bloque por escenario ("########## <escenario>"), con "-- mock log:" y una fila por llamada
    bloques = open(TIMEOUTS_TXT, encoding="utf-8").read().split("########## ")
    sec = next(b for b in bloques if b.startswith(esc))
    bloque = sec.split("-- mock log:", 1)[1].split("{")[0]  # el ultimo bloque trae al final la respuesta de /__activar
    rutas = re.findall(r"^\s+\d+ (\w+) ", bloque, re.M)
    return "Registro del simulador (/__log) de la corrida " + esc + ":\n" + bloque.strip() + "\n", rutas


def n_ruta(rutas, ruta):
    return sum(1 for r in rutas if r == ruta)


def filas_para(lg, esc, ruta, causa):
    """Filas de una ejecucion: reintentos (simulador), evento registrado y continuidad."""
    et = esc.split("-")[1]
    _, rutas = registro_simulador(esc)
    llamadas = n_ruta(rutas, ruta)
    f = []
    f.append(fila(f"[{et}] El micro ejecuta la política de reintentos (3)", "1 intento + 3 reintentos = 4 llamadas",
                  f"Simulador: {llamadas} llamadas a la ruta {ruta}", llamadas == 4))
    if ruta == "envio":
        fe = lg.buscar("Government platform unavailable after 3 retries sending MedicationRequestAddressing") or ""
        f.append(fila(f"[{et}] Al agotar los reintentos registra el fallo en logs", f"Línea ERROR 'unavailable after 3 retries' con cause={causa}",
                      Log.msg(fe)[:230] if fe else "no aparece en el log", bool(fe) and " ERROR " in fe and f"cause={causa}" in fe))
        f.append(fila(f"[{et}] El mensaje se envía al gestor de errores y se confirma (ACK)", "errores.recuperables a gestor-reintentos y ACK",
                      m.ln(lg, "Enviando comando: errores.recuperables", 110) + " | " + m.ln(lg, "Message processed and ACK sent", 110),
                      m.hay(lg, "Enviando comando: errores.recuperables a la app: gestor-reintentos") and m.hay(lg, "Message processed and ACK sent")))
        return f
    clave = "Transient error consulting Composition document after 3 retries" if ruta == "detalle" else "Transient error consulting Composition after retries"
    ft = lg.buscar(clave) or ""
    f.append(fila(f"[{et}] Tras los reintentos registra el evento", f"Línea de log de error transitorio con cause={causa}" if ruta == "detalle" else "Línea de log de error transitorio tras reintentos",
                  Log.msg(ft)[:230] if ft else "no aparece en el log", bool(ft) and (f"cause={causa}" in ft if ruta == "detalle" else True)))
    if ruta == "detalle":
        f.append(fila(f"[{et}] Envía el mensaje al gestor de errores", "errores.recuperables a gestor-reintentos", m.ln(lg, "Enviando comando: errores.recuperables", 140),
                      m.hay(lg, "Enviando comando: errores.recuperables a la app: gestor-reintentos")))
    okc, obtc = m.construido(lg)
    oks, obts = m.sigue(lg)
    f.append(fila(f"[{et}] Marca como desacoplado y continúa el flujo", "mode=DECOUPLED, envío, notificación SENT y ACK", obtc + " | " + obts, okc and oks))
    return f


def main():
    aplicar = "--aplicar" in sys.argv
    plan = {  # TC -> [(escenario, ruta, causa)]
        1303657: [("detalle-timeout", "detalle", "TIMEOUT"), ("detalle-429", "detalle", "HTTP_429")],
        1346156: [("busqueda-timeout", "busqueda", "TIMEOUT"), ("busqueda-429", "busqueda", "HTTP_429")],
        1258901: [("envio-timeout", "envio", "TIMEOUT"), ("envio-429", "envio", "HTTP_429")],
    }
    out = os.path.join(RAIZ, "paquete_vicent", "output", "complemento_timeout_429_" + m.FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    for tc, ejecs in plan.items():
        w = ado.get_wi(tc, relations=True)
        titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
        padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
        ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
        filas, pubs, archivos, logs_red = [], [], [], []
        for esc, ruta, causa in ejecs:
            lg, pub = cargar(esc)
            filas += filas_para(lg, esc, ruta, causa)
            pubs.append((esc.split("-")[1], pub))
            red = lg.redactado()
            logs_red += [f"##### {esc}"] + red
            p = os.path.join(out, f"Log_rda_medications_TC_{tc}_{esc}_{m.FECHA}.txt")
            open(p, "w", encoding="utf-8").write("\n".join(red) + "\n")
            archivos.append((p, os.path.basename(p)))
            p2 = os.path.join(out, f"Registro_simulador_TC_{tc}_{esc}_{m.FECHA}.txt")
            open(p2, "w", encoding="utf-8").write(registro_simulador(esc)[0])
            archivos.append((p2, os.path.basename(p2)))
        ver = base.veredicto(filas)
        xl, js = f"Evidencia_complemento_TC_{tc}_{m.FECHA}.xlsx", f"TC_{tc}_complemento_{m.FECHA}.json"
        base.guardar_xlsx(os.path.join(out, xl), tc, titulo, ht, pubs[0][1], filas, logs_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensajes": [p["messageId"] for _, p in pubs],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto del complemento: {ver} · estado: sin cambio")
        for x in filas:
            print(f"   {x[3]:<7} {x[0][:110]}")
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if TOKEN in previos:
            print("   OMITIDO: ya tiene el comentario complementario.\n")
            continue
        if ver != "EXITOSO":
            print("   NO SE COMENTA: hay validaciones sin pasar; revisar antes.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, {len(archivos)} archivo(s) de log/registro + comentario (sin cambiar el estado)\n")
            continue
        ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
        adj = []
        for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + archivos:
            if nombre in ya:
                adj.append((nombre, ya[nombre]))
                continue
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ms = "; ".join(f"{e}: mensaje {p['messageId']} publicado {p['publicado_cot']} COT" for e, p in pubs)
        trs = "".join(f'<tr style="background:#{base.COLOR[f[3]]}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
                      f'<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in filas)
        links = " · ".join(f'<a href="{u}">{html.escape(nm)}</a>' for nm, u in adj)
        txt = (f"<div><b>{TOKEN} - TC {tc}</b>: {html.escape(titulo)} → <b>{ver}</b></div>"
               f"<div>{html.escape(ht)}. Este comentario complementa la ejecución anterior de este TC (HTTP 503 u otros errores transitorios), que quedó con el timeout y el HTTP 429 "
               "sin ejecutar. Ahora sí se ejecutaron, con el micro rda-medications-ms en el entorno QA y su URL base apuntando a un simulador del servicio gubernamental "
               f"(el simulador registra cada llamada que recibe). Paciente CC 1037600201, EPS010. {html.escape(ms)}.</div><br>"
               '<table border="1" cellpadding="4" style="border-collapse:collapse"><tr style="background:#1F4E78;color:#FFFFFF">'
               f"<th>Validación</th><th>Esperado</th><th>Obtenido (log)</th><th>Resultado</th></tr>{trs}</table><br>"
               "<div>El timeout y el HTTP 429 se comportan igual que el HTTP 503 ya documentado. El estado del TC no cambia.</div>"
               f"<div>Evidencia adjunta: {links}</div>"
               "<div>Disparador: publicación en el tópico rda-fhir-medication-routing con el paquete de pruebas de QA (id, versionId y fechas nuevos). "
               "El log adjunto omite el payload FHIR completo.</div>")
        print(f"   comentario: {'OK' if ado.comentar(tc, txt) else 'NO PUBLICADO'}")
        w2 = ado.get_wi(tc, relations=True)
        print(f"   verificación: {w2['fields']['System.State']} · {sum(1 for r in w2.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos\n")
    if not aplicar:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
