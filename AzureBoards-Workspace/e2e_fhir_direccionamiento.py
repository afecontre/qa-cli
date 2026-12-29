# -*- coding: utf-8 -*-
"""
e2e_fhir_direccionamiento.py - Ejecuta los TCs de la HT 1242635
"Creacion de Perfil MedicationRequestAddressing en FHIR" contra el FHIR Store de QA.

  TC 1258866  Direccionamiento valido -> 200 OK, almacenado y consultable por el gestor.
  TC 1258867  Variantes invalidas (cardinalidad / tipo / validacion / estructura) -> 400 + OperationOutcome.
  TC 1258868  status "stopped" + statusReason del ValueSet MipresCausasNoDireccionamiento -> 200 OK.

Payload base: NO se arma a mano. Se toma un MedicationRequest ya almacenado en el store
(el mas reciente con el perfil, o el indicado con --plantilla <id>) y solo se cambian
identifier.value, authoredOn y validityPeriod.end. Asi el caso feliz parte de datos reales.

Endpoint: primero prueba POST {BASE}/MedicationRequest/$enviar-direccionamiento (lo que pide
el criterio). Si no existe, usa POST {BASE}/MedicationRequest y lo registra como diferencia.
Codigos 201 en vez de 200 o 412 en vez de 400 se reportan como DESVIACION, no como FALLA.

Requiere: $env:GCP_TOKEN (gcloud auth print-access-token). El token NUNCA se guarda en la evidencia.

Uso:
  python e2e_fhir_direccionamiento.py               # ejecuta todo
  python e2e_fhir_direccionamiento.py --plantilla c13496a6-6a37-43f3-9569-39c276801cdb
  python e2e_fhir_direccionamiento.py --solo-plantilla   # solo descarga y muestra la plantilla (no crea nada)

Evidencia: output/HT_1242635/<timestamp>/  (JSON por TC con request/response + resumen.xlsx)
"""
import copy
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASE = ("https://healthcare.googleapis.com/v1/projects/gcp-relevant-ws1-interoper-qa/locations/us-east1/"
        "datasets/gcp-relevant-ws1-dataproviders-de-qa-ok/fhirStores/gcp-relevant-ws1-RDAMedicamentos-R4/fhir")
SISTEMA_ID = "https://saludweb.com"
CS_NO_DIR = "https://fhir.minsalud.gov.co/rda/CodeSystem/MipresCausasNoDireccionamiento"
# ND07 "Prescripcion anulada o sustituida" - codigo valido del ValueSet (vulcano.ihcecol.gov.co, v1.0.3)
CAUSA_VALIDA = {"code": "ND07", "display": "Prescripción anulada o sustituida"}
TIMEOUT = 60

VERDE = PatternFill("solid", fgColor="C6EFCE")
ROJO = PatternFill("solid", fgColor="FFC7CE")
AMARILLO = PatternFill("solid", fgColor="FFEB9C")
AZUL = PatternFill("solid", fgColor="1F4E78")


# ------------------------------------------------------------------ http ----
def _headers():
    tok = os.environ.get("GCP_TOKEN", "").strip()
    if not tok:
        raise SystemExit("[ERROR] Falta $env:GCP_TOKEN  ->  $env:GCP_TOKEN = (gcloud auth print-access-token)")
    return {"Authorization": f"Bearer {tok}", "Content-Type": "application/fhir+json"}


def llamar(metodo, url, body=None):
    """Hace la llamada y devuelve un dict de evidencia (sin token)."""
    t0 = time.time()
    r = requests.request(metodo, url, headers=_headers(),
                         data=json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None,
                         timeout=TIMEOUT)
    if r.status_code == 401:
        raise SystemExit("[ERROR] 401: GCP_TOKEN vencido (dura ~1 hora). Generalo de nuevo.")
    try:
        cuerpo = r.json()
    except ValueError:
        cuerpo = r.text[:2000]
    return {"request": {"method": metodo, "url": url,
                        "headers": {"Authorization": "Bearer ***", "Content-Type": "application/fhir+json"},
                        "body": body},
            "response": {"status": r.status_code, "ms": int((time.time() - t0) * 1000), "body": cuerpo}}


