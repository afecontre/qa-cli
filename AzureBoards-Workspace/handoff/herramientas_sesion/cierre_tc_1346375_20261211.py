# -*- coding: utf-8 -*-
"""
cierre_tc_1346375_20261211.py - Evidencia y cierre del TC 1346375 (Composition.id no valido en el gobierno, HTTP 400 en el detalle).
Corrida del simulador del servicio gubernamental con el detalle respondiendo 400 (mensaje 2026-12-04 15:01 COT): el 400 del detalle no se puede
provocar con el servicio real desde el micro, porque el id sale de la busqueda del propio gobierno.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si todas las validaciones PASAN.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1346375_20261211.py [--aplicar]
"""
import json
import os
import re
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402  (reusa comentario; se cambia la MARCA de este lote)
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

TC = 1346375
FECHA = "20261211"
MARCA = "Ejecución QA 2026-12-11 (detalle con HTTP 400, simulador)"
m.MARCA = MARCA
CARPETA = os.path.join(m.SALIDA, "20261204_150122", "base_limpia")


def main():
    aplicar = "--aplicar" in sys.argv
    lineas = open(os.path.join(CARPETA, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(CARPETA, "publicacion.json"), encoding="utf-8"))
    lg = Log(lineas)
    t = "\n".join(lineas)
    sel = lg.buscar("Composition selection parameters") or ""
    fallo = lg.buscar("Composition detail request failed") or ""
    cont = lg.buscar("continuing decoupled") or ""
    cid = (re.search(r"selectedId=([0-9a-f-]+)", sel) or [None, ""])[1]
    construido = lg.buscar("MedicationRequestAddressing built") or ""
    filas = [
        fila("El micro consulta el detalle con el Composition.id obtenido de la búsqueda", "Consulta del detalle con un Composition.id",
             f"selectedId={cid}", bool(cid) and f"compositionId={cid}" in fallo),
        fila("El gobierno responde HTTP 400", "status=400", "status=400" if "status=400" in fallo else "no aparece", "status=400" in fallo),
        fila("Registra en logs el error incluyendo el Composition.id consultado", "Línea de log con el compositionId y el cuerpo del error devuelto por el gobierno",
             Log.msg(fallo)[:330] if fallo else "no aparece en el log", bool(cid) and f"compositionId={cid}" in fallo and "TECH-001" in fallo,
             "El log reproduce el cuerpo que devuelve el gobierno (TECH-001, 'Error de validación en la solicitud') junto con el Composition.id; "
             "el micro no agrega un texto propio de 'formato inválido'."),
        fila("Marca el MedicationRequestAddressing como desacoplado", "mode=DECOUPLED y 'continuing decoupled' con cause=HTTP_400",
             (Log.msg(cont)[:140] if cont else "no aparece") + " | " + ("mode=DECOUPLED" if "mode=DECOUPLED" in construido else "sin mode=DECOUPLED"),
             "cause=HTTP_400" in cont and "mode=DECOUPLED" in construido),
        fila("Continúa el flujo normalmente: envío al gobierno, notificación a SaludWeb y ACK", "Envío exitoso, outcome=SENT y ACK, sin fallidos",
             " | ".join(x for x in ("sent successfully" if "sent successfully" in t else "", "outcome=SENT" if "outcome=SENT" in t else "",
                                    "ACK" if "ACK" in t else "", "publicado en fallidos" if "routing-failed" in t else "") if x) or "no aparece",
             "sent successfully" in t and "outcome=SENT" in t and "ACK" in t and "routing-failed" not in t)]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_errores_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = lg.redactado()
    ruta_log = os.path.join(out, f"Log_rda_medications_TC_{TC}_detalle_400.txt")
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, log_red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    texto_intro = ("Ejecutado con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010), con su URL base apuntando a un simulador del servicio "
                   "gubernamental que responde 400 al detalle del Composition. El 400 del detalle no se puede provocar con el servicio real desde el micro, "
                   f"porque el Composition.id sale de la búsqueda del propio gobierno. Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:100]} -> {str(x[2])[:130]}")
    previos = ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if MARCA in previos:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    if not aplicar:
        print(f"\n   (dry-run) se subirían: {xl}, {js}, 1 log + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    adj = []
    ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
    for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js), (ruta_log, os.path.basename(ruta_log))]:
        if nombre in ya:
            adj.append((nombre, ya[nombre]))
            continue
        url = ado.subir_attachment(ruta, nombre)
        ok = bool(url) and ado.vincular_attachment(TC, url, nombre)
        print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
        if ok:
            adj.append((nombre, url))
    ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, texto_intro, filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 3:
        ado.set_estado(TC, "Cerrado")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
