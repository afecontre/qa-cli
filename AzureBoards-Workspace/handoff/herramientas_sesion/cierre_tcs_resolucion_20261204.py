# -*- coding: utf-8 -*-
"""
cierre_tcs_resolucion_20261204.py - Evidencia y cierre de TC de la HT 1242639 con la corrida contra el servicio gubernamental REAL
(mensaje del 2026-12-04 10:37 COT, URL base del micro apuntando al proxy real) y cierre del TC 1258884, que ya tiene su evidencia en ADO.
TC: 1258878 y 1258880 (evidencia + cierre), 1258884 (solo cierre).
Por defecto es DRY-RUN. Con --aplicar escribe en ADO.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tcs_resolucion_20261204.py [--aplicar]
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
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

FECHA = "20261204"
MARCA = "Ejecución QA 2026-12-04 (servicio gubernamental real)"
CARPETA = os.path.join(RAIZ, "paquete_vicent", "output", "04_casos_bundle", "20261204_103742", "base_limpia")
base.IMAGEN = os.environ.get("IMAGEN_MS", base.IMAGEN)


def ln(lg, texto, recorte=260):
    l = lg.buscar(texto)
    return Log.msg(l)[:recorte] if l else "no aparece en el log"


def filas_1258878(lg):
    sel = lg.buscar("Composition selection parameters") or ""
    m = re.search(r"candidatesFound=(\d+), selectedId=([0-9a-f-]+)", sel)
    n, sid = (int(m.group(1)), m.group(2)) if m else (0, "")
    det = lg.buscar("Composition resolved from RDA document") or ""
    return [
        fila("El gobierno retorna más de un Composition para los parámetros de búsqueda", "candidatesFound ≥ 2",
             f"candidatesFound={n}" if m else "no aparece en el log", n >= 2),
        fila("Aplica la desambiguación y registra cuántos candidatos hubo, cuál se seleccionó y bajo qué criterio",
             "Línea de log con candidatesFound, selectedId y criteria", Log.msg(sel)[:330] if sel else "no aparece en el log",
             bool(m) and "criteria=" in sel),
        fila("Usa el Composition.id seleccionado para obtener el detalle del RDA", "El detalle se resuelve con el selectedId",
             Log.msg(det)[:150] if det else "no aparece en el log", bool(sid) and f"compositionId={sid}" in det,
             "El detalle llegó parcial (la respuesta del gobierno no trae Composition.identifier.value, codeLife=null). "
             "No afecta este criterio, que valida la selección y el uso del id.")]


def filas_1258880(lg):
    con = lg.buscar("Consulting prescription composition") or ""
    res = lg.buscar("Prescription composition resolved") or ""
    sel = lg.buscar("Composition selection parameters") or ""
    m = re.search(r"compositionId=([0-9a-f-]+), candidatesFound=(\d+)", res)
    cid, cands = (m.group(1), int(m.group(2))) if m else ("", 0)
    return [
        fila("El micro consulta el endpoint de búsqueda con los parámetros disponibles", "Línea de consulta con eapb, identifierType e identifierValue",
             Log.msg(con) if con else "no aparece en el log",
             "eapb=EPS010" in con and "identifierType=CC" in con and "identifierValue=1037600201" in con),
        fila("El gobierno retorna HTTP 200 con al menos un recurso Composition", "status=FOUND y candidatesFound ≥ 1",
             Log.msg(res)[:200] if res else "no aparece en el log", "status=FOUND" in res and cands >= 1),
        fila("Extrae el Composition.id del resultado para obtener el detalle del RDA", "compositionId seleccionado y detalle resuelto con ese id",
             Log.msg(res)[:200] if res else "no aparece en el log", bool(cid) and f"selectedId={cid}" in sel and "documentAvailable=true" in res),
        fila("Registra en logs el Composition.id obtenido y los parámetros de búsqueda utilizados", "Ambas líneas presentes en el log",
             "Consulta: " + Log.msg(con)[:110] + " | Resultado: " + Log.msg(res)[:110], bool(con) and bool(res) and bool(cid))]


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
            "<div>Disparador: publicación en el tópico rda-fhir-medication-routing con el paquete de pruebas de QA (id, versionId y fechas nuevos), "
            "con la URL base del micro apuntando al proxy real del Gobierno. El log adjunto omite el payload FHIR completo.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    lineas = open(os.path.join(CARPETA, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(CARPETA, "publicacion.json"), encoding="utf-8"))
    lg = Log(lineas)
    plan = {1258878: filas_1258878(lg), 1258880: filas_1258880(lg)}
    texto_intro = (f"Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT (paciente CC 1037600201, EPS010), "
                   "ejecutado con el micro rda-medications-ms en el entorno QA contra el servicio gubernamental real.")
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_resolucion_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ruta_log = os.path.join(out, f"Log_rda_medications_busqueda_real_{FECHA}.txt")
    log_red = lg.redactado()
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    verificar = []

    def datos(tc):
        w = ado.get_wi(tc, relations=True)
        padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
        ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
        return w["fields"]["System.Title"], w["fields"]["System.State"], ht

    for tc, filas in plan.items():
        titulo, estado, ht = datos(tc)
        ver = base.veredicto(filas)
        cierra = ver == "EXITOSO"
        xl, js = f"Evidencia_TC_{tc}_{FECHA}.xlsx", f"TC_{tc}_{FECHA}.json"
        base.guardar_xlsx(os.path.join(out, xl), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
        for x in filas:
            print(f"   {x[3]:<7} {x[0][:115]}")
        verificar.append(tc)
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, 1 log + comentario" + (" + estado Cerrado" if cierra else "") + "\n")
            continue
        adj = []
        for ruta, nombre in [(os.path.join(out, xl), xl), (os.path.join(out, js), js), (ruta_log, f"Log_rda_medications_TC_{tc}_busqueda_real_{FECHA}.txt")]:
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, comentario(tc, titulo, ht, texto_intro, filas, ver, adj, cierra))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if cierra and ok_c and len(adj) == 3:
            ado.set_estado(tc, "Cerrado")
            print("   estado: Cerrado\n")
        else:
            print("   estado: sin cambio (comentario o adjuntos incompletos, o validaciones sin pasar)\n")

    # 1258884: la evidencia de hoy ya esta en ADO con veredicto EXITOSO; solo se cierra si el ultimo comentario de evidencia lo confirma
    titulo, estado, ht = datos(1258884)
    com = ado._req("GET", ado._wit("workItems/1258884/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).json().get("comments", [])
    ev = next((re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c["text"]))) for c in com if "Ejecución QA 2026-12-04" in c["text"]), "")
    ok_ev = "→ EXITOSO" in ev and "FALLA" not in ev and "PENDIENTE" not in ev
    print(f"TC 1258884 [{estado}] {titulo}\n   {ht}\n   evidencia de hoy en ADO: {'EXITOSO, sin FALLA ni PENDIENTE' if ok_ev else 'NO confirmada: no se cierra'}")
    verificar.append(1258884)
    if not aplicar:
        print("   (dry-run) solo cambia el estado a Cerrado\n")
    elif ok_ev and estado != "Cerrado":
        ado.set_estado(1258884, "Cerrado")
        print("   estado: Cerrado\n")
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios(verificar):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
