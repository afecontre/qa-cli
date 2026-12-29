# -*- coding: utf-8 -*-
"""
cierre_tc_1258904_y_levantar_impedimentos_20261229.py
 1) Evidencia y cierre del TC 1258904 (HT 1242647): error de infraestructura (5xx o timeout) clasificado como transitorio, sin notificar a
    SaludWeb y enviado al gestor de errores. Fuente: 3 corridas del 2026-12-28 con el servicio del Ministerio simulado (503, 500 y timeout)
    y los registros de gestor-errores-ms de cada id, mas el ciclo con el recurso presente en el store (registro SENT).
 2) Levanta el impedimento (Impedimento -> En pruebas) de la HT 1242648 y la HT 1242647 con un comentario, SOLO si todos sus TC estan
    Cerrados y el Bug 1362871 ya no esta Reabierto.
Por defecto es DRY-RUN. Con --aplicar escribe en ADO.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1258904_y_levantar_impedimentos_20261229.py [--aplicar]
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
import cierre_tcs_errores_20261204 as m  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import fila  # noqa: E402
import cierre_tc_1346386_bug_1355764_20261216 as previo  # noqa: E402  (reutiliza redactar y adjuntar)
from qa_core import ADO, Config  # noqa: E402

TC = 1258904
BUG = 1362871
HTS = [1242648, 1242647]
FECHA = "20261229"
MARCA = "Ejecución QA 2026-12-28 (Ministerio simulado) - error de infraestructura (503, 500 y timeout) clasificado como transitorio y enviado al gestor de errores"
MARCA_HT = "Levantamiento de impedimento QA 2026-12-29"
m.MARCA = MARCA
IMAGEN = "rda-medications-ms:Beta-Estable-d9bbc87ad88b93dc6377a9d21957e32ae77e4ab6"
SAL = os.path.join(RAIZ, "paquete_vicent", "output")
G28 = os.path.join(SAL, "casos_ht1242648_20261228")
G29 = os.path.join(SAL, "casos_ht1242647_20261229")
RUNS = [  # (etiqueta, corrida, id del MedicationRequest, registro de gestor-errores)
    ("503", "20261228_115321", "9fcfab03-2271-48a3-8d06-a5b4a36adbd2", os.path.join(G28, "log_gestor-errores-ms_9fcfab03-2271-48a3-8d06-a5b4a36adbd2.txt")),
    ("500", "20261228_160326", "e8e0724b-1b9c-4b23-84f3-621f827e888e", os.path.join(G29, "log_gestor-errores-ms_e8e0724b.txt")),
    ("timeout", "20261228_163350", "cef755c4-9fd5-44b7-a517-3c0231e9eb87", os.path.join(G29, "log_gestor-errores-ms_cef755c4.txt")),
]
CICLO_GR = os.path.join(G28, "ciclo_SENT_gestor-reintentos-ms_594c3c72-a776-4fa0-97e2-b7d2bae7ca4e.txt")
CICLO_RP = os.path.join(G28, "ciclo_SENT_micro_reproceso_594c3c72.txt")


def leer(p):
    return open(p, encoding="utf-8", errors="replace").read()


def eventos(lineas):
    for l in lineas:
        i = l.find("{")
        if i < 0:
            continue
        try:
            yield json.loads(l[i:])
        except ValueError:
            continue


def analizar(etq, corrida, rid, ruta_ge):
    c = os.path.join(m.SALIDA, corrida, "base_limpia")
    lineas = leer(os.path.join(c, "log_del_mensaje.txt")).splitlines()
    rec = json.load(open(os.path.join(c, "recurso_enviado.json"), encoding="utf-8"))
    if rec.get("id") != rid:
        raise SystemExit(f"[ABORTA] la corrida {corrida} no publico el recurso {rid}.")
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    texto = "\n".join(lineas).replace('\\"', '"')
    ev = list(eventos(lineas))
    ge = leer(ruta_ge)
    falla = next((e for e in ev if e.get("event_type") == "MinistrySendFailed"), {})
    return {
        "etq": etq, "corrida": corrida, "id": rid, "lineas": lineas, "pub": pub, "ge": ge, "ruta_ge": ruta_ge,
        "tecnico": falla.get("error_type") == "TECHNICAL_ERROR" and falla.get("status") == "FAILED_RETRY_LIMIT",
        "reintentos": sum(1 for e in ev if e.get("event_type") == "MinistrySendRetry"),
        "envios": len(re.findall(r"\[HTTP\] REQUEST POST \S*/medication/addressing", texto)),
        "saludweb": len(re.findall(r"SaludWeb publication confirmed|Notifying SaludWeb", texto)),
        "agot": re.search(r"Government retries exhausted, reporting to error manager: [^\"]*?reason=(\w+); attempts=(\d+)", texto),
        "cmd": "errores.recibidos" in texto,
        "ge_tec": "Procesando error recuperable TECHNICAL" in ge and "RDAMedicamentos-R4" in ge and f"bundleId:{rid}" in ge and "resourceType:MedicationRequest" in ge,
        "ge_pend": bool(re.search(r"con status: PENDING y retry_count: 0", ge)),
    }


def juntar(R, f):
    return "; ".join(f"{r['etq']}: {f(r)}" for r in R)


def filas_tc(R, gr, rp):
    sent = re.findall(r"Saved/Updated ErrorRetryControl: .*?status=(\w+), retryCount=(\d+)", gr)
    ok201 = bool(re.search(r"httpStatus=201, result=SUCCESS", rp.replace('\\"', '"')))
    return [
        fila("El micro clasifica el error de infraestructura como transitorio", "Evento de fallo con tipo TECHNICAL_ERROR tras agotar los reintentos",
             juntar(R, lambda r: f"{'TECHNICAL_ERROR' if r['tecnico'] else 'no aparece'} (causa {r['agot'].group(1) if r['agot'] else 'n/d'})"), all(r["tecnico"] for r in R)),
        fila("Registra en logs la trazabilidad de los intentos", "Un evento por reintento y un evento final del fallo",
             juntar(R, lambda r: f"{r['reintentos']} reintentos registrados, {r['envios']} envíos, attempts={r['agot'].group(2) if r['agot'] else 'n/d'}"),
             all(r["reintentos"] == 3 and r["envios"] == 4 and r["agot"] and r["agot"].group(2) == "4" for r in R)),
        fila("No notifica el error a SaludWeb por RabbitMQ", "Ninguna publicación a SaludWeb", juntar(R, lambda r: f"{r['saludweb']} publicaciones"), all(r["saludweb"] == 0 for r in R)),
        fila("Envía el mensaje al gestor de errores configurado para RDA-Medicamentos", "Comando al gestor y registro en el gestor como TECHNICAL, con el FHIR Store RDAMedicamentos-R4",
             juntar(R, lambda r: "comando enviado y recibido como TECHNICAL" if r["cmd"] and r["ge_tec"] else "no aparece"), all(r["cmd"] and r["ge_tec"] for r in R)),
        fila("Mantiene la relación entre el direccionamiento original y el error registrado", "bundleId del gestor = id del MedicationRequest, con resourceType MedicationRequest",
             juntar(R, lambda r: f"bundleId={r['id']}" if r["ge_tec"] else "no coincide"), all(r["ge_tec"] for r in R)),
        fila("Conserva la información necesaria para el reprocesamiento mediante los reintentos", "Registro PENDING con retry_count 0 en el control de reintentos",
             juntar(R, lambda r: "PENDING/0" if r["ge_pend"] else "no aparece"), all(r["ge_pend"] for r in R)),
        fila("El reprocesamiento con el recurso presente en el store se completa", "Registro SENT y reenvío aceptado (201)",
             f"registro {sent[-1][0]} con retryCount={sent[-1][1]}; reproceso HTTP 201" if sent else "no aparece",
             bool(sent) and sent[-1][0] == "SENT" and ok201,
             "Corrida aparte del 2026-12-28 con un recurso que existe en el store (MedicationRequest 594c3c72-a776-4fa0-97e2-b7d2bae7ca4e)."),
    ]


def comentario_ht(ado, ht, titulo, tcs, bug_estado):
    filas = "".join(f"<li>TC {i} - {html.escape(t)}: <b>{s}</b></li>" for i, t, s in tcs)
    return (f"<div><b>{MARCA_HT}</b> - HT {ht} - {html.escape(titulo)}</div><br>"
            "<div>El impedimento se había puesto por el Bug 1362871 (el mensaje se reentregaba en bucle cuando fallaba el envío al gestor de errores). "
            "QA verificó el ajuste el 2026-12-28 (comentario en el bug) y el bug ya no bloquea esta historia.</div><br>"
            f"<div><b>Casos de prueba de la historia:</b></div><ul>{filas}</ul>"
            "<div>Todos los casos están cerrados con su evidencia adjunta. Se levanta el impedimento: la HT pasa a «En pruebas» y queda lista para que el PO la certifique.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    R = [analizar(*x) for x in RUNS]
    gr, rp = leer(CICLO_GR), leer(CICLO_RP)
    filas = filas_tc(R, gr, rp)
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r2["url"].rsplit("/", 1)[-1] for r2 in w.get("relations", []) if r2["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    out = os.path.join(G29, time.strftime("%Y%m%d_%H%M%S") + "_tc1258904")
    os.makedirs(out, exist_ok=True)
    logs, todo = [], []
    for r in R:
        red = previo.redactar(r["lineas"])
        todo.append(red)
        ruta = os.path.join(out, f"Log_rda_medications_{r['etq']}_{r['corrida']}.txt")
        open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
        logs += [(ruta, os.path.basename(ruta)), (r["ruta_ge"], f"Log_gestor_errores_{r['etq']}_{FECHA}.txt")]
    if any(re.search(r"apikey|bearer |authorization", x, re.I) for red in todo for x in red) or any(re.search(r"apikey|bearer |authorization", r["ge"], re.I) for r in R):
        raise SystemExit("[ABORTA] algún log contiene algo parecido a una credencial.")
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, R[0]["pub"], filas, todo[0], ver)
    json.dump({"tc": TC, "titulo": titulo, "ht": ht, "resultado": ver, "imagen": IMAGEN,
               "corridas": [{"caso": r["etq"], "carpeta": r["corrida"], "mensaje": r["pub"]["messageId"], "medicationRequestId": r["id"]} for r in R],
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Ejecutado con el micro rda-medications-ms en el entorno QA, con el servicio del Ministerio simulado y configurado para responder 503, 500 y sin respuesta (timeout) "
             f"de forma persistente, imagen {IMAGEN.split(':')[-1][:24]}…. Mensajes: " + ", ".join(f"{r['etq']} {r['pub']['messageId']} (MedicationRequest {r['id']})" for r in R) + ". "
             "Se adjuntan los registros del micro y de gestor-errores-ms de cada corrida.")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:92]} -> {str(x[2])[:210]}")
    bug = ado.get_wi(BUG)["fields"]["System.State"]
    print(f"\nBug {BUG}: {bug}")
    plan = []
    for h in HTS:
        wh = ado.get_wi(h, relations=True)
        fh = wh["fields"]
        hijos = [int(r2["url"].rsplit("/", 1)[-1]) for r2 in wh.get("relations", []) if r2["rel"] == "System.LinkTypes.Hierarchy-Forward"]
        tcs = []
        for i in hijos:
            g = ado.get_wi(i)["fields"]
            if g["System.WorkItemType"] == "Caso de prueba":
                tcs.append((i, g["System.Title"], "Cerrado" if (i == TC and cierra) else g["System.State"]))
        pend = [t for t in tcs if t[2] != "Cerrado"]
        ok_ht = bool(tcs) and not pend and fh["System.State"] == "Impedimento"
        print(f"HT {h} [{fh['System.State']}] {fh['System.Title']}\n   TC: " + ", ".join(f"{i}={s}" for i, _, s in tcs)
              + f"\n   {'se levantaría el impedimento -> En pruebas' if ok_ht else 'NO se toca: ' + ('hay TC sin cerrar' if pend else 'no está en Impedimento')}")
        plan.append((h, fh["System.Title"], tcs, ok_ht))
    bug_ok = bug in ("Solucionado", "Cerrado")
    if not bug_ok:
        print(f"   Aviso: el Bug {BUG} sigue en {bug}; al aplicar, las HT NO se tocan hasta que cambie de estado (el TC sí se cierra).")
    ya_com = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) TC: se subirían {xl}, {js} y {len(logs)} logs + comentario" + (" + estado Cerrado" if cierra else "") + "; HT: comentario + estado En pruebas en las que cumplan.\nPara escribir en ADO: agregar --aplicar.")
        return
    if not ya_com:
        ya = {r2.get("attributes", {}).get("name"): r2["url"] for r2 in w.get("relations", []) if r2["rel"] == "AttachedFile"}
        adj = previo.adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs, ya)
        ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, intro, filas, ver, adj, cierra))
        print(f"   TC comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if cierra and ok_c and len(adj) == 2 + len(logs):
            print(f"   TC cierre: {'OK' if ado.set_estado(TC, 'Cerrado') else 'RECHAZADO por ADO'}")
    else:
        print("   TC OMITIDO: ya tiene el comentario de este lote.")
    print(f"   verificación TC: {ado.get_wi(TC)['fields']['System.State']}")
    if not bug_ok:
        return
    for h, tit, tcs, ok_ht in plan:
        if not ok_ht:
            continue
        if MARCA_HT in ado._req("GET", ado._wit(f"workItems/{h}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text:
            print(f"   HT {h} OMITIDA: ya tiene el comentario.")
            continue
        ok_c = ado.comentar(h, comentario_ht(ado, h, tit, tcs, bug))
        ok_e = ok_c and ado.set_estado(h, "En pruebas")
        print(f"   HT {h}: comentario {'OK' if ok_c else 'NO'} · estado {ado.get_wi(h)['fields']['System.State']}{'' if ok_e else ' (cambio de estado no aplicado)'}")


if __name__ == "__main__":
    main()
