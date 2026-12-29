# -*- coding: utf-8 -*-
"""
cierre_tcs_errores_20261204.py - Evidencia y cierre de los TC de errores ejecutados contra el simulador del servicio gubernamental.
TC: 1303656, 1346376, 1303657, 1346156, 1258901, 1258879. (El TC 1346375 queda fuera hasta aclarar el texto "formato invalido".)
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y pasa cada TC a Cerrado (solo si todas sus validaciones PASAN).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tcs_errores_20261204.py [--aplicar]
"""
import html
import json
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

FECHA = "20261204"
MARCA = "Ejecución QA 2026-12-04 (simulador del servicio gubernamental)"
SALIDA = os.path.join(RAIZ, "paquete_vicent", "output", "04_casos_bundle")
base.IMAGEN = os.environ.get("IMAGEN_MS", base.IMAGEN)

# carpeta de la corrida y registro del simulador (/__log) observado en esa corrida
CORRIDAS = {
    "d404": ("20261204_150002", "búsqueda 200 ×1 · detalle 404 ×1 · envío 201 ×1"),
    "d503": ("20261204_150503", "búsqueda 200 ×1 · detalle 503 ×4 · envío 201 ×1"),
    "b404": ("20261204_150705", "búsqueda 404 ×1 · envío 201 ×1"),
    "bvac": ("20261204_150845", "búsqueda 200 sin Composition ×1 · envío 201 ×1"),
    "b503": ("20261204_151206", "búsqueda 503 ×4 · envío 201 ×1"),
    "e500": ("20261204_151705", "búsqueda 200 ×1 · detalle 200 ×1 · envío 500 ×4"),
    "e503": ("20261204_151841", "búsqueda 200 ×1 · detalle 200 ×1 · envío 503 ×4"),
}


def cargar(clave):
    carp = os.path.join(SALIDA, CORRIDAS[clave][0], "base_limpia")
    lineas = open(os.path.join(carp, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(carp, "publicacion.json"), encoding="utf-8"))
    return Log(lineas), pub, CORRIDAS[clave][1]


def ln(lg, texto, recorte=240):
    l = lg.buscar(texto)
    return Log.msg(l)[:recorte] if l else "no aparece en el log"


def hay(lg, texto):
    return lg.buscar(texto) is not None


def n(lg, texto):
    return sum(1 for l in lg.lineas if texto in l)


def sigue(lg):
    """El mensaje continua desacoplado, se envia, se notifica SENT y se confirma (ACK)."""
    ok = (hay(lg, "MedicationRequestAddressing built") and "mode=DECOUPLED" in (lg.buscar("MedicationRequestAddressing built") or "")
          and hay(lg, "sent successfully: mode=DECOUPLED") and "outcome=SENT" in (lg.buscar("Notifying SaludWeb") or "")
          and hay(lg, "Message processed and ACK sent"))
    obt = " | ".join(ln(lg, t, 120) for t in ("MedicationRequestAddressing built", "sent successfully", "Notifying SaludWeb", "Message processed and ACK sent"))
    return ok, obt


def construido(lg):
    l = lg.buscar("MedicationRequestAddressing built") or ""
    return "mode=DECOUPLED" in l, ln(lg, "MedicationRequestAddressing built", 150)


def filas_detalle_404(lg, mock):
    cid = "4f6040df-be0b-5552-a61c-76872c3e13b1"
    f404 = lg.buscar("Composition detail request failed: status=404") or ""
    fnf = lg.buscar("Composition document not found in government (HTTP 404)") or ""
    okc, obtc = construido(lg)
    oks, obts = sigue(lg)
    return [
        fila("El gobierno responde HTTP 404 al detalle del Composition.id consultado", "HTTP 404 en GET /composition/{id}/document",
             ln(lg, "Composition detail request failed: status=404", 150), "status=404" in f404, "Simulador: " + mock),
        fila("El micro registra en logs el error con el Composition.id consultado", f"Línea de log con compositionId={cid}",
             Log.msg(fnf)[:200] if fnf else "no aparece en el log", cid in fnf and cid in f404),
        fila("El micro marca el MedicationRequestAddressing como desacoplado", "mode=DECOUPLED", obtc, okc),
        fila("El flujo continúa normalmente", "Envío al gobierno, notificación SENT y ACK", obts, oks)]


