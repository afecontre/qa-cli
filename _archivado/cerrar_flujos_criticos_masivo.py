# -*- coding: utf-8 -*-
"""
cerrar_flujos_criticos_masivo.py — Redistribuye evidencia REAL a los TC de
Flujos Criticos (Feature #1234617) para los 21 grupos donde se identifico una
fuente real confiable:
  - 20 grupos: fuente explicita hardcodeada en los scripts de creacion
    archivados (crear_flujo_*.py / crear_flujos_pendientes.py), que enlazaban
    (Related) los TC reales que validan cada flujo.
  - 1 grupo (#1234926): match de titulo casi identico con la HU real
    #1133175 "Parametrizacion de prestadores no obligador a generar RIPS"
    (Certificado, con evidencia real).

Por cada grupo, resuelve evidencia real de los TC fuente en este orden:
  1. Adjunto propio del TC fuente (AttachedFile)
  2. Imagen embebida en comentario del TC fuente (markdown ![]() o <img src>)
  3. Adjunto del padre real (HT/HU) del TC fuente

No fabrica nada: si un grupo no tiene evidencia real resuelta, se omite
(no se cierra, no se inventa).

Uso:
    . .\\set_env.ps1
    py cerrar_flujos_criticos_masivo.py            # dry-run
    py cerrar_flujos_criticos_masivo.py --apply    # aplica de verdad
"""
import argparse
import io
import re
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

ESTADO_CERRADO = "Cerrado"

# Tarea (Flujo Critico) -> TC fuente reales (validan el flujo, hardcodeados
# en los scripts de creacion archivados o, para 1234926, la HU real de titulo
# casi identico ya verificada manualmente).
FUENTES = {
    1234926: [1206418, 1206419, 1206420, 1206421],
    1234928: [1163442],
    1234929: [1218228, 1218229],
    1234930: [1163448, 1163449, 1163450],
    1234931: [1163455, 1163456, 1163457],
    1234933: [1209598, 1209599, 1209600],
    1234935: [1216104, 1216105],
    1234936: [1209625, 1209626, 1209627],
    1234940: [1035691, 1035835, 1035816, 1071141, 1063568],
    1234941: [1035824, 1063567, 1071139, 1071144, 1072079],
    1234942: [1113366, 1113370, 1113404, 1113704, 1113706],
    1234943: [1113393, 1113406, 1113662, 1113677],
    1234944: [1142309, 1142312, 1150318, 1142270],
    1234946: [1033298, 1033221, 1141990, 1141999, 1142020],
    1234948: [945580, 957518, 957519, 957522],
    1234949: [979240, 979194, 972284, 972305, 935368],
    1234950: [981732, 981738, 981741, 981760, 981762],
    1234951: [1032820, 1032823, 1005209, 1041518, 1005217],
    1234952: [1008145, 1008153, 1008161, 1008169],
    # nota: 1234868 y 1234933 ya tenian TC fuente Cerrado con evidencia
    # verificada; 1234937 se deja fuera (0 evidencia real en ningun lado).
}

# Tarea -> TC actuales de Flujos Criticos (Feature 1234617) a los que hay que
# adjuntar evidencia y cerrar.
CF_TCS = {
    1234926: [1233788, 1233789, 1233790],
    1234928: [1233755],
    1234929: [1233756],
    1234930: [1233758, 1233759, 1233757],
    1234931: [1233762, 1233761, 1233760],
    1234933: [1233766, 1233767, 1233768],
    1234935: [1233770, 1233769],
    1234936: [1233773, 1233772, 1233771],
    1234940: [1233707, 1233728, 1233729, 1233706],
    1234941: [1233732, 1233730, 1233708, 1233709, 1233731],
    1234942: [1233711, 1233733, 1233710, 1233734],
    1234943: [1233712, 1233713, 1233736, 1233735],
    1234944: [1233737, 1233738, 1233739, 1233715, 1233714],
    1234946: [1233716, 1233741, 1233717, 1233740],
    1234948: [1233718, 1233719, 1233742, 1233743],
    1234949: [1233745, 1233744, 1233720, 1233721],
    1234950: [1233722, 1233748, 1233746, 1233723, 1233747],
    1234951: [1233751, 1233750, 1233725, 1233724, 1233749],
    1234952: [1233753, 1233752, 1233726, 1233727],
}

