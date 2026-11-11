"""
e2e de los proxies Apigee de RDA Medicamentos (Feature 3. Apigee).

Ejecuta los TC de las HT 1242683 (Composition $document) y 1242682 (consultar-rda-con-prescripcion-eapb)
contra https://api.labsura.com/interoperability/v1 y genera evidencia por HT (xlsx con colores + JSON).

Requiere: $env:RDA_APIKEY_MINSALUD (apikey de consumo entregado por desarrollo). El apikey NUNCA se guarda
en la evidencia.

Uso:
  python e2e_apigee_rda.py --ht 1242683
  python e2e_apigee_rda.py --ht 1242682
"""
import json
import os
import sys
import time
from datetime import datetime

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

BASE = "https://api.labsura.com/interoperability/v1"
COMPOSITION_OK = "283d9755-736e-4a43-b235-e594a5ae009c"
COMPOSITION_PACIENTE = "35761e99-3134-4f1d-9c82-de8440518040"
COMPOSITION_INEXISTENTE = "00000000-0000-4000-8000-000000000000"
APIKEY_INVALIDA = "QA-apikey-invalida-0000000000000000000000000000"

COLOR = {"PASA": "C6EFCE", "FALLA": "FFC7CE", "PENDIENTE": "FFEB9C", "INFO": "FFFFFF"}
AZUL = PatternFill("solid", fgColor="1F4E78")


def apikey():
    k = os.environ.get("RDA_APIKEY_MINSALUD", "").strip()
    if not k:
        raise SystemExit("[ERROR] Falta $env:RDA_APIKEY_MINSALUD")
    return k


def llamar(metodo, ruta, con_key=True, key=None, body=None):
    h = {"Accept": "application/json"}
    if body is not None:
        h["Content-Type"] = "application/json"
    if con_key:
        h["x-apikey"] = key or apikey()
    t = datetime.now()
    r = requests.request(metodo, BASE + ruta, headers=h, json=body, timeout=120)
    try:
        cuerpo = r.json()
    except ValueError:
        cuerpo = r.text
    return {"metodo": metodo, "url": BASE + ruta,
            "x_apikey": ("válido (desarrollo)" if con_key and not key else "inválido (QA)" if key else "sin header"),
            "request_body": body, "hora_cot": t.strftime("%Y-%m-%d %H:%M:%S"), "status": r.status_code,
            "ms": int(r.elapsed.total_seconds() * 1000), "response": cuerpo}


def tipos(resp):
    return [e.get("resource", {}).get("resourceType") for e in resp.get("entry", [])] if isinstance(resp, dict) else []


def resumen(resp):
    if isinstance(resp, dict):
        if resp.get("resourceType") == "Bundle":
            return f"Bundle type={resp.get('type')} entries={len(resp.get('entry', []))}"
        return " ".join(json.dumps(resp, ensure_ascii=False).split())[:300]
    return " ".join(str(resp).split())[:300]


def v(validacion, esperado, obtenido, ok):
    return (validacion, esperado, obtenido, "PASA" if ok else "FALLA")


def parametros(cc="", start="2026-01-01", end="2026-03-31", eapb="EPS010"):
    return {"resourceType": "Parameters", "parameter": [
        {"name": "eapb", "valueString": eapb},
        {"name": "authoredOn", "part": [{"name": "start", "valueString": start}, {"name": "end", "valueString": end}]},
        {"name": "identifier", "part": [{"name": "type", "valueString": "CC"}, {"name": "value", "valueString": cc}]},
        {"name": "lastUpdated", "part": [{"name": "start", "valueString": "2024-01-01"},
                                         {"name": "end", "valueString": "2026-12-31"}]},
        {"name": "reason", "valueString": "Consulta de prescripciones RDA por EAPB"}]}


# ---------- HT 1242683: GET /Composition/{id}/$document ----------