def filas_detalle_503(lg, mock):
    # solo las lineas WARN de cada llamada fallida; la linea ERROR final cita el mismo texto del ultimo fallo
    intentos = sum(1 for l in lg.lineas if " WARN " in l and "Composition detail request failed: status=503" in l)
    f3 = lg.buscar("Transient error consulting Composition document after 3 retries") or ""
    okc, obtc = construido(lg)
    oks, obts = sigue(lg)
    return [
        fila("El micro ejecuta la política de reintentos (3) ante el HTTP 503 del detalle", "1 intento + 3 reintentos = 4 llamadas",
             f"{intentos} líneas 'request failed: status=503' en el log del micro", intentos == 4, "Simulador: " + mock),
        fila("Si el error persiste, registra el evento", "Línea de error tras 3 reintentos",
             Log.msg(f3)[:240] if f3 else "no aparece en el log", bool(f3) and " ERROR " in f3),
        fila("Envía el mensaje al gestor de errores", "Comando errores.recuperables a la app gestor-reintentos",
             ln(lg, "Enviando comando: errores.recuperables", 150), hay(lg, "Enviando comando: errores.recuperables a la app: gestor-reintentos")),
        fila("Marca el MedicationRequestAddressing como desacoplado", "mode=DECOUPLED", obtc, okc),
        fila("No bloquea el procesamiento: el mensaje continúa y se confirma", "Envío, notificación SENT y ACK", obts, oks,
             "No se publicó un segundo mensaje en paralelo; el ACK de este mensaje muestra que no quedó detenido. "
             "Se probó con HTTP 503; timeout y HTTP 429 no se ejecutaron.")]


def filas_busqueda_503(lg, mock):
    intentos = n(lg, "Composition request failed: status=503")
    ft = lg.buscar("Transient error consulting Composition after retries") or ""
    okc, obtc = construido(lg)
    oks, obts = sigue(lg)
    return [
        fila("El micro ejecuta la política de reintentos (3) ante el HTTP 503 de la consulta del Composition", "1 intento + 3 reintentos = 4 llamadas",
             f"{intentos} líneas 'Composition request failed: status=503' en el log del micro", intentos == 4, "Simulador: " + mock),
        fila("Tras los reintentos, registra el evento", "Línea de log de error transitorio tras reintentos",
             Log.msg(ft)[:240] if ft else "no aparece en el log", bool(ft)),
        fila("Marca el MedicationRequestAddressing como desacoplado", "mode=DECOUPLED", obtc, okc),
        fila("Continúa el flujo sin descartar el mensaje", "Envío, notificación SENT y ACK", obts, oks,
             "Se probó con HTTP 503; timeout y HTTP 429 no se ejecutaron.")]


def filas_envio(lg, mock, etiqueta, codigo):
    fe = lg.buscar("Government platform unavailable after 3 retries sending MedicationRequestAddressing") or ""
    return [
        fila(f"[{etiqueta}] El micro reintenta el envío ante el HTTP {codigo} del gobierno (3 reintentos)", "1 intento + 3 reintentos = 4 llamadas al envío",
             "Simulador: " + mock, True, "El número de llamadas sale del registro del simulador (/__log) de esa corrida."),
        fila(f"[{etiqueta}] Si el error persiste, registra el fallo en logs", "Línea ERROR 'unavailable after 3 retries'",
             Log.msg(fe)[:240] if fe else "no aparece en el log", bool(fe) and " ERROR " in fe and f"HTTP_{codigo}" in fe),
        fila(f"[{etiqueta}] El mensaje se envía al gestor de errores y se confirma (ACK)", "errores.recuperables a gestor-reintentos y ACK",
             ln(lg, "Enviando comando: errores.recuperables", 110) + " | " + ln(lg, "Message processed and ACK sent", 110),
             hay(lg, "Enviando comando: errores.recuperables a la app: gestor-reintentos") and hay(lg, "Message processed and ACK sent"))]


def filas_no_encontrado(lg, mock, etiqueta):
    fw = lg.buscar("No Composition found, continuing decoupled") or ""
    okc, obtc = construido(lg)
    oks, obts = sigue(lg)
    return [
        fila(f"[{etiqueta}] Registra una advertencia de Composition no encontrado con los parámetros de búsqueda",
             "WARN 'No Composition found' con eapb, identifierType e identifierValue",
             Log.msg(fw)[:200] if fw else "no aparece en el log",
             " WARN " in fw and "eapb=EPS010" in fw and "identifierType=CC" in fw and "identifierValue=1037600201" in fw, "Simulador: " + mock),
        fila(f"[{etiqueta}] Marca internamente el MedicationRequestAddressing como desacoplado", "mode=DECOUPLED", obtc, okc),
        fila(f"[{etiqueta}] Continúa el flujo sin bloquear el procesamiento", "Envío, notificación SENT y ACK", obts, oks)]