TITULOS = {
    1234926: "Configuración y parametrización de reglas por prestador en SIIFA",
    1234928: "Descarga de facturas por NIT",
    1234929: "Control de rate-limit en integración con ARIBA",
    1234930: "Activación segmentada de descarga de facturas por empresa",
    1234931: "Generación de informes por empresa",
    1234933: "Reconciliación histórica resiliente de facturas FEV/RIPS",
    1234935: "Consulta síncrona del estado de facturas vía Apigee",
    1234936: "Configuración parametrizable del límite de TPS del microintegrador SIIFA",
    1234940: "Procesamiento y radicación de facturas al integrador SIIFA (MOD2)",
    1234941: "Consulta de estado e idempotencia de radicación (MOD2)",
    1234942: "Envío y persistencia de contratos ARL a SIIFA",
    1234943: "Reconciliación de contratos ARL en SIIFA",
    1234944: "Reprocesamiento de contratos ARL rechazados por SIIFA",
    1234946: "Integración de población ARL desde OHI y Teradata",
    1234948: "Proceso semanal de integración de contratos EPS (endpoint inicio)",
    1234949: "Creación y persistencia de contratos EPS en SIIFA",
    1234950: "Gestión de OtroSí y liquidaciones de contratos EPS",
    1234951: "Reconciliación y re-envío de contratos EPS rechazados",
    1234952: "Búsqueda de contratos EPS vía Apigee (GET)",
}

RE_IMG_MD = re.compile(r"!\[[^\]]*\]\((https://[^)]+)\)")
RE_IMG_HTML = re.compile(r'<img[^>]+src="([^"]+)"')


def _get_comments(wid):
    url = ado._wit(f"workItems/{wid}/comments?api-version=7.1-preview.3")
    r = ado._req("GET", url, headers=ado._headers(), timeout=30)
    if r.status_code != 200:
        return []
    return r.json().get("comments", [])


def _padre_id(wi):
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            return int(rel["url"].split("/")[-1])
    return None


def _adjuntos_de_wi(wi):
    out = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "AttachedFile":
            nombre = rel.get("attributes", {}).get("name", "")
            out.append((nombre, rel["url"]))
    return out


def _imagenes_de_comentarios(wid):
    out = []
    for c in _get_comments(wid):
        txt = c.get("text", "")
        urls = RE_IMG_MD.findall(txt) + RE_IMG_HTML.findall(txt)
        for u in urls:
            m = re.search(r"fileName=([^&]+)", u)
            nombre = m.group(1) if m else f"comentario_{wid}.png"
            out.append((nombre, u))
    return out


def resolver_evidencia_grupo(source_tc_ids):
    """Devuelve lista deduplicada [(nombre, url, tc_origen, tipo_origen), ...]"""
    wis = ado.get_varios(source_tc_ids, relations=True)
    por_id = {w["id"]: w for w in wis}
    vistos_url = set()
    evidencia = []

    for tc_id in source_tc_ids:
        wi = por_id.get(tc_id)
        if not wi:
            continue

        adj = _adjuntos_de_wi(wi)
        for nombre, url in adj:
            if url not in vistos_url:
                vistos_url.add(url)
                evidencia.append((nombre, url, tc_id, "adjunto TC"))

        imgs = _imagenes_de_comentarios(tc_id)
        for nombre, url in imgs:
            if url not in vistos_url:
                vistos_url.add(url)
                evidencia.append((nombre, url, tc_id, "imagen en comentario"))

        if not adj and not imgs:
            padre_id = _padre_id(wi)
            if padre_id:
                wp = ado.get_wi(padre_id, relations=True)
                if wp:
                    adj_p = _adjuntos_de_wi(wp)
                    for nombre, url in adj_p:
                        if url not in vistos_url:
                            vistos_url.add(url)
                            evidencia.append((nombre, url, padre_id, "adjunto padre HT/HU"))

    return evidencia


def _descargar(url):
    r = ado._req("GET", url, headers=ado._headers(), timeout=60)
    return r.content if r.status_code == 200 else None


