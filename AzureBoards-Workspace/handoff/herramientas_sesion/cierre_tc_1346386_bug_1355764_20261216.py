# -*- coding: utf-8 -*-
"""
cierre_tc_1346386_bug_1355764_20261216.py - Evidencia y cierre del TC 1346386 (referencias desacopladas #identificador, HT 1242646)
y reprueba del Bug 1355764 (EAPB enviada acoplada cuando el Bundle del RDA no esta disponible).
Fuente: el log del micro (linea '[HTTP] REQUEST POST .../medication/addressing body=...') de las corridas del 2026-12-15 con el build nuevo.
Por defecto es DRY-RUN. Con --aplicar sube adjuntos, comenta y cierra el TC (solo si todas las validaciones PASAN) y el Bug.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cierre_tc_1346386_bug_1355764_20261216.py [--aplicar]
"""
import json
import os
import re
import sys
import time
import html

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import cierre_tcs_errores_20261204 as m  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

TC, BUG = 1346386, 1355764
FECHA = "20261216"
MARCA = "Ejecución QA 2026-12-16 (referencias desacopladas, build nuevo)"
m.MARCA = MARCA
RUNS = {
    "detalle404": ("20261215_142802", "Simulador: búsqueda 200 y detalle 404 (Bundle no disponible)"),
    "busqueda404": ("20261215_144828", "Simulador: búsqueda 404 (sin Composition)"),
    "sineapb": ("20261215_144907", "Simulador: detalle 200 sin la Organization de la EAPB"),
    "base": ("20261215_144947", "Simulador: detalle 200 con la EAPB (camino feliz)"),
    "real": ("20261215_160713", "Servicio real: búsqueda y detalle 200"),
}
SLOTS = [("Paciente", "#tipoDocumento-numeroDocumento", "#CC-1037600201"),
         ("Profesional Prescriptor", "#tipoDocumento-numeroDocumento", "#CC-71391945"),
         ("Organización IPS", "#codigoHabilitacion", "#0500104259"),
         ("EAPB", "#codigoEAPB", "#EPS010"),
         ("Gestor Farmacéutico", "#GFA-NIT", "#GFA-860007336")]
