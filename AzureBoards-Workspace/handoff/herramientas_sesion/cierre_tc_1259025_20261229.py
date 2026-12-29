"""Ejecucion y cierre del TC 1259025 (Almacenamiento de los mensajes de error con el id del recurso en la Dead Letter Queue).

HT 1242767 - HT - Ajuste a envio de errores a Gestor de errores para DeadLetter (criterio ajustado el 2026-12-29).
Evidencia: lectura (solo lectura) del bucket de deadletter de QA con la sesion gcloud del usuario. Solo se guarda la ESTRUCTURA de cada
objeto (nombre, tamano, fecha, claves, ids, tipo de issue), nunca el texto del mensaje del Ministerio.
Por defecto es DRY-RUN. Con --aplicar adjunta Excel + JSON, comenta y cierra el TC si todas las validaciones pasan.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1259025_20261229.py [--aplicar]
"""
import html
import json
import os
import subprocess
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import fila  # noqa: E402
import cierre_tc_1346386_bug_1355764_20261216 as previo  # noqa: E402  (reutiliza adjuntar)
from qa_core import ADO, Config  # noqa: E402

TC = 1259025
FECHA = "20261229"
MARCA = "Ejecución QA 2026-12-29 - almacenamiento de los mensajes de error en la Dead Letter Queue"
BUCKET = "gcp-interoperabilidad-ws1-rda-medicamentos-deadletter-qa"
GCLOUD = os.path.expandvars(r"%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd")
SALIDA = os.path.join(RAIZ, "paquete_vicent", "output", "04_casos_bundle")
# Corridas de QA que originaron cada objeto (error de negocio 400): carpeta -> descripcion
CORRIDAS = {
    "20261223_164644": "23-dic, servicio real, 400 de negocio",
    "20261228_110442": "28-dic, simulador del Ministerio (envio-400)",
    "20261228_155319": "28-dic, servicio real, 400 err-000",
}


def gcloud(*args):
    r = subprocess.run([GCLOUD, *args], capture_output=True, text=True, encoding="utf-8", timeout=90)
    if r.returncode != 0:
        raise SystemExit(f"[ABORTA] gcloud falló ({' '.join(args[:3])}…): {r.stderr.strip()[:200]} -> ¿hace falta 'gcloud auth login'?")
    return r.stdout


def id_de_corrida(carpeta):
    ruta = os.path.join(SALIDA, carpeta, "base_limpia", "recurso_enviado.json")
    try:
        return json.load(open(ruta, encoding="utf-8")).get("id")
    except (OSError, ValueError):
        return None


def leer_bucket():
    info = gcloud("storage", "buckets", "describe", f"gs://{BUCKET}", "--format=json")
    b = json.loads(info)
    objetos = []
    for ln in gcloud("storage", "ls", "-l", f"gs://{BUCKET}/").splitlines():
        p = ln.split()
        if len(p) == 3 and p[2].endswith(".json"):
            nombre = p[2].rsplit("/", 1)[1]
            d = json.loads(gcloud("storage", "cat", p[2]))
            md = d.get("metadata") or {}
            objetos.append({
                "objeto": nombre, "tamano_bytes": int(p[0]), "actualizado_utc": p[1],
                "claves": list(d.keys()), "origin": d.get("origin"), "bundleId": md.get("bundleId"),
                "correlationId": d.get("correlationId"), "dateTime": d.get("dateTime"),
                "issues_tipos": [i.get("type") for i in d.get("issues") or []],
                "tiene_message": bool(d.get("message")),
            })
    return b, objetos