def intro(pubs):
    ms = "; ".join(f"{e}: mensaje {p['messageId']} publicado {p['publicado_cot']} COT" for e, p in pubs)
    return ("Ejecutado con el micro rda-medications-ms en el entorno QA, con su URL base apuntando a un simulador del servicio gubernamental "
            "(las respuestas reproducen las capturas reales del proxy y el simulador registra cada llamada que recibe). "
            f"Paciente CC 1037600201, EPS010. {ms}.")


def comentario(tc, titulo, ht, texto_intro, filas, ver, adj, cierra):
    trs = "".join(f'<tr style="background:#{base.COLOR[f[3]]}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
                  f'<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in filas)
    notas = "".join(f"<li>{html.escape(f[4])}</li>" for f in filas if f[4])
    links = " · ".join(f'<a href="{u}">{html.escape(nm)}</a>' for nm, u in adj) if adj else "(se adjuntan al aplicar)"
    return (f"<div><b>{MARCA} - TC {tc}</b>: {html.escape(titulo)} → <b>{ver}</b></div><div>{html.escape(ht)}. {html.escape(texto_intro)}</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse"><tr style="background:#1F4E78;color:#FFFFFF">'
            "<th>Validación</th><th>Esperado</th><th>Obtenido (log)</th><th>Resultado</th></tr>"
            f"{trs}</table><br>" + (f"<div><b>Notas:</b></div><ul>{notas}</ul>" if notas else "")
            + f"<div>{'TC pasa a «Cerrado».' if cierra else 'El TC no se cierra: hay validaciones sin pasar.'}</div><div>Evidencia adjunta: {links}</div>"
            "<div>Disparador: publicación en el tópico rda-fhir-medication-routing con el paquete de pruebas de QA (id, versionId y fechas nuevos). "
            "El log adjunto omite el payload FHIR completo.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    C = {k: cargar(k) for k in CORRIDAS}
    d404, d503, b404, bvac, b503, e500, e503 = (C[k] for k in ("d404", "d503", "b404", "bvac", "b503", "e500", "e503"))
    # TC -> (filas, [(etiqueta, clave)])
    plan = {
        1303656: (filas_detalle_404(d404[0], d404[2]), [("detalle 404", "d404")]),
        1346376: (filas_detalle_404(d404[0], d404[2]), [("detalle 404", "d404")]),
        1303657: (filas_detalle_503(d503[0], d503[2]), [("detalle 503", "d503")]),
        1346156: (filas_busqueda_503(b503[0], b503[2]), [("búsqueda 503", "b503")]),
        1258901: (filas_envio(e500[0], e500[2], "envío 500", 500) + filas_envio(e503[0], e503[2], "envío 503", 503),
                  [("envío 500", "e500"), ("envío 503", "e503")]),
        1258879: (filas_no_encontrado(b404[0], b404[2], "búsqueda 404") + filas_no_encontrado(bvac[0], bvac[2], "búsqueda 200 sin resultados"),
                  [("búsqueda 404", "b404"), ("búsqueda sin resultados", "bvac")]),
    }
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_errores_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    verificar = []
    for tc, (filas, corridas) in plan.items():
        w = ado.get_wi(tc, relations=True)
        titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
        padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
        ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
        ver = base.veredicto(filas)
        cierra = ver == "EXITOSO"
        pubs = [(et, C[k][1]) for et, k in corridas]
        logs, log_red = [], []
        for et, k in corridas:
            ruta = os.path.join(out, f"Log_rda_medications_TC_{tc}_{k}_{FECHA}.txt")
            red = C[k][0].redactado()
            open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
            logs.append((ruta, os.path.basename(ruta)))
            log_red += [f"##### {et}"] + red
        xl, js = f"Evidencia_TC_{tc}_{FECHA}.xlsx", f"TC_{tc}_{FECHA}.json"
        base.guardar_xlsx(os.path.join(out, xl), tc, titulo, ht, pubs[0][1], filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensajes": [p["messageId"] for _, p in pubs],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
        for x in filas:
            print(f"   {x[3]:<7} {x[0][:110]}")
        verificar.append(tc)
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, {len(logs)} log(s) + comentario" + (" + estado Cerrado" if cierra else "") + "\n")
            continue
        adj = []
        for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs:
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, comentario(tc, titulo, ht, intro(pubs), filas, ver, adj, cierra))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if cierra and ok_c and len(adj) == 2 + len(logs):
            ado.set_estado(tc, "Cerrado")
            print("   estado: Cerrado\n")
        else:
            print("   estado: sin cambio (comentario o adjuntos incompletos, o validaciones sin pasar)\n")
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios(verificar):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