UUID_REF = re.compile(r"^(Patient|Practitioner|Organization)/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def carpeta(clave):
    return os.path.join(m.SALIDA, RUNS[clave][0], "base_limpia")


def cargar(clave):
    c = carpeta(clave)
    lineas = open(os.path.join(c, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(c, "publicacion.json"), encoding="utf-8"))
    entrada = json.load(open(os.path.join(c, "recurso_enviado.json"), encoding="utf-8"))
    return lineas, pub, entrada


def cuerpo_envio(lineas):
    """Body que el micro registra al enviar el addressing al gobierno (None si no aparece)."""
    for l in lineas:
        if "REQUEST POST" in l and "/medication/addressing" in l:
            try:
                msg = json.loads(l.split(" ", 1)[1])["message"]
                return json.loads(msg[msg.find("body=") + 5:])
            except (ValueError, KeyError):
                return None
    return None


def slots(b):
    """Los 5 recursos referenciados de un MedicationRequestAddressing (o {} si falta el body)."""
    if not b:
        return {}
    sup = {s.get("id"): s for s in b.get("supportingInformation", [])}
    return {"Paciente": b.get("subject"), "Profesional Prescriptor": sup.get("PrescriberPractitioner"),
            "Organización IPS": sup.get("CareDeliveryOrganization"), "EAPB": b.get("requester"),
            "Gestor Farmacéutico": (b.get("dispenseRequest") or {}).get("performer")}


def ref(o):
    return (o or {}).get("reference", "(sin reference)")


def mismos_datos(salida, entrada):
    """type, identifier.value y display de la salida iguales a los de SaludWeb (entrada)."""
    r = []
    for n in (x[0] for x in SLOTS):
        o, i = salida.get(n) or {}, entrada.get(n) or {}
        ok = (o.get("type") == i.get("type") and (o.get("identifier") or {}).get("value") == (i.get("identifier") or {}).get("value")
              and o.get("display") == i.get("display"))
        r.append((n, ok))
    return r


def redactar(lineas):
    """Log para adjuntar: omite los payloads FHIR y los bodies HTTP (datos de paciente/prescriptor); conserva las referencias enviadas."""
    out = []
    for l in Log(lineas).redactado():
        if "[HTTP] REQUEST" in l or "[HTTP] RESPONSE" in l:
            try:
                ts, js = l.split(" ", 1)
                j = json.loads(js)
                msg = j.get("message", "")
                i = msg.find("body=")
                if i >= 0:
                    nota = "body=[omitido en esta evidencia]"
                    if "REQUEST POST" in msg and "/medication/addressing" in msg:
                        try:
                            nota = "body=[omitido en esta evidencia; referencias enviadas: " + ", ".join(
                                f"{k}={ref(v)}" for k, v in slots(json.loads(msg[i + 5:])).items()) + "]"
                        except ValueError:
                            pass
                    j["message"] = msg[:i] + nota
                    l = ts + " " + json.dumps(j, ensure_ascii=False)
            except ValueError:
                pass
        out.append(l)
    return out


def armar_filas():
    la, pa, ea = cargar("detalle404")
    lr, pr, er = cargar("real")
    sa, sr = slots(cuerpo_envio(la)), slots(cuerpo_envio(lr))
    ent_a, ent_r = slots(ea), slots(er)
    built_a = Log(la).buscar("MedicationRequestAddressing built") or ""
    envio_a = Log(la).buscar("Sending MedicationRequestAddressing to government") or ""
    filas = []
    for nombre, formato, ejemplo in SLOTS:
        filas.append(fila(f"{nombre}: la referencia no resuelta se construye con el formato {formato}", f'reference = "{ejemplo}"',
                          ref(sa.get(nombre)), ref(sa.get(nombre)) == ejemplo,
                          "Corrida con el simulador (búsqueda 200, detalle 404): el micro no tiene Bundle y desacopla todas las referencias. "
                          "Fuente: línea 'REQUEST POST .../medication/addressing' del log del micro." if nombre == "Paciente" else ""))
    filas.append(fila("El recurso se marca internamente como desacoplado", "mode=DECOUPLED al construir y al enviar",
                      ("built: mode=DECOUPLED" if "mode=DECOUPLED" in built_a else "built: sin mode=DECOUPLED") + " | " +
                      ("envío: mode=DECOUPLED" if "mode=DECOUPLED" in envio_a else "envío: sin mode=DECOUPLED"),
                      "mode=DECOUPLED" in built_a and "mode=DECOUPLED" in envio_a))
    res = {n: ref(sr.get(n)) for n in ("Paciente", "Profesional Prescriptor", "EAPB")}
    filas.append(fila("Las referencias que sí se resolvieron incluyen el ID FHIR gubernamental completo", 'Tipo/uuid, por ejemplo "Organization/uuid-gubernamental"',
                      "; ".join(f"{k}: {v}" for k, v in res.items()), all(UUID_REF.match(v) for v in res.values()),
                      "Corrida con el servicio real: el Bundle trae al paciente, al profesional y a la EAPB."))
    sin = {n: ref(sr.get(n)) for n in ("Organización IPS", "Gestor Farmacéutico")}
    filas.append(fila("En un mismo mensaje conviven referencias resueltas y no resueltas (#identificador)", "Las que el Bundle no trae salen con #identificador",
                      "; ".join(f"{k}: {v}" for k, v in sin.items()), sin["Organización IPS"] == "#0500104259" and sin["Gestor Farmacéutico"] == "#GFA-860007336"))
    for etiqueta, sal, ent in (("modo desacoplado (simulador)", sa, ent_a), ("modo mixto (servicio real)", sr, ent_r)):
        comp = mismos_datos(sal, ent)
        malos = [n for n, ok in comp if not ok]
        filas.append(fila(f"type, identifier y display de cada referencia con los datos originales de SaludWeb, {etiqueta}",
                          "type, identifier.value y display iguales a los del mensaje publicado",
                          "iguales en las 5 referencias" if not malos else "difieren en: " + ", ".join(malos), not malos))
    return filas, (la, pa), (lr, pr)


def filas_eapb():
    """Una fila por escenario del bug: requester.reference que el micro envio."""
    esperado = {"detalle404": ("#EPS010", "desacoplada"), "busqueda404": ("#EPS010", "desacoplada"), "sineapb": ("#EPS010", "desacoplada"),
                "base": (None, "acoplada"), "real": (None, "acoplada")}
    r = []
    for k, (corrida, titulo) in RUNS.items():
        lineas, pub, _ = cargar(k)
        v = ref(slots(cuerpo_envio(lineas)).get("EAPB"))
        exp, modo = esperado[k]
        ok = (v == exp) if exp else bool(UUID_REF.match(v) and v.startswith("Organization/"))
        r.append((k, corrida, titulo, pub, v, modo, ok))
    return r


def comentario_bug(filas, adj):
    trs = "".join(f'<tr style="background:#{"C6EFCE" if ok else "FFC7CE"}"><td>{html.escape(t)}</td><td>{c}</td><td>{p["messageId"]}</td>'
                  f'<td>{html.escape(v)}</td><td>{modo}</td><td><b>{"PASA" if ok else "FALLA"}</b></td></tr>' for _, c, t, p, v, modo, ok in filas)
    links = " · ".join(f'<a href="{u}">{html.escape(n)}</a>' for n, u in adj) if adj else "(se adjuntan al aplicar)"
    return (f"<div><b>{MARCA} - Bug {BUG}</b>: reprueba de la corrección.</div>"
            "<div>Se probó con el micro rda-medications-ms (build nuevo) en QA, paciente CC 1037600201, EPS010. La evidencia sale de la línea "
            "«REQUEST POST .../medication/addressing» del log del micro, que muestra la referencia que se envía en <i>requester</i>. "
            "Los escenarios del Bundle no disponible o sin la Organization de la EAPB se probaron con un simulador del servicio gubernamental; "
            "el camino con Bundle completo se probó también con el servicio real.</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse"><tr style="background:#1F4E78;color:#FFFFFF">'
            "<th>Escenario</th><th>Corrida</th><th>Mensaje</th><th>requester.reference enviado</th><th>EAPB</th><th>Resultado</th></tr>"
            f"{trs}</table><br>"
            "<div>Con el Bundle no disponible o sin la Organization de la EAPB, la EAPB ya sale desacoplada (#EPS010) con los datos originales de SaludWeb; "
            "con el Bundle completo sigue saliendo acoplada con el ID gubernamental, sin regresión.</div>"
            f"<div>Evidencia adjunta: {links}</div>")


def adjuntar(ado, wid, archivos, previos):
    adj = []
    for ruta, nombre in archivos:
        if nombre in previos:
            adj.append((nombre, previos[nombre]))
            continue
        url = ado.subir_attachment(ruta, nombre)
        ok = bool(url) and ado.vincular_attachment(wid, url, nombre)
        print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
        if ok:
            adj.append((nombre, url))
    return adj


def main():
    aplicar = "--aplicar" in sys.argv
    filas, (la, pa), (lr, pr) = armar_filas()
    eapb = filas_eapb()
    ado = ADO(Config())
    w = ado.get_wi(TC, relations=True)
    titulo, estado = w["fields"]["System.Title"], w["fields"]["System.State"]
    padre = next((r["url"].rsplit("/", 1)[-1] for r in w.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Reverse"), None)
    ht = f"HT {padre} - {ado.get_wi(int(padre))['fields']['System.Title']}" if padre else "HT sin identificar"
    ver = base.veredicto(filas)
    cierra = ver == "EXITOSO"
    bug_ok = all(x[6] for x in eapb)
    wb = ado.get_wi(BUG, relations=True)
    out = os.path.join(RAIZ, "paquete_vicent", "output", "casos_ht1242646_" + FECHA, time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    # logs redactados (uno por escenario) y comprobacion de que no quedan credenciales
    logs = []
    for k in RUNS:
        lineas, _, _ = cargar(k)
        if k == "real":
            # la validacion de este TC termina al enviar el addressing; lo posterior (rechazo del Ministerio y reentregas) es de otro tema
            corte = next(i for i, x in enumerate(lineas) if "REQUEST POST" in x and "/medication/addressing" in x)
            lineas = lineas[:corte + 1]
        red = redactar(lineas)
        if k == "real":
            red.append("[log recortado en el envío al gobierno: lo posterior no forma parte de la validación de este caso de prueba]")
        if any(re.search(r"apikey|bearer |authorization", x, re.I) for x in red):
            raise SystemExit(f"[ABORTA] el log de '{k}' contiene algo parecido a una credencial; revisar antes de adjuntar.")
        ruta = os.path.join(out, f"Log_rda_medications_{k}_{RUNS[k][0]}.txt")
        open(ruta, "w", encoding="utf-8").write("\n".join(red) + "\n")
        logs.append((ruta, os.path.basename(ruta)))
    xl, js = f"Evidencia_TC_{TC}_{FECHA}.xlsx", f"TC_{TC}_{FECHA}.json"
    base.guardar_xlsx(os.path.join(out, xl), TC, titulo, ht, pa, filas, redactar(la), ver)
    json.dump({"tc": TC, "bug": BUG, "titulo": titulo, "ht": ht, "resultado": ver,
               "corridas": {k: {"carpeta": v[0], "escenario": v[1]} for k, v in RUNS.items()},
               "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas],
               "eapb_por_escenario": [{"escenario": t, "corrida": c, "mensaje": p["messageId"], "requester.reference": v, "eapb": modo, "resultado": "PASA" if ok else "FALLA"}
                                      for _, c, t, p, v, modo, ok in eapb]},
              open(os.path.join(out, js), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    intro = ("Ejecutado con el micro rda-medications-ms (build nuevo) en el entorno QA (paciente CC 1037600201, EPS010). Los escenarios sin Bundle se probaron con un "
             "simulador del servicio gubernamental (mensaje " + pa["messageId"] + ", " + pa["publicado_cot"] + " COT); la combinación de referencias resueltas y no resueltas "
             "se probó con el servicio real (mensaje " + pr["messageId"] + ", " + pr["publicado_cot"] + " COT).")
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {out}\n")
    print(f"TC {TC} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · {'pasaría a Cerrado' if cierra else 'NO se cierra'}")
    for x in filas:
        print(f"   {x[3]:<7} {x[0][:110]} -> {str(x[2])[:140]}")
    print(f"\nBug {BUG} [{wb['fields']['System.State']}] {wb['fields']['System.Title']}\n   reprueba: {'PASA en los 5 escenarios' if bug_ok else 'HAY FALLAS'}")
    for _, c, t, p, v, modo, ok in eapb:
        print(f"   {'PASA' if ok else 'FALLA':<7} {t} ({c}) -> requester.reference={v} [{modo}]")
    coment_tc = MARCA in ado._req("GET", ado._wit(f"workItems/{TC}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    coment_bug = MARCA in ado._req("GET", ado._wit(f"workItems/{BUG}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
    if not aplicar:
        print(f"\n   (dry-run) TC: se subirían {xl}, {js} y {len(logs)} logs + comentario" + (" + estado Cerrado" if cierra else "") +
              f"\n   (dry-run) Bug: se subirían {js} y 2 logs (detalle 404 y camino feliz) + comentario" + (" + estado Cerrado" if bug_ok else "") +
              "\nPara escribir en ADO: agregar --aplicar.")
        return
    # TC
    if coment_tc:
        print("   TC OMITIDO: ya tiene el comentario de este lote.")
    else:
        ya = {r.get("attributes", {}).get("name"): r["url"] for r in w.get("relations", []) if r["rel"] == "AttachedFile"}
        adj = adjuntar(ado, TC, [(os.path.join(out, xl), xl), (os.path.join(out, js), js)] + logs, ya)
        ok_c = ado.comentar(TC, m.comentario(TC, titulo, ht, intro, filas, ver, adj, cierra))
        print(f"   TC comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if cierra and ok_c and len(adj) == 2 + len(logs):
            ado.set_estado(TC, "Cerrado")
        w = ado.get_wi(TC, relations=True)
        print(f"   TC verificación: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    # Bug
    if coment_bug:
        print("   Bug OMITIDO: ya tiene el comentario de este lote.")
    else:
        ya = {r.get("attributes", {}).get("name"): r["url"] for r in wb.get("relations", []) if r["rel"] == "AttachedFile"}
        sel = [(os.path.join(out, js), js)] + [x for x in logs if "_detalle404_" in x[1] or "_base_" in x[1]]
        adj = adjuntar(ado, BUG, sel, ya)
        ok_c = ado.comentar(BUG, comentario_bug(eapb, adj))
        print(f"   Bug comentario: {'OK' if ok_c else 'NO PUBLICADO'}")
        if bug_ok and ok_c and len(adj) == len(sel):
            try:
                ado.set_estado(BUG, "Cerrado")
            except Exception as e:  # noqa: BLE001
                print(f"   Bug: no se pudo pasar a Cerrado ({str(e)[:150]})")
        wb = ado.get_wi(BUG, relations=True)
        print(f"   Bug verificación: {wb['fields']['System.State']} · {sum(1 for r in wb.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")


if __name__ == "__main__":
    main()