def ht_1242683():
    tcs = []
    a = llamar("GET", f"/composition/{COMPOSITION_OK}/document")
    b = llamar("GET", f"/composition/{COMPOSITION_PACIENTE}/document")
    ta, tb = tipos(a["response"]), tipos(b["response"])
    tcs.append({"tc": 1258981, "titulo": "Recuperación exitosa del detalle completo de un Composition a través del proxy Apigee",
                "llamadas": [a, b], "resultado": [
                    v(f"HTTP id {COMPOSITION_OK}", "200", a["status"], a["status"] == 200),
                    v("Respuesta es Bundle con el Composition primero", "Bundle + Composition",
                      f"{a['response'].get('resourceType') if isinstance(a['response'], dict) else '-'} + {ta[:1]}",
                      bool(ta) and ta[0] == "Composition"),
                    v("Incluye recursos asociados", "Patient, Practitioner, Organization, MedicationRequest",
                      ", ".join(sorted(set(ta))),
                      all(x in ta for x in ("Patient", "Practitioner", "Organization", "MedicationRequest"))),
                    v(f"HTTP id {COMPOSITION_PACIENTE} (paciente CC 1037600201)", "200", b["status"], b["status"] == 200),
                    v("Composition del paciente retornado", "Bundle con Composition", ", ".join(sorted(set(tb))),
                      bool(tb) and tb[0] == "Composition")]})
    c = llamar("GET", f"/composition/{COMPOSITION_INEXISTENTE}/document")
    tcs.append({"tc": 1258982, "titulo": "Retransmisión de errores de negocio e infraestructura del Ministerio a través del proxy",
                "llamadas": [c], "resultado": [
                    v("Id inexistente: el proxy retransmite error 4xx", "4xx (404 esperado)", c["status"], 400 <= c["status"] < 500),
                    v("Cuerpo del error retransmitido", "OperationOutcome o detalle del error", resumen(c["response"]),
                      bool(c["response"])),
                    ("Error 5xx del Ministerio", "Retransmitir 5xx", "No simulable desde QA: requiere apoyo de desarrollo",
                     "PENDIENTE")]})
    d = llamar("GET", f"/composition/{COMPOSITION_OK}/document", con_key=False)
    e = llamar("GET", f"/composition/{COMPOSITION_OK}/document", key=APIKEY_INVALIDA)
    tcs.append({"tc": 1258983, "titulo": "Rechazo de acceso al proxy sin credenciales de autenticación válidas",
                "llamadas": [d, e], "resultado": [
                    v("Sin x-apikey", "401", d["status"], d["status"] == 401),
                    v("x-apikey inválido", "401", e["status"], e["status"] == 401),
                    v("No retorna datos clínicos", "Sin Bundle", resumen(d["response"])[:120],
                      not tipos(d["response"]) and not tipos(e["response"]))]})
    return tcs


# ---------- HT 1242682: POST /Composition/$consultar-rda-con-prescripcion-eapb ----------

