# -*- coding: utf-8 -*-
"""
cierre_tc_1258900_20261204.py - Evidencia y cierre del TC 1258900 (registrar el OperationOutcome cuando el Ministerio rechaza con 400).
Dos ejecuciones: (a) servicio gubernamental REAL (mensaje 2026-12-04 10:37 COT, rechazo real del Ministerio) y
(b) escenario `envio-400` del simulador (mensaje 2026-12-04 16:40 COT), con el registro de llamadas del simulador guardado.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si todas las validaciones PASAN.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1258900_20261204.py [--aplicar]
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
import cierre_tcs_errores_20261204 as m  # noqa: E402  (reusa MARCA del simulador y comentario)
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

TC = 1258900
REAL = os.path.join(m.SALIDA, "20261204_103742", "base_limpia")
SIMU = os.path.join(m.SALIDA, "20261204_164039", "base_limpia")
REGISTRO_SIMULADOR = os.environ.get("REGISTRO_SIMULADOR", "")  # JSON de /__log guardado en la corrida del simulador
RE_TS = re.compile(r"\d{4}-\d\d-\d\dT[\d:.]+Z\s*")


def cargar(carpeta):
    lineas = open(os.path.join(carpeta, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    return Log(lineas), json.load(open(os.path.join(carpeta, "publicacion.json"), encoding="utf-8"))


def segmento(lg):
    """Texto del rechazo tal como lo registra el micro (el OperationOutcome puede ocupar varias lineas)."""
    t = "\n".join(lg.lineas)
    i = t.find("rejected by government: status=400")
    return re.sub(r"\s+", " ", RE_TS.sub("", t[i:i + 2500])) if i >= 0 else ""


def filas_de(lg, etiqueta, nota=""):
    seg = segmento(lg)
    return [
        fila(f"[{etiqueta}] El Ministerio rechaza el MedicationRequestAddressing desacoplado con HTTP 400", "Línea 'rejected by government: status=400'",
             seg[:140] if seg else "no aparece en el log", "status=400" in seg and "mode=DECOUPLED" in "\n".join(lg.lineas), nota),
        fila(f"[{etiqueta}] El micro registra en logs el OperationOutcome completo recibido", "OperationOutcome con issue, severity, code y details en el log",
             seg[140:520] if seg else "no aparece en el log",
             '"resourceType": "OperationOutcome"' in seg and '"severity": "error"' in seg and '"code": "invalid"' in seg and '"details"' in seg),
        fila(f"[{etiqueta}] El registro incluye el campo o la regla que generó el rechazo", "Texto de la regla en el log (details.text)",
             next(iter(re.findall(r'"text": "([^"]+)"', seg)), "no aparece en el log"),
             "No tienen 'identifier' y/o 'display'" in seg and 'err-000' in seg)]


def main():
    aplicar = "--aplicar" in sys.argv
    lg_r, pub_r = cargar(REAL)
    lg_s, pub_s = cargar(SIMU)
    filas = filas_de(lg_r, "servicio real") + filas_de(lg_s, "simulador", "Simulador: búsqueda 200 ×1 · detalle 200 ×1 · envío 400 ×1 (el 400 reproduce el rechazo real).")
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_errores_" + m.FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = ["##### servicio real"] + lg_r.redactado() + ["##### simulador"] + lg_s.redactado()
    adj_src = []
    for et, lg in (("servicio_real", lg_r), ("simulador", lg_s)):
        ruta = os.path.join(out, f"Log_rda_medications_TC_{TC}_{et}_{m.FECHA}.txt")
        open(ruta, "w", encoding="utf-8").write("\n".join(lg.redactado()) + "\n")
        adj_src.append((ruta, os.path.basename(ruta)))
    if REGISTRO_SIMULADOR and os.path.exists(REGISTRO_SIMULADOR):
        ruta = os.path.join(out, f"Registro_simulador_TC_{TC}_envio-400_{m.FECHA}.json")
        shutil.copyfile(REGISTRO_SIMULADOR, ruta)
        adj_src.append((ruta, os.path.basename(ruta)))
    xl, js = f"Evidencia_TC_{TC}_{m.FECHA}.xlsx", f"TC_{TC}_{m.FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub_r, filas, log_red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "mensajes": [pub_r["messageId"], pub_s["messageId"]],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    texto_intro = ("Dos ejecuciones con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010): "
                   f"(a) contra el servicio gubernamental real, mensaje {pub_r['messageId']} publicado {pub_r['publicado_cot']} COT, el Ministerio rechazó el envío; "
                   f"(b) con la URL base apuntando a un simulador del servicio gubernamental que reproduce ese rechazo, mensaje {pub_s['messageId']} publicado {pub_s['publicado_cot']} COT, "
                   "y el simulador registra cada llamada que recibe.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:120]}")
    previos = ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if m.MARCA in previos:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    if not aplicar:
        print(f"\n   (dry-run) se subirían: {xl}, {js}, {len(adj_src)} archivo(s) de log/registro + comentario" + (" + estado Cerrado" if cierra else "")
              + "\nPara escribir en ADO: agregar --aplicar.")
        return
    adj = []
    # idempotente: si una corrida anterior quedo a medias, reutiliza los adjuntos ya vinculados (mismo nombre) y sube solo los que faltan
    ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
    for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + adj_src:
        if nombre in ya:
            print(f"   adjunto {nombre}: ya estaba vinculado (se reutiliza)")
            adj.append((nombre, ya[nombre]))
            continue
        url = ado.subir_attachment(ruta, nombre)
        ok = bool(url) and ado.vincular_attachment(TC, url, nombre)
        print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
        if ok:
            adj.append((nombre, url))
    ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, texto_intro, filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 2 + len(adj_src):
        ado.set_estado(TC, "Cerrado")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