def comentario(titulo, ht, filas, ver, adj, cierra):
    trs = "".join(f'<tr style="background:#{base.COLOR[f[3]]}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
                  f'<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in filas)
    notas = "".join(f"<li>{html.escape(f[4])}</li>" for f in filas if f[4])
    links = " · ".join(f'<a href="{u}">{html.escape(nm)}</a>' for nm, u in adj) if adj else "(se adjuntan al aplicar)"
    return (f"<div><b>{MARCA} - TC {TC}</b>: {html.escape(titulo)} → <b>{ver}</b></div>"
            f"<div>{html.escape(ht)}. Revisión de solo lectura del bucket de deadletter de QA (gs://{BUCKET}) con la cuenta del usuario de QA, "
            "contra los criterios ajustados el 2026-12-29. Se registra la estructura de los objetos, no el texto de los mensajes del Ministerio.</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse"><tr style="background:#1F4E78;color:#FFFFFF">'
            "<th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>"
            f"{trs}</table><br>" + (f"<div><b>Notas:</b></div><ul>{notas}</ul>" if notas else "")
            + f"<div>{'TC pasa a «Cerrado».' if cierra else 'El TC no se cierra: hay validaciones sin pasar.'}</div>"
            f"<div>Evidencia adjunta: {links}</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    bucket, objs = leer_bucket()
    ids_qa = {c: id_de_corrida(c) for c in CORRIDAS}
    por_id = {o["bundleId"]: o for o in objs}
    cruce = []
    for c, i in ids_qa.items():
        o = por_id.get(i)
        nombre_ok = bool(o) and o["objeto"].startswith(i + "_")
        cruce.append((c, i, o, nombre_ok and o["bundleId"] == i))
    todos = all(x[3] for x in cruce) and len(cruce) == len(CORRIDAS)
    filas = [
        fila("Existe una DLQ (Cloud Storage Bucket) para los MedicationRequestAddressing fallidos",
             "Bucket de deadletter de RDA Medicamentos en QA",
             f"gs://{BUCKET} · ubicación {bucket.get('location')} · clase {bucket.get('storage_class') or bucket.get('default_storage_class')} · {len(objs)} objetos",
             bucket.get("name") == BUCKET and len(objs) > 0),
        fila("La DLQ almacena los mensajes de los errores con el id del recurso MedicationRequestAddressing",
             "Un objeto por cada error de negocio, con el id del recurso",
             "; ".join(f"{i[:8]}… → {o['objeto'][:8]}…{o['objeto'][-26:]} (bundleId={o['bundleId'][:8]}…, {o['tamano_bytes']} B)" if o else f"{i[:8]}… → sin objeto" for _, i, o, _ in cruce),
             todos, f"Se cruzaron las {len(CORRIDAS)} corridas de QA con error 400 contra el bucket: {', '.join(f'{c} ({d})' for c, d in CORRIDAS.items())}."),
        fila("El objeto almacenado se puede identificar por el id del recurso", "Nombre del objeto y metadata.bundleId = id del recurso",
             f"{sum(1 for x in cruce if x[3])}/{len(cruce)} objetos: nombre «<id>_<fecha>.json» y metadata.bundleId igual al id publicado",
             todos),
        fila("El objeto trae el error y su trazabilidad", "Detalle del error, origen y correlationId",
             "; ".join(f"claves={o['claves']}, origin={o['origin']}, issues={o['issues_tipos']}" for _, _, o, _ in cruce[:1] if o)
             + f" (los {len(objs)} objetos tienen las mismas claves)" if len({tuple(o['claves']) for o in objs}) == 1 else "estructura distinta entre objetos",
             len({tuple(o["claves"]) for o in objs}) == 1 and all(o["issues_tipos"] == ["BUSINESS"] for o in objs),
             "Los tres objetos están tipificados BUSINESS, como se espera para errores 4xx."),
        fila("La infraestructura se configura según la configuración del gestor de reintentos", "Bucket tomado de la configuración del gestor",
             "QA no puede ver la configuración del gestor de errores; solo se comprueba que el bucket existe y recibe objetos",
             False, "Informativo: el nombre del bucket sale de la configuración del gestor, que no es consultable con la cuenta de QA.", estado="INFO"),
    ]
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242767_" + FECHA, time.strftime("%Y%m%d_%H%M%S") + "_tc1259025")
    os.makedirs(out, exist_ok=True)
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    ahora = time.strftime("%Y-%m-%d %H:%M:%S")
    pub = {"messageId": "n/a (revisión del bucket)", "publicado_cot": ahora, "publicado_utc": "consulta del bucket"}
    resumen = [f"{o['objeto']} | {o['tamano_bytes']} B | {o['actualizado_utc']} | bundleId={o['bundleId']} | issues={o['issues_tipos']}" for o in objs]
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pub, filas, resumen, ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "bucket": f"gs://{BUCKET}", "objetos": objs,
               "cruce_con_corridas_de_qa": [{"corrida": c, "descripcion": CORRIDAS[c], "id_publicado": i, "objeto": (o or {}).get("objeto"), "coincide": ok} for c, i, o, ok in cruce],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<9} {x[0][:90]} -> {str(x[2])[:260]}")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) se subirían {xl} y {js} + comentario" + (" + estado Cerrado" if cierra else "") + "\nPara escribir en ADO: agregar --aplicar.")
        return
    if ya_com:
        print("   OMITIDO: ya tiene el comentario de este lote.")
        return
    ya = {r2.get("attributes", {}).get("name"): r2["url"] for r2 in w.get("relations", []) if r2["rel"] == "AttachedFile"}
    adj = previo.adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)], ya)
    ok_c = ado.comentar(TC, comentario(titulo, ht, filas, ver, adj, cierra))
    print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
    if cierra and ok_c and len(adj) == 2:
        print(f"   TC -> Cerrado: {'OK' if ado.set_estado(TC, 'Cerrado') else 'RECHAZADO por ADO'}")
    w = ado.get_wi(TC, relations=True)
    print(f"   verificación: {w['fields']['System.State']} · {sum(1 for r2 in w.get('relations', []) if r2['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