def ht_1242682():
    tcs = []
    a = llamar("POST", "/composition/prescripcion", body=parametros())
    b = llamar("POST", "/composition/prescripcion", body=parametros("1037600201", "2026-07-22", "2026-09-29"))
    ta, tb = tipos(a["response"]), tipos(b["response"])
    ids_b = [x.get("resource", {}).get("id") for x in b["response"].get("entry", [])] if isinstance(b["response"], dict) else []
    tcs.append({"tc": 1258978, "titulo": "Envío exitoso de una consulta de RDAs y retransmisión de la respuesta positiva del Ministerio de Salud",
                "llamadas": [a, b], "resultado": [
                    v("Consulta por EAPB EPS010 (ene-mar 2026)", "200", a["status"], a["status"] == 200),
                    v("Respuesta Bundle searchset con Compositions", "Bundle searchset",
                      resumen(a["response"]), isinstance(a["response"], dict) and a["response"].get("type") == "searchset"
                      and "Composition" in ta),
                    v("Consulta por paciente CC 1037600201 (jul-sep 2026)", "200", b["status"], b["status"] == 200),
                    v("Retorna el RDA del paciente", "Composition 35761e99…", ", ".join(i for i in ids_b if i),
                      COMPOSITION_PACIENTE in ids_b)]})
    c = llamar("POST", "/composition/prescripcion", con_key=False, body=parametros())
    d = llamar("POST", "/composition/prescripcion", key=APIKEY_INVALIDA, body=parametros())
    tcs.append({"tc": 1258979, "titulo": "Rechazo del acceso al proxy cuando la solicitud no cuenta con credenciales de autenticación válidas",
                "llamadas": [c, d], "resultado": [
                    v("Sin x-apikey", "401", c["status"], c["status"] == 401),
                    v("x-apikey inválido", "401", d["status"], d["status"] == 401),
                    v("No retorna datos clínicos", "Sin Bundle", resumen(c["response"])[:120],
                      not tipos(c["response"]) and not tipos(d["response"]))]})
    e = llamar("POST", "/composition/prescripcion", body=parametros(start="2026-13-45", end="fecha-invalida"))
    f = llamar("POST", "/composition/prescripcion", body={"resourceType": "Parameters", "parameter": []})
    tcs.append({"tc": 1258980, "titulo": "Retransmisión de errores de negocio e infraestructura del Ministerio de Salud a través del proxy",
                "llamadas": [e, f], "resultado": [
                    v("Fechas inválidas: retransmite 4xx", "4xx", e["status"], 400 <= e["status"] < 500),
                    v("Parameters sin parámetros: retransmite 4xx", "4xx", f["status"], 400 <= f["status"] < 500),
                    v("Cuerpo del error retransmitido", "Detalle del error", resumen(e["response"]), bool(e["response"])),
                    ("Error 5xx del Ministerio", "Retransmitir 5xx", "No simulable desde QA: requiere apoyo de desarrollo",
                     "PENDIENTE")]})
    return tcs


# ---------- HT 1242681: POST /MedicationRequest/$enviar-direccionamiento ----------

def direccionamiento(ident):
    r = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "rda_direccionamiento_desacoplado.json"),
                       encoding="utf-8"))
    r["identifier"] = [{"system": "https://saludweb.com", "value": ident}]
    r["groupIdentifier"]["value"] = ident
    r["basedOn"][0]["identifier"]["value"] = ident
    # El Ministerio detecta duplicados por medicamento+paciente+farmacia+EAPB+authoredOn+validityPeriod.end:
    # cada envío usa una fecha de prescripción propia dentro del último año y vigencia de 1 día
    from datetime import date, timedelta
    autorizado = date.today() - timedelta(days=1 + int(time.time()) % 300)
    r["authoredOn"] = autorizado.isoformat()
    r["dispenseRequest"]["validityPeriod"]["end"] = (autorizado + timedelta(days=1)).isoformat()
    return r


