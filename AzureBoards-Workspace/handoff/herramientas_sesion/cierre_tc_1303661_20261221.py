# -*- coding: utf-8 -*-
"""
cierre_tc_1303661_20261221.py - Evidencia y cierre del TC 1303661 (HT 1283001, referencia RDA / codigo vida), con el criterio vigente:
el codigo vida es Composition.id (confirmado por desarrollo el 2026-12-21). Fuente: log del micro de la corrida 20261221_113022
contra el simulador (el detalle del simulador trae Composition.id distinto de Composition.identifier.value, para distinguir cual usa el micro).
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si el veredicto es EXITOSO).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1303661_20261221.py [--aplicar]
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

TC = 1303661
FECHA = "20261221"
MARCA = "Ejecución QA 2026-12-21 (simulador del servicio gubernamental) - código vida = Composition.id"
m.MARCA = MARCA
CORRIDA = "20261221_113022"
ESCENARIO = "escenario base del simulador; el detalle trae Composition.id distinto de Composition.identifier.value"
IMAGEN = "rda-medications-ms:Beta-Estable-2ea8d3494fd9cc49f2831beb1be87e16c9956045"


def cargar():
    c = os.path.join(m.SALIDA, CORRIDA, "base_limpia")
    lineas = open(os.path.join(c, "log_del_mensaje.txt"), encoding="utf-8", errors="replace").read().splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    return lineas, pub


def main():
    aplicar = "--aplicar" in sys.argv
    lineas, pub = cargar()
    texto = "\n".join(lineas).replace('\\"', '"')
    r = re.search(r"Composition resolved from RDA document: compositionId=(\S+), codeLife=([^,]+)", texto)
    cid, code = (r.group(1), r.group(2)) if r else (None, None)
    parcial = re.search(r"partiallyResolved=(\w+)", texto)
    det = re.search(r'"identifier": \{"system": "[^"]*identifier-RDA", "value": "([^"]+)"\}', texto)
    ref = re.search(r'\{"id":"ReferenceRDA","reference":"(Composition/[^"]+)","type":"Composition","identifier":\{"system":"([^"]+)","value":"([^"]+)"\}\}', texto)
    idv = det.group(1) if det else None
    filas = [
        fila("El micro cuenta con el Bundle del RDA y localiza el recurso Composition", "Composition resuelto desde el Bundle completo",
             f"Composition resolved from RDA document: compositionId={cid}; partiallyResolved={parcial.group(1) if parcial else '?'}" if r else "no aparece",
             bool(r) and bool(parcial) and parcial.group(1) == "false"),
        fila("Extrae el Composition.id como código vida", "codeLife = Composition.id (no Composition.identifier.value)",
             f"compositionId={cid}, codeLife={code}" + (f"; el detalle del simulador traía identifier.value={idv}" if idv else ""),
             bool(r) and cid == code and (idv is None or code != idv),
             "El simulador manda un identifier.value distinto (no igual al id) justamente para comprobar cuál toma el micro."),
        fila("Mapea en supportingInformation:ReferenceRDA la referencia con formato acoplado Composition/{Composition.id}", f"reference = Composition/{cid}",
             f"reference = {ref.group(1)}" if ref else "no aparece en el cuerpo enviado", bool(ref) and ref.group(1) == f"Composition/{cid}"),
        fila("Incluye el Composition.id (código vida) como dato de soporte en ese campo", f"identifier.value = {cid}",
             f"identifier.value = {ref.group(3)} (system {ref.group(2)})" if ref else "no aparece", bool(ref) and ref.group(3) == cid),
        fila("Registra en logs el código vida extraído", "Línea de log con el código vida y el Composition.id",
             f"compositionId={cid}, codeLife={code}" if r else "no aparece", bool(r)),
        fila("Registra el código vida asociado al campo Composition.identifier.value (última línea del criterio)",
             "Pendiente de aclarar con desarrollo qué significa con código vida = Composition.id",
             "El log registra el código vida (codeLife) y, cuando falta identifier.value, lo lista en missingFields; no hay una línea que los asocie cuando sí viene",
             False, "Se deja como informativo: no se afirma cumplimiento ni incumplimiento hasta que desarrollo aclare esa línea del criterio.", estado="INFO"),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r2["url"].rsplit("/", 1)[-1] for r2 in w.get("relations", []) if r2["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1283001_" + FECHA, time.strftime("%Y%m%d_%H%M%S") + "_tc1303661")
    os.makedirs(out, exist_ok=True)
    red = previo.redactar(lineas)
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
    intro = ("Ejecutado con el micro rda-medications-ms (build nuevo) en el entorno QA, con su URL base apuntando a un simulador del servicio gubernamental: "
             f"{ESCENARIO} (mensaje {pub['messageId']}). Criterio vigente: el código vida es el Composition.id (confirmado por el equipo de desarrollo).")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:95]} -> {str(x[2])[:210]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl}, {js} y {len(logs)} log + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    if ya_com:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    ya = {r2.get("attributes", {}).get("name"): r2["url"] for r2 in w.get("relations", []) if r2["rel"] == "AttachedFile"}
    adj = previo.adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs, ya)
    ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, intro, filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 2 + len(logs):
        ado.set_estado(TC, "Cerrado")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r2 in w.get('relations', []) if r2['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