# ------------------------------------------------------------- plantilla ----
def obtener_plantilla(rid=None):
    if rid:
        ev = llamar("GET", f"{BASE}/MedicationRequest/{rid}")
        if ev["response"]["status"] != 200:
            raise SystemExit(f"[ERROR] No se pudo leer MedicationRequest/{rid}: {ev['response']['status']}")
        return ev["response"]["body"]
    ev = llamar("GET", f"{BASE}/MedicationRequest?_sort=-_lastUpdated&_count=20&status=active")
    for e in (ev["response"]["body"] or {}).get("entry", []):
        res = e["resource"]
        if res.get("meta", {}).get("profile") and res.get("dispenseRequest"):
            return res
    raise SystemExit("[ERROR] No hay MedicationRequest activo con perfil en el store para usar de plantilla")


def payload_valido(plantilla, ident):
    p = copy.deepcopy(plantilla)
    p.pop("id", None)
    p.pop("text", None)
    p["meta"] = {"profile": plantilla["meta"]["profile"]}
    p["identifier"] = [{"system": SISTEMA_ID, "value": ident}] if isinstance(plantilla.get("identifier"), list) \
        else {"system": SISTEMA_ID, "value": ident}
    ahora = datetime.now(timezone(timedelta(hours=-5))).replace(microsecond=0)
    if "authoredOn" in p:  # el perfil exige authoredOn <= now y >= hoy - 1 anio
        p["authoredOn"] = ahora.date().isoformat() if len(plantilla["authoredOn"]) == 10 else ahora.isoformat()
    vp = p.get("dispenseRequest", {}).get("validityPeriod")
    if vp and "end" in vp:  # el perfil limita la entrega a 48 h
        fin = ahora + timedelta(hours=47)
        vp["end"] = fin.date().isoformat() if len(vp["end"]) == 10 else fin.isoformat()
    p["status"] = "active"
    p.pop("statusReason", None)
    return p


def _ident_valor(res):
    i = res.get("identifier")
    i = i[0] if isinstance(i, list) and i else i
    return (i or {}).get("value")


# ---------------------------------------------------------------- envio ----
ENDPOINT = {}


def enviar(body):
    """POST al endpoint del criterio; si no existe, al POST directo (se decide una vez)."""
    if "url" not in ENDPOINT:
        ev = llamar("POST", f"{BASE}/MedicationRequest/$enviar-direccionamiento", body)
        st = ev["response"]["status"]
        if st in (404, 405, 501) or (st == 400 and "enviar-direccionamiento" in json.dumps(ev["response"]["body"])):
            ENDPOINT["url"] = f"{BASE}/MedicationRequest"
            ENDPOINT["nota"] = (f"$enviar-direccionamiento respondio {st}: no existe en el store. "
                                f"Se uso POST /MedicationRequest (diferencia de endpoint vs criterio).")
            ENDPOINT["sondeo"] = ev
        else:
            ENDPOINT["url"] = f"{BASE}/MedicationRequest/$enviar-direccionamiento"
            ENDPOINT["nota"] = "Se uso $enviar-direccionamiento (endpoint del criterio)."
            return ev
    return llamar("POST", ENDPOINT["url"], body)


def calificar(esperado, obtenido, equivalente):
    if obtenido == esperado:
        return "PASA"
    if obtenido == equivalente:
        return "DESVIACION"
    return "FALLA"


def oo_resumen(body):
    """(severidades, expressions, diagnosticos) de un OperationOutcome."""
    if not isinstance(body, dict) or body.get("resourceType") != "OperationOutcome":
        return [], [], []
    iss = body.get("issue", [])
    return ([i.get("severity") for i in iss],
            [e for i in iss for e in (i.get("expression") or i.get("location") or [])],
            [(i.get("diagnostics") or "")[:200] for i in iss])


