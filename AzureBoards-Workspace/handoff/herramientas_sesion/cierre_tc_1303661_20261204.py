# -*- coding: utf-8 -*-
"""
cierre_tc_1303661_20261204.py - Evidencia y cierre del TC 1303661 (mapeo de la referencia RDA en supportingInformation) con la corrida
del escenario `base` del simulador (mensaje del 2026-12-04 14:59 COT).
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC solo si todas las validaciones PASAN.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1303661_20261204.py [--aplicar]
"""
import json
import os
import re
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402  (reusa MARCA del simulador, comentario e intro)
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

TC = 1303661
CARPETA = os.path.join(m.SALIDA, "20261204_145903", "base_limpia")


def main():
    aplicar = "--aplicar" in sys.argv
    lineas = open(os.path.join(CARPETA, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(CARPETA, "publicacion.json"), encoding="utf-8"))
    lg = Log(lineas)
    res = lg.buscar("Composition resolved from RDA document") or ""
    mm = re.search(r"compositionId=([0-9a-f-]+), codeLife=([^,]+),", res)
    cid, vida = (mm.group(1), mm.group(2)) if mm else ("", "")
    ref = next((s for s in lg.salida().get("supportingInformation", []) if s.get("id") == "ReferenceRDA"), {})
    filas = [
        fila("El micro cuenta con el Bundle del RDA y localiza el recurso Composition", "Composition resuelto desde el Bundle (transaction-response, sin resolución parcial)",
             Log.msg(res)[:300] if res else "no aparece en el log", bool(mm) and "bundleType=transaction-response" in res and "partiallyResolved=false" in res),
        fila("Extrae Composition.identifier.value como código vida y Composition.id como identificador FHIR", "codeLife y compositionId extraídos",
             f"compositionId={cid}, codeLife={vida}" if mm else "no aparece en el log", bool(mm) and vida not in ("null", "")),
        fila("Mapea en supportingInformation:ReferenceRDA la referencia con formato acoplado Composition/{Composition.id}", f"reference = Composition/{cid}",
             f"reference = {ref.get('reference', 'no está ReferenceRDA en el recurso')}", bool(cid) and ref.get("reference") == f"Composition/{cid}"),
        fila("Incluye el código vida como dato de soporte en ese campo", f"ReferenceRDA.identifier.value = {vida}",
             f"identifier.value = {(ref.get('identifier') or {}).get('value', 'ausente')} (system {(ref.get('identifier') or {}).get('system', '-')})",
             bool(vida) and (ref.get("identifier") or {}).get("value") == vida),
        fila("Registra en logs el código vida extraído y el Composition.id asociado", "Una línea de log con ambos valores",
             Log.msg(res)[:160] if res else "no aparece en el log", bool(mm) and cid in res and f"codeLife={vida}" in res,
             "El código vida (593324) es el del Bundle sintético del simulador.")]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_errores_" + m.FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_red = lg.redactado()
    ruta_log = os.path.join(out, f"Log_rda_medications_TC_{TC}_base_{m.FECHA}.txt")
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    xl, js = f"Evidencia_TC_{TC}_{m.FECHA}.xlsx", f"TC_{TC}_{m.FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, log_red, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:115]}")
    previos = ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if m.MARCA in previos:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    if not aplicar:
        print(f"\n   (dry-run) se subirían: {xl}, {js}, 1 log + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    adj = []
    for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js), (ruta_log, os.path.basename(ruta_log))]:
        url = ado.subir_attachment(ruta, nombre)
        ok = bool(url) and ado.vincular_attachment(TC, url, nombre)
        print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
        if ok:
            adj.append((nombre, url))
    ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, m.intro([("escenario base", pub)]), filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 3:
        ado.set_estado(TC, "Cerrado")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
