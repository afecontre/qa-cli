# -*- coding: utf-8 -*-
"""
e2e_normalizacion_rda.py - Ejecuta los TCs de la HT 1242638
"Transformación y Normalización de Datos de Entrada de Salud Web" (rda-medications-ms) en QA.

  TC 1258875  Recurso con intent=plan, status=draft, reportedBoolean=false y category con sistema local
              -> el ms aplica intent=order, status=active, reported=true, homologa category y continua.
  TC 1258876  Recurso con category no homologable (obligatorio) -> error mandatory en log, publica en
              -failed y NO continua al enriquecimiento de referencias.
  TC 1258877  Recurso con elementos prohibidos opcionales (priority, courseOfTherapyType) -> warning en
              log, se eliminan y el procesamiento continua.

Disparador acordado con el equipo (2026-11-05): publicar directo en el topico Pub/Sub. El recurso base es
el MedicationRequest real creado en el FHIR store en la corrida de HT 1242637 (paso todas las reglas sin
error mandatory); cada caso usa un id/versionId nuevo para no caer en la deduplicacion del ms.

Las reglas esperadas salen del codigo desplegado (develop @ 4f438d5, paquete usecase/normalization).
El log del ms se captura en vivo con kubectl durante la corrida y se segmenta por caso (ventana entre
publicaciones), porque no todas las lineas del flujo llevan messageId.

Requiere: $env:GCP_TOKEN y kubectl con acceso al namespace interoperabilidad.
Uso: python e2e_normalizacion_rda.py [--espera 180]
Evidencia: output/HT_1242638/<timestamp>/
"""
import copy
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

from openpyxl.styles import Alignment, Font
from openpyxl import load_workbook

import e2e_fhir_direccionamiento as fhir
import e2e_pubsub_rda as ps

BASE_EVIDENCIA = os.path.join("output", "HT_1242637", "20261105_141001", "TC_1258872.json")
ESPERA_S = int(sys.argv[sys.argv.index("--espera") + 1]) if "--espera" in sys.argv else 180
KUBECTL = ["kubectl", "logs", "-f", "deployment/rda-medications-ms", "-n", "interoperabilidad",
           "-c", "relevant-microservices", "--timestamps", "--since=1m"]

WARN = "Normalization warning (optional)"
ERR = "Normalization error (mandatory)"
LISTO = "MedicationRequest normalized, ready for reference resolution"
FALLIDO = "MedicationRequest failed normalization, publishing to failed topic"
ENRIQUECE = "Consulting prescription composition"


def recurso_base():
    ev = json.load(open(BASE_EVIDENCIA, encoding="utf-8"))
    r = json.loads(ev["publicacion"]["data"])
    r["id"] = str(uuid.uuid4())
    r["meta"] = {"profile": r["meta"]["profile"], "versionId": f"QA-{int(time.time())}"}
    return r


def con_identifier(r, stamp, sufijo):
    ident = f"QA-NORM-{stamp}-{sufijo}"
    r["identifier"] = [{"system": fhir.SISTEMA_ID, "value": ident}] if isinstance(r.get("identifier"), list) \
        else {"system": fhir.SISTEMA_ID, "value": ident}
    return ident


def caso_exitoso(stamp):
    r = recurso_base()
    ident = con_identifier(r, stamp, "OK")
    r["intent"] = "plan"
    r["status"] = "draft"
    r["reportedBoolean"] = False
    r["category"] = [{"coding": [{"system": "http://fhir.sura.com.co/CodeSystem/categoria-saludweb", "code": "02"}]}]
    return r, {"identifier": ident, "cambios": "intent=plan, status=draft, reportedBoolean=false, "
                                              "category 02 con sistema local de SaludWeb"}


def caso_obligatorio(stamp):
    r = recurso_base()
    ident = con_identifier(r, stamp, "OBLIG")
    r["category"] = [{"coding": [{"system": "http://fhir.sura.com.co/CodeSystem/categoria-saludweb", "code": "99"}]}]
    return r, {"identifier": ident, "cambios": "category=99 (no homologable a ColombianHealthTechnologyCategory)"}


def caso_opcional(stamp):
    r = recurso_base()
    ident = con_identifier(r, stamp, "OPC")
    r["priority"] = "urgent"
    r["courseOfTherapyType"] = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/medicationrequest-course-of-therapy",
                                            "code": "acute"}]}
    return r, {"identifier": ident, "cambios": "priority=urgent y courseOfTherapyType=acute (elementos 0..0 en el perfil)"}


CASOS = [
    (1258875, "Normalizar exitosamente los elementos no referenciales", caso_exitoso),
    (1258876, "Enviar a fallidos cuando un elemento obligatorio no puede ser normalizado", caso_obligatorio),
    (1258877, "Continuar el procesamiento cuando un elemento opcional no puede ser normalizado", caso_opcional),
]


def hay(lineas, texto, *extra):
    return [l for l in lineas if texto in l and all(e in l for e in extra)]


def fila(validacion, esperado, encontradas, pasa_si_hay=True, nota=""):
    ok = bool(encontradas) == pasa_si_hay
    obtenido = encontradas[0].split("[MEDICATIONS] ", 1)[-1][:220] if encontradas else "no aparece en el log"
    return [validacion, esperado, obtenido, "PASA" if ok else "FALLA", nota]


