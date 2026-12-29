# -*- coding: utf-8 -*-
"""
cierre_tc_1303655_20261211.py - Evidencia y cierre del TC 1303655 (extraccion y mapeo del Composition con respuesta exitosa del gobierno).
Dos corridas: (a) servicio real (mensaje 2026-12-04 10:37 COT) y (b) escenario `base` del simulador (mensaje 2026-12-04 14:59 COT),
porque el servicio real no devuelve Composition.identifier.value en QA (consulta directa de solo lectura del 2026-12-11 a los 2 candidatos).
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si no hay validaciones en FALLA ni PENDIENTE.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1303655_20261211.py [--aplicar]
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

TC = 1303655
FECHA = "20261211"
MARCA = "Ejecución QA 2026-12-11 (servicio real y simulador)"
m.MARCA = MARCA
REAL = os.path.join(m.SALIDA, "20261204_103742", "base_limpia")
SIM = os.path.join(m.SALIDA, "20261204_145903", "base_limpia")


def cargar(carpeta):
    lineas = open(os.path.join(carpeta, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    return Log(lineas), json.load(open(os.path.join(carpeta, "publicacion.json"), encoding="utf-8"))


def campo(res, nombre):
    mm = re.search(nombre + r"=([^,\s]+)", res or "")
    return mm.group(1) if mm else ""


def main():
    aplicar = "--aplicar" in sys.argv
    lg_r, pub_r = cargar(REAL)
    lg_s, pub_s = cargar(SIM)
    res_r = lg_r.buscar("Composition resolved from RDA document") or ""
    res_s = lg_s.buscar("Composition resolved from RDA document") or ""
    cid_r, cid_s = campo(res_r, "compositionId"), campo(res_s, "compositionId")
    campos_r = [n for n in ("compositionId", "status", "date", "subjectReference", "authorReference", "custodianReference") if campo(res_r, n)]
    filas = [
        fila("[servicio real] El gobierno responde con un Bundle de tipo transaction-response y el micro localiza el Composition",
             "bundleType=transaction-response y Composition resuelto",
             Log.msg(res_r)[:230] if res_r else "no aparece en el log", bool(res_r) and "bundleType=transaction-response" in res_r),
        fila("[servicio real] Mapea id, status, date, subject, author y custodian del Composition", "compositionId, status, date, subjectReference, authorReference y custodianReference en el log",
             ", ".join(f"{n}={campo(res_r, n)[:48]}" for n in campos_r), len(campos_r) == 6),
        fila("[servicio real] Registra en logs el Composition.id resuelto", "Línea de log con compositionId", f"compositionId={cid_r}", bool(cid_r)),
        fila("[servicio real] Composition.identifier.value (código vida) cuando el gobierno no lo devuelve",
             "El micro no falla: registra el campo faltante y continúa",
             f"codeLife={campo(res_r, 'codeLife')}; " + (Log.msg(lg_r.buscar('partially resolved') or '')[:150] if lg_r.buscar("partially resolved") else "sin aviso de resolución parcial"),
             "missingFields=[Composition.identifier.value]" in (lg_r.buscar("partially resolved") or ""),
             "El gobierno real no devuelve Composition.identifier.value en QA: consulta directa de solo lectura del 2026-12-11 a los 2 candidatos del paciente "
             "(búsqueda y detalle HTTP 200), ambos sin identifier. El valor del código vida lo cubre la corrida del simulador.", estado="INFO"),
        fila("[simulador] Bundle completo: el micro extrae el código vida (identifier.value) y el Composition.id", "codeLife con valor y compositionId",
             f"compositionId={cid_s}, codeLife={campo(res_s, 'codeLife')}", bool(cid_s) and campo(res_s, "codeLife") not in ("", "null"),
             "El código vida 593324 es el del Bundle sintético del simulador."),
        fila("[simulador] Sin resolución parcial y registra el código vida junto al Composition.id", "partiallyResolved=false",
             Log.msg(res_s)[:230] if res_s else "no aparece en el log", bool(res_s) and "partiallyResolved=false" in res_s and f"codeLife={campo(res_s, 'codeLife')}" in res_s)]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_errores_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = ["##### servicio real (2026-12-04 10:37 COT)"] + lg_r.redactado() + ["##### simulador, escenario base (2026-12-04 14:59 COT)"] + lg_s.redactado()
    adj_src = []
    for et, lg in (("servicio_real", lg_r), ("simulador_base", lg_s)):
        ruta = os.path.join(out, f"Log_rda_medications_TC_{TC}_{et}.txt")
        open(ruta, "w", encoding="utf-8").write("\n".join(lg.redactado()) + "\n")
        adj_src.append((ruta, os.path.basename(ruta)))
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub_r, filas, log_red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "mensajes": [pub_r["messageId"], pub_s["messageId"]],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    texto_intro = ("Dos ejecuciones con el micro rda-medications-ms en el entorno QA (paciente CC 1037600201, EPS010): "
                   f"(a) contra el servicio real, mensaje {pub_r['messageId']} publicado {pub_r['publicado_cot']} COT; "
                   f"(b) contra el simulador del servicio gubernamental en el escenario base, mensaje {pub_s['messageId']} publicado {pub_s['publicado_cot']} COT, "
                   "porque el servicio real no devuelve Composition.identifier.value en QA.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:105]} -> {str(x[2])[:120]}")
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
