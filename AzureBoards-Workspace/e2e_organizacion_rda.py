# -*- coding: utf-8 -*-
"""
e2e_organizacion_rda.py - Ejecuta los TCs de la HT 1242641
"Resolver Referencias Organization desde el Bundle del RDA" (rda-medications-ms) en QA.

  TC 1258884  Las tres Organizations (EAPB, IPS, gestor farmaceutico) estan en el Bundle -> las tres COUPLED
              (Organization/{id}) y bundleAvailable=true.
  TC 1258886  Resolucion parcial. EMULACION: el identificador de SaludWeb de una Organization no coincide con
              ninguna del Bundle -> esa referencia queda DECOUPLED (#codigo) y las demas COUPLED.
              Variantes: faltan_gestor, faltan_ips_gestor.

NO ejecutables desde QA (necesitan un RDA/Bundle que solo puede dar desarrollo) - se listan como PENDIENTE:
  TC 1258885  Bundle sin ningun Organization.
  TC 1324030  Organization del Bundle con campo obligatorio ausente o vacio.
  TC 1324031  Bundle no disponible (el detalle del RDA no se obtuvo).

Que se valida (sale del codigo en develop: OrganizationReferenceResolver):
  el ms emite UNA linea  "[MEDICATIONS] Organization references resolved: [ReferenceResolution[slice=..,
  status=COUPLED|DECOUPLED|..., reference=...], ...], compositionId=..., bundleAvailable=true|false".
  Las Organizations se emparejan por tipo de identificador (EAPB / CodigoPrestador / NIT) y valor.
  OJO: el codigo desplegado en QA puede ser distinto de develop (al 2026-11-11 era Beta-Estable-4f438d5).

Si el flujo se corta antes (p. ej. 'Composition request failed' = el 400 TECH-001), las validaciones quedan
PENDIENTE: no se puede afirmar PASA ni FALLA sobre algo que el flujo nunca alcanzo.

Por defecto NO publica nada: muestra el plan y los mensajes. Con --ejecutar publica en Pub/Sub.
Requiere para --ejecutar: $env:GCP_TOKEN y kubectl con acceso al namespace interoperabilidad.
Uso:
  py e2e_organizacion_rda.py                      # plan (sin red)
  py e2e_organizacion_rda.py --ejecutar [--espera 180] [--caso exitoso|faltan_gestor|faltan_ips_gestor]
Evidencia: output/HT_1242641/<timestamp>/
"""
import json
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

import e2e_fhir_direccionamiento as fhir
import e2e_pubsub_rda as ps

HT = 1242641
RAIZ = os.path.dirname(os.path.abspath(__file__))
BASE_RECURSO = os.path.join(RAIZ, "handoff", "herramientas_sesion", "recurso_luis.json")
ESPERA_S = int(sys.argv[sys.argv.index("--espera") + 1]) if "--espera" in sys.argv else 180
SOLO = sys.argv[sys.argv.index("--caso") + 1] if "--caso" in sys.argv else None
KUBECTL = ["kubectl", "logs", "-f", "deployment/rda-medications-ms", "-n", "interoperabilidad",
           "-c", "relevant-microservices", "--timestamps", "--since=1m"]

LINEA_ORG = "Organization references resolved"
FALLO_COMPOSITION = ("Composition request failed", "TECH-")
ROLES = {"EAPB": "requester", "CARE_DELIVERY_ORGANIZATION": "supportingInformation:CareDeliveryOrganization",
         "PHARMACY": "dispenseRequest.performer"}


# ------------------------------------------------------------ recursos ----
def recurso_base(stamp, sufijo):
    r = json.load(open(BASE_RECURSO, encoding="utf-8"))
    r["id"] = str(uuid.uuid4())  # el ms deduplica por resourceId + versionId
    r["meta"]["versionId"] = f"QA-{int(time.time())}"
    r["identifier"] = [{"system": "https://saludweb.com", "value": f"QA-ORG-{stamp}-{sufijo}"}]
    return r


def _ips(r):
    return next(s for s in r["supportingInformation"] if s.get("id") == "CareDeliveryOrganization")


def caso_exitoso(stamp):
    r = recurso_base(stamp, "OK")
    return r, {"cambios": "ninguno: recurso de referencia del equipo de desarrollo (EPS010, REPS 0500104259, NIT 860007336)"}, \
        {"EAPB": "COUPLED", "CARE_DELIVERY_ORGANIZATION": "COUPLED", "PHARMACY": "COUPLED"}


def caso_faltan_gestor(stamp):
    r = recurso_base(stamp, "FALTA-GESTOR")
    nit = f"QA-NOEXISTE-{stamp}"
    r["dispenseRequest"]["performer"]["identifier"]["value"] = nit
    r["dispenseRequest"]["performer"]["reference"] = f"#GFA-{nit}"
    return r, {"cambios": f"gestor farmaceutico con NIT {nit} (no existe en el Bundle)"}, \
        {"EAPB": "COUPLED", "CARE_DELIVERY_ORGANIZATION": "COUPLED", "PHARMACY": "DECOUPLED"}