def evaluar(tc, lineas, m):
    ack = m["ACK de la suscripcion"]["valor"]
    fallidos = m["Publicaciones en topico -failed"]["valor"]
    filas = [["El microservicio desencola y confirma (ACK)", ">= 1 ACK", f"{ack} ACK",
              "PASA" if ack >= 1 else "FALLA", "Cloud Monitoring"]]
    if tc == 1258875:
        filas += [
            fila("intent queda en valor fijo 'order'", "warning path=MedicationRequest.intent, original=plan",
                 hay(lineas, WARN, "MedicationRequest.intent", "originalValue=plan")),
            fila("status queda en 'active' por defecto", "warning path=MedicationRequest.status, original=draft",
                 hay(lineas, WARN, "MedicationRequest.status", "originalValue=draft")),
            fila("reportedBoolean queda en true", "warning path=MedicationRequest.reported[x], original=false",
                 hay(lineas, WARN, "MedicationRequest.reported[x]", "originalValue=false")),
            fila("category homologada a ColombianHealthTechnologyCategory", "sin error mandatory de category",
                 hay(lineas, ERR, "MedicationRequest.category"), pasa_si_hay=False,
                 nota="La homologacion exitosa no genera log; se evidencia por ausencia de error y por continuar el flujo"),
            fila("Sin errores obligatorios de normalizacion", "0 lineas 'Normalization error (mandatory)'",
                 hay(lineas, ERR), pasa_si_hay=False),
            fila("Recurso coherente y listo para resolucion de referencias", LISTO, hay(lineas, LISTO)),
        ]
    elif tc == 1258876:
        filas += [
            fila("Log de error especifico con el elemento y la razon", "error mandatory path=MedicationRequest.category",
                 hay(lineas, ERR, "MedicationRequest.category")),
            fila("Recurso marcado como fallido de normalizacion", FALLIDO, hay(lineas, FALLIDO)),
            ["Enviado a la cola de fallidos", ">= 1 publicacion en rda-fhir-medication-routing-failed",
             str(fallidos), "PASA" if fallidos >= 1 else "FALLA", "Cloud Monitoring: topic/send_message_operation_count"],
            fila("No continua a resolucion de referencias", f"sin '{LISTO}'", hay(lineas, LISTO), pasa_si_hay=False),
            fila("No continua al enriquecimiento (consulta de Composition al Gobierno)", f"sin '{ENRIQUECE}'",
                 hay(lineas, ENRIQUECE), pasa_si_hay=False),
        ]
    else:
        filas += [
            fila("Log especifico del elemento opcional no normalizable (priority)", "warning path=MedicationRequest.priority",
                 hay(lineas, WARN, "priority")),
            fila("Log especifico del elemento opcional no normalizable (courseOfTherapyType)",
                 "warning path=MedicationRequest.courseOfTherapyType", hay(lineas, WARN, "courseOfTherapyType")),
            fila("Sin errores obligatorios", "0 lineas 'Normalization error (mandatory)'", hay(lineas, ERR), pasa_si_hay=False),
            fila("Continua el procesamiento del recurso", LISTO, hay(lineas, LISTO)),
        ]
    filas.append(["Publicaciones en topico rda-fhir-medication-routing-failed", "informativo", str(fallidos), "INFO",
                  "Puede incluir fallas posteriores a la normalizacion (ej. Composition)"])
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


def main():
    stamp = time.strftime("%Y%m%d%H%M%S")
    out = os.path.join("output", "HT_1242638", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ruta_log = os.path.join(out, f"log_rda_medications_{time.strftime('%Y%m%d')}.txt")
    flog = open(ruta_log, "w", encoding="utf-8")
    kube = subprocess.Popen(KUBECTL, stdout=flog, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    time.sleep(5)
    corridas = []
    try:
        solo = int(sys.argv[sys.argv.index("--tc") + 1]) if "--tc" in sys.argv else None
        for tc, titulo, construir in CASOS:
            if solo and tc != solo:
                continue
            recurso, extra = construir(stamp)
            data = json.dumps(recurso, ensure_ascii=False).encode("utf-8")
            pub = ps.publicar(data, ps.atributos("MedicationRequest", recurso["meta"]["versionId"]) |
                              {"origen": "QA-e2e_normalizacion_rda HT1242638"})
            print(f"[{tc}] publicado messageId={pub['messageId']} {pub['publicado_cot']} COT; esperando {ESPERA_S}s...",
                  flush=True)
            desde = datetime.strptime(pub["publicado_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            time.sleep(ESPERA_S)
            corridas.append((tc, titulo, pub, extra, desde, datetime.now(timezone.utc)))
    finally:
        time.sleep(5)
        kube.terminate()
        flog.close()

    todas = open(ruta_log, encoding="utf-8").read().splitlines()
    for tc, titulo, pub, extra, desde, hasta in corridas:
        lineas = [l for l in todas if desde - timedelta(seconds=2) <= _ts(l) <= hasta]
        m = ps.metricas(desde - timedelta(seconds=60), hasta)
        filas = evaluar(tc, lineas, m)
        ev = {"tc": tc, "titulo": titulo, "publicacion": pub, "extra": extra,
              "ventana_utc": [ps._iso(desde), ps._iso(hasta)], "metricas": m, "resultado": filas,
              "log_microservicio": lineas}
        fhir.guardar_json(f"{out}/TC_{tc}.json", ev)
        xlsx = f"{out}/Evidencia_TC_{tc}.xlsx"
        ps.guardar_xlsx(xlsx, tc, titulo, ev, filas)
        wb = load_workbook(xlsx)
        wb["Resultado"]["A1"] = f"HT 1242638 - TC {tc}: {titulo}"
        wb.save(xlsx)
        agregar_log(xlsx, lineas)
        print(f"[{tc}] messageId={pub['messageId']} | {len(lineas)} lineas de log")
        for f in filas:
            print(f"   {f[3]:<6} {f[0][:75]:<75} -> {str(f[2])[:120]}", flush=True)
    print(f"\nEvidencia: {os.path.abspath(out)}")


def _ts(linea):
    try:
        return datetime.strptime(linea[:26], "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


if __name__ == "__main__":
    main()