def _subir_bytes(contenido, nombre):
    with tempfile.NamedTemporaryFile(suffix=Path(nombre).suffix or ".bin", delete=False) as tmp:
        tmp.write(contenido)
        tmp_path = tmp.name
    url = ado.subir_attachment(tmp_path, nombre=nombre)
    try:
        Path(tmp_path).unlink()
    except OSError:
        pass
    return url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--solo", nargs="+", type=int, help="Procesar solo estas Tareas")
    args = ap.parse_args()
    dry = not args.apply

    grupos = args.solo if args.solo else list(FUENTES.keys())

    print(f"\n{'='*72}")
    print(f"  {'[DRY-RUN]' if dry else '[APLICANDO CAMBIOS REALES]'} cerrar_flujos_criticos_masivo.py")
    print(f"  Grupos a procesar: {len(grupos)}")
    print(f"{'='*72}")

    resumen = {"ok": 0, "skip_cerrado": 0, "sin_evidencia": 0, "error": 0}

    for tarea_id in grupos:
        titulo = TITULOS.get(tarea_id, "?")
        fuente = FUENTES.get(tarea_id, [])
        cf_tcs = CF_TCS.get(tarea_id, [])

        print(f"\n{'─'*72}")
        print(f"Tarea #{tarea_id}: {titulo}")
        print(f"  Fuente real: {fuente}")
        print(f"  TC de Flujos Criticos a procesar: {cf_tcs}")

        evidencia = resolver_evidencia_grupo(fuente)
        if not evidencia:
            print(f"  [SIN EVIDENCIA] No se encontro evidencia real en la fuente. Se omite el grupo.")
            resumen["sin_evidencia"] += 1
            continue

        print(f"  Evidencia resuelta ({len(evidencia)} archivo(s)):")
        for nombre, url, origen_id, tipo in evidencia:
            print(f"     - {nombre}  <- {tipo} de #{origen_id}")

        contenidos = []  # lista, no dict: varios items comparten nombre generico (image.png)
        if not dry:
            for i, (nombre, url, origen_id, tipo) in enumerate(evidencia):
                c = _descargar(url)
                if c:
                    nombre_unico = f"origen{origen_id}-{i}-{nombre}"
                    contenidos.append((nombre_unico, c))
                else:
                    print(f"     [ERROR] no se pudo descargar {nombre}")

        origenes_txt = ", ".join(sorted({f"#{o}" for _, _, o, _ in evidencia}))
        comentario = (
            f"<b>Evidencia redistribuida (real, no generada)</b><br/><br/>"
            f"Este Caso de prueba de Flujos Criticos corresponde al mismo escenario "
            f"validado por el/los Caso(s) de prueba real(es) {origenes_txt}, referenciados "
            f"como fuente al crear este Flujo Critico. Se adjunta la evidencia real ya "
            f"existente alli -- no se genero evidencia nueva."
        )

        for tc_id in cf_tcs:
            wi = ado.get_wi(tc_id)
            estado = wi["fields"].get("System.State") if wi else None
            if estado == ESTADO_CERRADO:
                print(f"  TC #{tc_id}: ya Cerrado, se omite")
                resumen["skip_cerrado"] += 1
                continue

            print(f"  TC #{tc_id}:")
            if dry:
                for nombre in {n for n, _, _, _ in evidencia}:
                    print(f"     [dry-run] adjuntar {nombre}")
                print(f"     [dry-run] comentar + cerrar")
                continue

            ok_total = True
            for nombre, contenido in contenidos:
                nuevo_nombre = f"TC-{tc_id}-{nombre}"[:180]
                att_url = _subir_bytes(contenido, nuevo_nombre)
                if not att_url:
                    print(f"     [ERROR] no se pudo subir {nuevo_nombre}")
                    ok_total = False
                    continue
                ok_link = ado.vincular_attachment(tc_id, att_url, nuevo_nombre)
                print(f"     {'OK' if ok_link else 'ERROR'} adjunto: {nuevo_nombre}")
                ok_total = ok_total and ok_link

            ok_com = ado.comentar(tc_id, comentario)
            print(f"     {'OK' if ok_com else 'ERROR'} comentario")
            ok_est = ado.set_estado(tc_id, ESTADO_CERRADO)
            print(f"     {'OK' if ok_est else 'ERROR'} estado -> {ESTADO_CERRADO}")

            if ok_total and ok_com and ok_est:
                resumen["ok"] += 1
            else:
                resumen["error"] += 1

    print(f"\n{'='*72}")
    print("RESUMEN")
    print(f"{'='*72}")
    if dry:
        print("Dry-run completo. Para aplicar: py cerrar_flujos_criticos_masivo.py --apply")
    else:
        print(f"  TC cerrados OK      : {resumen['ok']}")
        print(f"  Ya estaban cerrados : {resumen['skip_cerrado']}")
        print(f"  Grupos sin evidencia: {resumen['sin_evidencia']}")
        print(f"  Errores             : {resumen['error']}")
    print()


if __name__ == "__main__":
    main()
