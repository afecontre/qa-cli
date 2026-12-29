# -*- coding: utf-8 -*-
"""
cierre_tc_1259012_20261221.py - Evidencia y cierre del TC 1259012 (log estructurado de error de negocio cuando el Ministerio responde 4xx,
Escenario 2 de la HT 1242763). Fuente: el log del micro de la corrida del 2026-12-18 contra el servicio real (el Ministerio respondio 400, err-000).
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si todo PASA).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1259012_20261221.py [--aplicar]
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

TC = 1259012
FECHA = "20261221"
MARCA = "Ejecución QA 2026-12-21 (log de error de negocio, respuesta 4xx del Ministerio)"
m.MARCA = MARCA
CORRIDA = "20261218_105333"
ESCENARIO = "servicio gubernamental real; el Ministerio responde 400 (err-000) al envío del MedicationRequestAddressing"
IMAGEN = "rda-medications-ms:Beta-Estable-2ea8d3494fd9cc49f2831beb1be87e16c9956045"


def cargar():
    c = os.path.join(m.SALIDA, CORRIDA, "base_limpia")
    lineas = open(os.path.join(c, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    return lineas, pub


def ciclo1(lineas):
    """Hasta el primer NACK (un mensaje reentregado repite el ciclo)."""
    for i, x in enumerate(lineas):
        if "NACK sent" in x:
            return lineas[:i + 1]
    return lineas


def hay(c, *subcadenas):
    return any(all(s in x for s in subcadenas) for x in c)


def main():
    aplicar = "--aplicar" in sys.argv
    lineas, pub = cargar()
    c = ciclo1(lineas)
    filas = [
        fila("El Ministerio responde con un código 4xx al envío", "HTTP 4xx (por ejemplo 400 Bad Request)",
             "RESPONSE 400 BAD_REQUEST POST /interoperability/v1/medication/addressing" if hay(c, "RESPONSE 400 BAD_REQUEST POST", "medication/addressing") else "sin 4xx",
             hay(c, "RESPONSE 400 BAD_REQUEST POST", "medication/addressing"),
             "Respuesta real del Ministerio (código err-000)."),
        fila("Emite un log de error estructurado con status FAILED y error_type BUSINESS_ERROR", "event_type con status FAILED y error_type BUSINESS_ERROR",
             "event_type=MinistrySendFailed, status=FAILED, error_type=BUSINESS_ERROR" if hay(c, "MinistrySendFailed", '"status":"FAILED"', '"error_type":"BUSINESS_ERROR"') else "no encontrado",
             hay(c, "MinistrySendFailed", '"status":"FAILED"', '"error_type":"BUSINESS_ERROR"'),
             "El evento también trae correlation_id y resource_id."),
        fila("Incluye los detalles del error del Ministerio, como el OperationOutcome", "El OperationOutcome en el log",
             "Government rejected addressing: HTTP 400 con el OperationOutcome (code err-000)" if hay(c, "Government rejected addressing: HTTP 400", "OperationOutcome") else "no encontrado",
             hay(c, "Government rejected addressing: HTTP 400", "OperationOutcome")),
        fila("Indica que se enviará al gestor de errores y que se notificará a SaludWeb", "Mensaje con ambas indicaciones",
             "Business rejection: report to error manager and notify SaludWeb (evento MedicationRequestAddressingRejected, FAILED, BUSINESS_ERROR)"
             if hay(c, "Business rejection: report to error manager and notify SaludWeb") else "no encontrado",
             hay(c, "Business rejection: report to error manager and notify SaludWeb"),
             "El log dice «error manager» (el gestor de errores). El envío efectivo al gestor se valida en los TC 1259023 y 1259024."),
        fila("Registra el error detallado en sus logs", "Líneas de error con el rechazo del Ministerio",
             "MedicationRequestAddressing rejected by government: status=400" if hay(c, "MedicationRequestAddressing rejected by government: status=400") else "no encontrado",
             hay(c, "MedicationRequestAddressing rejected by government: status=400")),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242763_" + FECHA, time.strftime("%Y%m%d_%H%M%S") + "_tc1259012")
    os.makedirs(out, exist_ok=True)
    red = previo.redactar(c)
    red.append("[log recortado al primer NACK: lo posterior (el envío al gestor de errores) se valida en los TC 1259023 y 1259024]")
    if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red):
        raise SystemExit("[ABORTA] el log contiene algo parecido a una credencial.")
    ruta = os.path.join(out, f"Log_rda_medications_{CORRIDA}.txt")
    open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
    logs = [(ruta, os.path.basename(ruta))]
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver,
               "corrida": {"carpeta": CORRIDA, "escenario": ESCENARIO, "mensaje": pub["messageId"]}, "imagen": IMAGEN,
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Ejecutado con el micro rda-medications-ms (build nuevo) en el entorno QA, contra el servicio gubernamental real: "
             f"{ESCENARIO} (mensaje {pub['messageId']}). La evidencia es el log del micro.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:90]} -> {str(x[2])[:200]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl}, {js} y {len(logs)} log + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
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