def caso_faltan_ips_gestor(stamp):
    r = recurso_base(stamp, "FALTAN-IPS-GESTOR")
    nit, cod = f"QA-NOEXISTE-{stamp}", f"QA-NOEXISTE-{stamp}"
    r["dispenseRequest"]["performer"]["identifier"]["value"] = nit
    r["dispenseRequest"]["performer"]["reference"] = f"#GFA-{nit}"
    _ips(r)["identifier"]["value"] = cod
    _ips(r)["reference"] = f"#{cod}"
    return r, {"cambios": f"IPS con codigo {cod} y gestor con NIT {nit} (no existen en el Bundle)"}, \
        {"EAPB": "COUPLED", "CARE_DELIVERY_ORGANIZATION": "DECOUPLED", "PHARMACY": "DECOUPLED"}


# (tc, variante, titulo, constructor)
CASOS = [
    (1258884, "exitoso", "Resolucion exitosa de las tres Organizations desde el Bundle del RDA", caso_exitoso),
    (1258886, "faltan_gestor", "Resolucion parcial de Organizations (emulada): falta el gestor farmaceutico", caso_faltan_gestor),
    (1258886, "faltan_ips_gestor", "Resolucion parcial de Organizations (emulada): faltan IPS y gestor farmaceutico",
     caso_faltan_ips_gestor),
]
PENDIENTES = [
    (1258885, "Bundle sin ningun Organization", "requiere un RDA cuyo Bundle no traiga Organizations (pedir a desarrollo)"),
    (1324030, "Organization con campo obligatorio ausente o vacio", "requiere un RDA con una Organization incompleta (pedir a desarrollo)"),
    (1324031, "Bundle del RDA no disponible", "requiere forzar que el detalle del RDA no se obtenga (pedir a desarrollo o un paciente sin RDA)"),
]


# ---------------------------------------------------------- evaluacion ----
def parsear_linea(linea):
    """Devuelve ({slice: (status, reference)}, bundleAvailable|None) de la linea 'Organization references resolved'."""
    refs = {m.group(1): (m.group(2), m.group(3).strip())
            for m in re.finditer(r"ReferenceResolution\[slice=(\w+), status=(\w+), reference=([^,\]]*)", linea)}
    b = re.search(r"bundleAvailable=(\w+)", linea)
    return refs, (b.group(1) if b else None)


def evaluar(variante, esperado, lineas, m):
    ack = m["ACK de la suscripcion"]["valor"]
    fallidos = m["Publicaciones en topico -failed"]["valor"]
    filas = [["El microservicio desencola y confirma (ACK)", ">= 1 ACK", f"{ack} ACK",
              "PASA" if ack >= 1 else "FALLA", "Cloud Monitoring"]]
    org = [l for l in lineas if LINEA_ORG in l]
    corte = [l for l in lineas if any(t in l for t in FALLO_COMPOSITION)]
    if not org:
        if corte:
            nota = ("El flujo se corto antes de resolver referencias: " + corte[0].split("[MEDICATIONS] ", 1)[-1][:160]
                    + ". No es un FALLA de esta HT: el flujo no llego a este paso.")
            filas.append(["Se registra la resolucion de las tres Organizations", f"linea '{LINEA_ORG}'",
                          "el flujo no llego a este paso", "PENDIENTE", nota])
        else:
            filas.append(["Se registra la resolucion de las tres Organizations", f"linea '{LINEA_ORG}'",
                          "no aparece en el log", "FALLA", "Ni la linea esperada ni un error previo en la ventana"])
    else:
        refs, bundle = parsear_linea(org[0])
        filas.append(["Se registra la resolucion de las tres Organizations", f"linea '{LINEA_ORG}'",
                      org[0].split("[MEDICATIONS] ", 1)[-1][:220], "PASA", ""])
        filas.append(["El Bundle del RDA esta disponible en memoria", "bundleAvailable=true", f"bundleAvailable={bundle}",
                      "PASA" if bundle == "true" else "FALLA", ""])
        for sl, status_esp in esperado.items():
            st, ref = refs.get(sl, ("(no aparece)", ""))
            ok = st == status_esp
            if ok and status_esp == "COUPLED":
                ok = ref.startswith("Organization/")
            if ok and status_esp == "DECOUPLED":
                ok = ref.startswith("#")
            filas.append([f"{sl} ({ROLES[sl]})", f"{status_esp}" + (" Organization/{id}" if status_esp == "COUPLED" else " #codigo"),
                          f"{st} {ref}", "PASA" if ok else "FALLA", ""])
    filas.append(["No se hace ninguna consulta adicional al Gobierno para resolver las Organizations", "sin consultas extra",
                  "no verificable solo con el log del ms", "PENDIENTE",
                  "Confirmar con el equipo de desarrollo o con el log del proxy"])
    filas.append(["Publicaciones en topico rda-fhir-medication-routing-failed", "informativo", str(fallidos), "INFO",
                  "Puede incluir fallas de otros pasos del flujo"])
    return filas