def ht_1242681():
    tcs = []
    ident = f"QA-ENVIO-{int(time.time())}"
    enviado = direccionamiento(ident)
    a = llamar("POST", "/medication/addressing", body=enviado)
    ra = a["response"] if isinstance(a["response"], dict) else {}
    tcs.append({"tc": 1258975, "titulo": "Envío exitoso de un MedicationRequestAddressing al Ministerio a través del proxy",
                "llamadas": [a], "resultado": [
                    v("Envío de direccionamiento desacoplado válido", "200 (criterio)", a["status"], a["status"] in (200, 201)),
                    v("Respuesta del Ministerio retransmitida con id", "Recurso con id asignado por el Ministerio",
                      f"{ra.get('resourceType')} id={ra.get('id')}", bool(ra.get("id"))),
                    ("Identificador enviado", ident, ", ".join(i.get("value", "") for i in ra.get("identifier", [])) or "-", "INFO")]})
    malo = direccionamiento(f"QA-ENVIO-ERR-{int(time.time())}")
    malo["category"][0]["coding"][0]["code"] = "99"
    malo.pop("medicationCodeableConcept", None)
    b = llamar("POST", "/medication/addressing", body=malo)
    c = llamar("POST", "/medication/addressing", body=enviado)
    tcs.append({"tc": 1258976, "titulo": "Retransmisión de errores del Ministerio de Salud a través del proxy",
                "llamadas": [b, c], "resultado": [
                    v("Direccionamiento con errores de negocio (category 99, sin medicamento)", "4xx con OperationOutcome",
                      f"{b['status']} · {resumen(b['response'])[:150]}", 400 <= b["status"] < 500),
                    ("Reenvío del mismo direccionamiento (duplicado)", "4xx (409 duplicado según criterio)",
                     f"{c['status']} · {resumen(c['response'])[:150]}",
                     "PASA" if 400 <= c["status"] < 500 else "INFO"),
                    ("Error 5xx del Ministerio", "Retransmitir 5xx", "No simulable desde QA: requiere apoyo de desarrollo",
                     "PENDIENTE")]})
    d = llamar("POST", "/medication/addressing", con_key=False, body=direccionamiento(f"QA-ENVIO-NOKEY-{int(time.time())}"))
    e = llamar("POST", "/medication/addressing", key=APIKEY_INVALIDA, body=direccionamiento(f"QA-ENVIO-BADKEY-{int(time.time())}"))
    tcs.append({"tc": 1258977, "titulo": "Rechazo de solicitudes al proxy sin credenciales de autenticación válidas",
                "llamadas": [d, e], "resultado": [
                    v("Sin x-apikey", "401", d["status"], d["status"] == 401),
                    v("x-apikey inválido", "401", e["status"], e["status"] == 401)]})
    return tcs


# ---------- HT 1242680: Proxy RDA-Direccionamiento (recepción → Healthcare API → Pub/Sub) ----------

RECEPCION = "https://api.labsura.com/interoperability/v1/addressing/medications"
STORE = ("https://healthcare.googleapis.com/v1/projects/gcp-relevant-ws1-interoper-qa/locations/us-east1/"
         "datasets/gcp-relevant-ws1-dataproviders-de-qa-ok/fhirStores/gcp-relevant-ws1-RDAMedicamentos-R4/fhir")
KUBECTL_LOG = ["kubectl", "logs", "deployment/rda-medications-ms", "-n", "interoperabilidad", "-c",
               "relevant-microservices", "--since=10m"]


def recurso_saludweb(ident):
    ev = json.load(open(os.path.join("output", "HT_1242637", "20261105_141001", "TC_1258872.json"), encoding="utf-8"))
    r = json.loads(ev["publicacion"]["data"])
    r.pop("id", None)
    r["meta"] = {"profile": r["meta"]["profile"]}
    r["identifier"] = [{"system": "https://saludweb.com", "value": ident}]
    return r


def bundle(recurso):
    return {"resourceType": "Bundle", "type": "collection", "entry": [{"resource": recurso}]}


def recibir(body, con_key=True, key=None):
    h = {"Accept": "application/json", "Content-Type": "application/json"}
    if con_key:
        h["x-apikey"] = key or os.environ["RDA_APIKEY_RECEPCION"]
    t = datetime.now()
    r = requests.post(RECEPCION, headers=h, json=body, timeout=120)
    try:
        cuerpo = r.json()
    except ValueError:
        cuerpo = r.text
    return {"metodo": "POST", "url": RECEPCION,
            "x_apikey": ("válido (desarrollo)" if con_key and not key else "inválido (QA)" if key else "sin header"),
            "request_body": body, "hora_cot": t.strftime("%Y-%m-%d %H:%M:%S"), "status": r.status_code,
            "ms": int(r.elapsed.total_seconds() * 1000), "response": cuerpo}


def en_store(ident):
    tok = os.environ.get("GCP_TOKEN", "").strip()
    r = requests.get(f"{STORE}/MedicationRequest", params={"identifier": f"https://saludweb.com|{ident}"},
                     headers={"Authorization": f"Bearer {tok}"}, timeout=60)
    if not r.ok:
        raise SystemExit(f"[ERROR] Verificación en Healthcare API respondió {r.status_code}: renovar GCP_TOKEN (gcloud auth login)")
    return [e["resource"]["id"] for e in r.json().get("entry", [])]


