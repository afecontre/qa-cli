# -*- coding: utf-8 -*-
"""
cierre_tc_1346387_20261207.py - Evidencia y cierre del TC 1346387 (datos minimos incompletos: no se construye la referencia desacoplada).
Dos ejemplos del Gherkin: (a) tipo de documento nulo (mensaje 2026-12-04 17:20 COT) y (b) NIT vacio (mensaje 2026-12-07 17:45 COT).
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si todas las validaciones PASAN.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1346387_20261207.py [--aplicar]
"""
import json
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402  (reusa comentario; se cambia la MARCA de este lote)
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

TC = 1346387
FECHA = "20261207"
MARCA = "Ejecución QA 2026-12-07 (datos mínimos incompletos)"
m.MARCA = MARCA
TIPO = os.path.join(m.SALIDA, "20261204_172004", "tipo_doc_nulo")
NIT = os.path.join(m.SALIDA, "20261207_174522", "nit_vacio")


def cargar(carpeta):
    lineas = open(os.path.join(carpeta, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    return Log(lineas), json.load(open(os.path.join(carpeta, "publicacion.json"), encoding="utf-8"))


def filas_de(lg, etiqueta, campo, nota=""):
    t = "\n".join(lg.lineas)
    err = next((l for l in lg.lineas if " ERROR " in l and "Invalid MedicationRequest" in l), "")
    msg = err.split(" : ", 1)[-1][:230] if err else "no aparece en el log"
    sin_construir = "MedicationRequestAddressing built" not in t and "sent successfully" not in t
    gob = [l for l in lg.lineas if "Consulting prescription composition" in l or "rejected by government" in l or "sent successfully" in t]
    return [
        fila(f"[{etiqueta}] El micro no construye una referencia con datos incompletos", "No aparece 'MedicationRequestAddressing built' ni envío",
             "Sin construcción del MedicationRequestAddressing y sin envío" if sin_construir else "se construyó o se envió", sin_construir, nota),
        fila(f"[{etiqueta}] Registra en logs qué campo está ausente e impide la construcción", f"Línea ERROR que nombra {campo}",
             msg, campo in err),
        fila(f"[{etiqueta}] El mensaje no sigue: UNPROCESSABLE, tópico de fallidos y ACK", "outcome=UNPROCESSABLE, publicado en rda-fhir-medication-routing-failed, ACK",
             " | ".join(x for x in ("outcome=UNPROCESSABLE" if "outcome=UNPROCESSABLE" in t else "",
                                    "rda-fhir-medication-routing-failed" if "routing-failed" in t else "", "ACK" if "ACK" in t else "") if x) or "no aparece",
             "outcome=UNPROCESSABLE" in t and "routing-failed" in t and "ACK" in t),
        fila(f"[{etiqueta}] No se envía nada al Ministerio", "0 envíos al servicio gubernamental",
             "0 envíos" if "sent successfully" not in t and "rejected by government" not in t else "hay envío", "sent successfully" not in t and "rejected by government" not in t)]


def main():
    aplicar = "--aplicar" in sys.argv
    lg_t, pub_t = cargar(TIPO)
    lg_n, pub_n = cargar(NIT)
    filas = (filas_de(lg_t, "tipo de documento nulo", "patient identifier type is required",
                      "El micro rechaza en la validación inicial, antes de consultar el Composition y de resolver referencias: no llega a construir la referencia desacoplada, "
                      "y el log nombra el campo ausente (identifier.type del paciente).")
             + filas_de(lg_n, "NIT vacío", "dispenseRequest.performer.identifier.value"))
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_errores_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = ["##### tipo de documento nulo"] + lg_t.redactado() + ["##### NIT vacío"] + lg_n.redactado()
    adj_src = []
    for et, lg in (("tipo_doc_nulo", lg_t), ("nit_vacio", lg_n)):
        ruta = os.path.join(out, f"Log_rda_medications_TC_{TC}_{et}.txt")
        open(ruta, "w", encoding="utf-8").write("\n".join(lg.redactado()) + "\n")
        adj_src.append((ruta, os.path.basename(ruta)))
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub_n, filas, log_red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "mensajes": [pub_t["messageId"], pub_n["messageId"]],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    texto_intro = ("Dos ejecuciones con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010), una por cada ejemplo del Gherkin: "
                   f"(a) tipo de documento nulo, mensaje {pub_t['messageId']} publicado {pub_t['publicado_cot']} COT; "
                   f"(b) NIT vacío, mensaje {pub_n['messageId']} publicado {pub_n['publicado_cot']} COT.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:100]} -> {str(x[2])[:110]}")
    previos = ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if MARCA in previos:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    if not aplicar:
        print(f"\n   (dry-run) se subirían: {xl}, {js}, {len(adj_src)} logs + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    adj = []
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