def agregar_log(ruta, lineas):
    wb = load_workbook(ruta)
    ws = wb.create_sheet("Log microservicio", 1)
    ws.append(["Log rda-medications-ms (kubectl, namespace interoperabilidad) en la ventana del caso"])
    ws["A1"].font = Font(bold=True)
    for l in lineas:
        ws.append([l])
        c = ws.cell(ws.max_row, 1)
        c.font = Font(name="Consolas", size=9, color="C00000" if " ERROR " in l else ("9C5700" if " WARN " in l else "000000"))
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 200
    wb.save(ruta)


def _ts(linea):
    try:
        return datetime.strptime(linea[:26], "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- main ----
def plan(stamp):
    print(f"[PLAN - no se publica nada] HT {HT}\n")
    for tc, variante, titulo, construir in CASOS:
        if SOLO and variante != SOLO:
            continue
        r, extra, esperado = construir(stamp)
        print(f"TC {tc} [{variante}] {titulo}\n   cambios : {extra['cambios']}\n   esperado: {esperado}")
        print(f"   id={r['id']} versionId={r['meta']['versionId']} identifier={r['identifier'][0]['value']}\n")
    print("PENDIENTES (no ejecutables desde QA):")
    for tc, titulo, motivo in PENDIENTES:
        print(f"   TC {tc} {titulo}: {motivo}")
    print("\nPara ejecutar: py e2e_organizacion_rda.py --ejecutar  (requiere GCP_TOKEN y kubectl)")


def main():
    stamp = time.strftime("%Y%m%d%H%M%S")
    if "--ejecutar" not in sys.argv:
        plan(stamp)
        return
    if not os.environ.get("GCP_TOKEN"):
        raise SystemExit("[ERROR] Falta $env:GCP_TOKEN (gcloud auth print-access-token). No se publico nada.")
    out = os.path.join("output", f"HT_{HT}", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ruta_log = os.path.join(out, f"log_rda_medications_{time.strftime('%Y%m%d')}.txt")
    flog = open(ruta_log, "w", encoding="utf-8")
    kube = subprocess.Popen(KUBECTL, stdout=flog, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    time.sleep(5)
    corridas = []
    try:
        for tc, variante, titulo, construir in CASOS:
            if SOLO and variante != SOLO:
                continue
            recurso, extra, esperado = construir(stamp)
            data = json.dumps(recurso, ensure_ascii=False).encode("utf-8")
            pub = ps.publicar(data, ps.atributos("MedicationRequest", recurso["meta"]["versionId"]) |
                              {"origen": f"QA-e2e_organizacion_rda HT{HT}"})
            print(f"[{tc}/{variante}] publicado messageId={pub['messageId']} {pub['publicado_cot']} COT; esperando {ESPERA_S}s...",
                  flush=True)
            desde = datetime.strptime(pub["publicado_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            time.sleep(ESPERA_S)
            corridas.append((tc, variante, titulo, pub, extra, esperado, desde, datetime.now(timezone.utc)))
    finally:
        time.sleep(5)
        kube.terminate()
        flog.close()

    todas = open(ruta_log, encoding="utf-8").read().splitlines()
    for tc, variante, titulo, pub, extra, esperado, desde, hasta in corridas:
        lineas = [l for l in todas if desde - timedelta(seconds=2) <= _ts(l) <= hasta]
        m = ps.metricas(desde - timedelta(seconds=60), hasta)
        filas = evaluar(variante, esperado, lineas, m)
        nombre = f"TC_{tc}" if variante == "exitoso" else f"TC_{tc}_{variante}"
        ev = {"tc": tc, "variante": variante, "titulo": titulo, "publicacion": pub, "extra": extra,
              "esperado": esperado, "ventana_utc": [ps._iso(desde), ps._iso(hasta)], "metricas": m,
              "resultado": filas, "log_microservicio": lineas}
        fhir.guardar_json(f"{out}/{nombre}.json", ev)
        xlsx = f"{out}/Evidencia_{nombre}.xlsx"
        ps.guardar_xlsx(xlsx, tc, titulo, ev, filas)
        wb = load_workbook(xlsx)
        wb["Resultado"]["A1"] = f"HT {HT} - TC {tc}: {titulo}"
        wb.save(xlsx)
        agregar_log(xlsx, lineas)
        print(f"[{tc}/{variante}] messageId={pub['messageId']} | {len(lineas)} lineas de log")
        for f in filas:
            print(f"   {f[3]:<9} {f[0][:70]:<70} -> {str(f[2])[:110]}", flush=True)
    print(f"\nEvidencia: {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