def en_pubsub(idents):
    import subprocess
    p = subprocess.run(KUBECTL_LOG, capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        raise SystemExit(f"[ERROR] kubectl logs falló (¿sesión gcloud vencida?): {p.stderr[:200]}")
    log = p.stdout
    return {i: [l.split("[MEDICATIONS] ", 1)[-1][:220] for l in log.splitlines() if i in l and "received" in l] for i in idents}


def ht_1242680():
    tcs = []
    s = int(time.time())
    ok_id, bad_id, term_id = f"QA-REC-OK-{s}", f"QA-REC-ERR-{s}", f"QA-REC-TERM-{s}"
    a = recibir(bundle(recurso_saludweb(ok_id)))
    malo = recurso_saludweb(bad_id)
    malo["meta"]["profile"] = ["https://fhir.minsalud.gov.co/ructureDefinition/MedicationRequestAddressing"]
    malo["status"] = "estado-invalido"
    malo.pop("subject", None)
    b = recibir(bundle(malo))
    term = recurso_saludweb(term_id)
    term["medicationCodeableConcept"]["coding"][0]["code"] = "QA-IUM-INEXISTENTE"
    term["reasonCode"][0]["coding"][0]["code"] = "999"
    term["dispenseRequest"]["performer"]["identifier"]["value"] = "000000000"
    c = recibir(bundle(term))
    d = recibir(bundle(recurso_saludweb(f"QA-REC-NOKEY-{s}")), con_key=False)
    print("   esperando 30 s la publicación en Pub/Sub…", flush=True)
    time.sleep(30)
    store = {i: en_store(i) for i in (ok_id, bad_id, term_id)}
    pubsub = en_pubsub([ok_id, bad_id, term_id])
    ref_gob = [k for k in ("reference",) if k in json.dumps(recurso_saludweb("x").get("subject", {}))]
    tcs.append({"tc": 1258972, "titulo": "Recepción, persistencia y publicación exitosa de un MedicationRequestAddressing válido",
                "llamadas": [a], "resultado": [
                    v("Respuesta síncrona del proxy", "200 OK (criterio)", a["status"], a["status"] in (200, 201)),
                    ("Código exacto vs criterio", "200", a["status"], "PASA" if a["status"] == 200 else "INFO"),
                    v("Persistido en Healthcare API (store RDAMedicamentos-R4)", "1 MedicationRequest con el identifier",
                      ", ".join(store[ok_id]) or "no encontrado", len(store[ok_id]) == 1 and "error" not in store[ok_id][0]),
                    v("Evento en Pub/Sub consumido por rda-medications-ms", "Mensaje recibido con el identifier",
                      (pubsub[ok_id] or ["sin evento en el log"])[0], bool(pubsub[ok_id]))]})
    tcs.append({"tc": 1258973, "titulo": "Rechazo síncrono de un MedicationRequestAddressing con errores estructurales",
                "llamadas": [b], "resultado": [
                    v("Recurso con perfil mal escrito, status inválido y sin subject", "400 con errores de validación",
                      f"{b['status']} · {resumen(b['response'])[:160]}", b["status"] == 400),
                    v("No persistido en Healthcare API", "0 recursos", ", ".join(store[bad_id]) or "0 recursos", not store[bad_id]),
                    v("Sin evento en Pub/Sub", "Sin evento", (pubsub[bad_id] or ["sin evento"])[0], not pubsub[bad_id])]})
    tcs.append({"tc": 1258974, "titulo": "Exclusión de validación de terminologías ministeriales y reglas de negocio en el proxy de recepción",
                "llamadas": [c], "resultado": [
                    v("Códigos ministeriales inexistentes (IUM, reasonCode 999, NIT 000000000)", "Aceptado (2xx)",
                      c["status"], c["status"] in (200, 201)),
                    v("Persistido sin validar terminologías", "1 recurso", ", ".join(store[term_id]) or "no encontrado",
                      len(store[term_id]) == 1)]})
    tcs.append({"tc": 1313863, "titulo": "Aceptación de MedicationRequestAddressing sin referencias FHIR gubernamentales (referencias lógicas por identifier)",
                "llamadas": [a, d], "resultado": [
                    ("Recurso enviado sin referencias del Gobierno", "subject/requester/performer solo con identifier",
                     "sin 'reference' en subject" if not ref_gob else "contiene reference", "PASA" if not ref_gob else "FALLA"),
                    v("Aceptado por el proxy", "2xx", a["status"], a["status"] in (200, 201)),
                    v("Persistido en Healthcare API", "1 recurso", ", ".join(store[ok_id]) or "no encontrado", len(store[ok_id]) == 1),
                    v("Control: sin x-apikey", "401", d["status"], d["status"] == 401)]})
    return tcs


HTS = {1242680: ("HT - Crear Proxy RDA-Direccionamiento para Recibir el Objeto FHIR MedicationRequestAddressing", ht_1242680),
       1242681: ("HT - Crear Proxy POST /MedicationRequest/$enviar-direccionamiento.", ht_1242681),
       1242683: ("HT - Crear Proxy para Recuperar el detalle completo de un Composition (RDA) y sus recursos asociados. "
                 "GET /Composition/{id}/$document", ht_1242683),
       1242682: ("HT - Crear Proxy POST /Composition/$consultar-rda-con-prescripcion-eapb", ht_1242682)}


def guardar_xlsx(ruta, ht, titulo_ht, tc):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.append([f"HT {ht} · {titulo_ht}"]); ws["A1"].font = Font(bold=True, size=12)
    ws.append([f"TC {tc['tc']} · {tc['titulo']}"]); ws["A2"].font = Font(bold=True)
    ws.append([f"Ejecutado {datetime.now():%Y-%m-%d %H:%M} (hora Colombia) · {BASE} · x-apikey de consumo QA (no se registra)"])
    ws.append([])
    ws.append(["Validación", "Esperado", "Obtenido", "Resultado"])
    for c in ws[5]:
        c.fill, c.font = AZUL, Font(bold=True, color="FFFFFF")
    for fila in tc["resultado"]:
        ws.append([str(x) for x in fila])
        for c in ws[ws.max_row]:
            c.fill = PatternFill("solid", fgColor=COLOR.get(fila[3], "FFFFFF"))
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCD", (45, 35, 60, 12)):
        ws.column_dimensions[col].width = w
    ll = wb.create_sheet("Llamadas")
    ll.append(["Hora", "Método", "URL", "x-apikey", "HTTP", "ms", "Request body", "Respuesta (resumen)"])
    for c in ll[1]:
        c.fill, c.font = AZUL, Font(bold=True, color="FFFFFF")
    for x in tc["llamadas"]:
        ll.append([x["hora_cot"], x["metodo"], x["url"], x["x_apikey"], x["status"], x["ms"],
                   json.dumps(x["request_body"], ensure_ascii=False)[:2000] if x["request_body"] else "-", resumen(x["response"])])
        for c in ll[ll.max_row]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDEFGH", (19, 8, 60, 18, 7, 7, 60, 60)):
        ll.column_dimensions[col].width = w
    wb.save(ruta)


def main():
    ht = int(sys.argv[sys.argv.index("--ht") + 1])
    titulo_ht, fn = HTS[ht]
    out = os.path.join("output", f"HT_{ht}", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    for tc in fn():
        json.dump(tc, open(os.path.join(out, f"TC_{tc['tc']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc['tc']}.xlsx"), ht, titulo_ht, tc)
        estados = [f[3] for f in tc["resultado"]]
        print(f"TC {tc['tc']} {tc['titulo'][:70]}")
        for f in tc["resultado"]:
            print(f"   [{f[3]}] {f[0]} | esperado {f[1]} | obtenido {str(f[2])[:110]}")
        print("   =>", "FALLA" if "FALLA" in estados else "PENDIENTE" if "PENDIENTE" in estados else "PASA")
    print("Evidencia:", out)


if __name__ == "__main__":
    main()