# ------------------------------------------------------------------- TCs ----
def tc_1258866(plantilla, stamp, filas):
    ident = f"QA-DIR-{stamp}-OK"
    body = payload_valido(plantilla, ident)
    ev_post = enviar(body)
    st = ev_post["response"]["status"]
    res = calificar(200, st, 201)
    filas.append(["1258866", "Envio valido", "200 OK", st, res, ""])

    ev_get = llamar("GET", f"{BASE}/MedicationRequest?identifier={SISTEMA_ID}|{ident}")
    n = (ev_get["response"]["body"] or {}).get("total", len((ev_get["response"]["body"] or {}).get("entry", [])))
    filas.append(["1258866", "Queda almacenado (GET por identifier)", "1 recurso", f"{n} recurso(s)",
                  "PASA" if n == 1 else "FALLA", ""])

    perf = (body.get("dispenseRequest", {}).get("performer") or {})
    ref = perf.get("reference") or (perf.get("identifier") or {}).get("value")
    ev_gestor = None
    if ref:
        ev_gestor = ev_get
        recs = [e["resource"] for e in (ev_get["response"]["body"] or {}).get("entry", [])]

        def gestor(r):
            p = r.get("dispenseRequest", {}).get("performer") or {}
            return p.get("reference") or (p.get("identifier") or {}).get("value")
        ok = any(gestor(r) == ref for r in recs)
        filas.append(["1258866", f"Consulta del gestor ({perf.get('display') or ref})", "recurso con su performer",
                      "encontrado" if ok else "no encontrado", "PASA" if ok else "FALLA",
                      "FHIR R4 no trae parametro de busqueda estandar para dispenseRequest.performer; "
                      "se valida el performer del recurso almacenado"])
    return {"tc": 1258866, "identifier": ident, "envio": ev_post, "consulta_almacenado": ev_get,
            "consulta_gestor": ev_gestor}


def _variantes(base):
    def sin(campo):
        b = copy.deepcopy(base)
        b.pop(campo, None)
        return b

    def con(ruta, valor):
        b = copy.deepcopy(base)
        obj = b
        for k in ruta[:-1]:
            obj = obj[k][0] if isinstance(obj[k], list) else obj[k]
        obj[ruta[-1]] = valor
        return b

    return [
        ("validacion", 'intent ""', con(["intent"], ""), "intent"),
        ("cardinalidad", "sin subject (1..1)", sin("subject"), "subject"),
        ("cardinalidad", "sin authoredOn (1..1)", sin("authoredOn"), "authoredOn"),
        ("validacion", "category.coding.system incorrecto",
         con(["category", "coding", "system"], "https://sistema.invalido/qa"), "category"),
        ("tipo de dato", 'reportedBoolean = "true" (texto)', con(["reportedBoolean"], "true"), "reported"),
        ("estructura", 'resourceType "MedicationReqest"', con(["resourceType"], "MedicationReqest"), "resourceType"),
    ]


def tc_1258867(plantilla, stamp, filas):
    evid = []
    for i, (tipo, nombre, body, elemento) in enumerate(_variantes(payload_valido(plantilla, f"QA-DIR-{stamp}-E")), 1):
        if isinstance(body.get("identifier"), list):
            body["identifier"][0]["value"] = f"QA-DIR-{stamp}-E{i}"
        ev = enviar(body)
        st = ev["response"]["status"]
        sev, expr, diag = oo_resumen(ev["response"]["body"])
        res = calificar(400, st, 412)
        senala = any(elemento.lower() in e.lower() for e in expr + diag)
        if res != "FALLA" and "error" not in sev and "fatal" not in sev:
            res = "FALLA"
        nota = f"expression={expr[:3]}" + ("" if senala else f"  [NO senala '{elemento}']")
        filas.append(["1258867", f"{tipo}: {nombre}", "400 + OperationOutcome", st, res, nota])
        evid.append({"variante": nombre, "tipo": tipo, "elemento_esperado": elemento,
                     "operationoutcome_senala_elemento": senala, **ev})
    return {"tc": 1258867, "variantes": evid}


def tc_1258868(plantilla, stamp, filas):
    evid = []
    for nombre, causa, esperado in (("stopped + ND07 (en el ValueSet)", CAUSA_VALIDA, 200),
                                    ("stopped + ND99 (fuera del ValueSet)", {"code": "ND99", "display": "Causa inexistente QA"}, 400)):
        ident = f"QA-DIR-{stamp}-ND{'OK' if esperado == 200 else 'X'}"
        body = payload_valido(plantilla, ident)
        body["status"] = "stopped"
        body["statusReason"] = {"coding": [{"system": CS_NO_DIR, **causa}]}
        ev = enviar(body)
        st = ev["response"]["status"]
        res = calificar(esperado, st, 201 if esperado == 200 else 412)
        filas.append(["1258868", nombre, f"{esperado}", st, res, "variante negativa (extra al criterio)" if esperado == 400 else ""])
        reg = None
        if esperado == 200:
            reg = llamar("GET", f"{BASE}/MedicationRequest?identifier={SISTEMA_ID}|{ident}")
            recs = [e["resource"] for e in (reg["response"]["body"] or {}).get("entry", [])]
            ok = any(r.get("status") == "stopped" and r.get("statusReason") for r in recs)
            filas.append(["1258868", "Queda registrado con status y causa", "stopped + statusReason",
                          "encontrado" if ok else "no encontrado", "PASA" if ok else "FALLA", ""])
        evid.append({"variante": nombre, "identifier": ident, "envio": ev, "consulta": reg})
    return {"tc": 1258868, "variantes": evid}


# ------------------------------------------------------------ evidencia ----
def guardar_xlsx(ruta, filas):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultados"
    ws.append(["HT 1242635 - MedicationRequestAddressing en FHIR (QA)"])
    ws["A1"].font = Font(bold=True, size=12)
    ws.append([f"Endpoint: {ENDPOINT.get('nota', '')}"])
    ws.append([])
    cols = ["TC", "Variante", "Esperado", "Obtenido", "Resultado", "Nota"]
    ws.append(cols)
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = AZUL
    for f in filas:
        ws.append(f)
        fill = {"PASA": VERDE, "FALLA": ROJO}.get(f[4], AMARILLO)
        for c in ws[ws.max_row]:
            c.fill = fill
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate([10, 42, 24, 12, 13, 70], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    wb.save(ruta)


def guardar_json(ruta, data):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    rid = sys.argv[sys.argv.index("--plantilla") + 1] if "--plantilla" in sys.argv else None
    plantilla = obtener_plantilla(rid)
    print(f"Plantilla: MedicationRequest/{plantilla['id']} (identifier {_ident_valor(plantilla)}) "
          f"perfil {plantilla['meta']['profile']}")
    if "--solo-plantilla" in sys.argv:
        print(json.dumps(plantilla, ensure_ascii=False, indent=2))
        return

    stamp = time.strftime("%Y%m%d%H%M%S")
    out = os.path.join("output", "HT_1242635", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    guardar_json(f"{out}/plantilla_usada.json", plantilla)

    filas = []
    guardar_json(f"{out}/TC_1258866.json", tc_1258866(plantilla, stamp, filas))
    guardar_json(f"{out}/TC_1258867.json", tc_1258867(plantilla, stamp, filas))
    guardar_json(f"{out}/TC_1258868.json", tc_1258868(plantilla, stamp, filas))
    if "sondeo" in ENDPOINT:
        guardar_json(f"{out}/sondeo_enviar_direccionamiento.json", ENDPOINT["sondeo"])
    guardar_xlsx(f"{out}/resumen_HT_1242635.xlsx", filas)

    print(f"\n{ENDPOINT.get('nota', '')}\n")
    print(f"{'TC':<9}{'Variante':<44}{'Esperado':<24}{'Obtenido':<10}Resultado")
    for f in filas:
        print(f"{f[0]:<9}{f[1][:43]:<44}{str(f[2])[:23]:<24}{str(f[3]):<10}{f[4]}  {f[5][:80]}")
    print(f"\nEvidencia: {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
