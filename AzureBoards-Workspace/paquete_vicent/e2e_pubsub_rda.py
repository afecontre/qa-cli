# -*- coding: utf-8 -*-
"""
e2e_pubsub_rda.py - Ejecuta los TCs de la HT 1242637
"Desencolamiento de MedicationRequestAddressing de Pub/Sub" (rda-medications-ms) en QA.

  TC 1258872  Mensaje valido (MedicationRequest real creado en el FHIR store) -> desencola + ACK.
  TC 1258873  Mensaje con JSON mal formado -> error en log + ACK.
  TC 1258874  Mensaje con recurso FHIR de otro tipo (Patient) -> error en log + ACK.

El FHIR store RDAMedicamentos-R4 NO tiene notificationConfigs, asi que el mensaje se publica
directo en el topico imitando la notificacion de Healthcare API (sendFullResource): data = recurso
JSON, atributos action / resourceType / payloadType / versionId / lastUpdatedTime.

El ACK se verifica con Cloud Monitoring (no hay permiso de logs): ack_message_count de la
suscripcion sube y num_undelivered_messages vuelve a 0. Lo de "registra en logs" queda PENDIENTE
con la ventana horaria exacta para pedir el log al equipo.

Cada mensaje se publica por separado y se esperan ESPERA_S segundos antes de medir, para poder
atribuir las metricas a cada caso (la suscripcion tuvo 0 ACK en los 7 dias previos).

Requiere: $env:GCP_TOKEN (gcloud auth print-access-token). El token NUNCA se guarda en la evidencia.

Uso:
  python e2e_pubsub_rda.py                 # ejecuta los 3 TCs (~16 min)
  python e2e_pubsub_rda.py --solo-metricas # solo muestra las metricas actuales (no publica nada)
  python e2e_pubsub_rda.py --espera 180    # segundos de espera por caso antes de medir

Evidencia: output/HT_1242637/<timestamp>/  (Evidencia_TC_<id>.xlsx + TC_<id>.json)
"""
import base64
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

import e2e_fhir_direccionamiento as fhir

PROYECTO = "gcp-relevant-ws1-interoper-qa"
TOPICO = f"projects/{PROYECTO}/topics/rda-fhir-medication-routing"
SUSCRIPCION = "rda-fhir-medication-routing-sub"
TOPICO_FALLIDOS = "rda-fhir-medication-routing-failed"
PLANTILLA = "c13496a6-6a37-43f3-9569-39c276801cdb"
ESPERA_S = int(sys.argv[sys.argv.index("--espera") + 1]) if "--espera" in sys.argv else 300
TIMEOUT = 60
COT = timezone(timedelta(hours=-5))

METRICAS = [
    ("ACK de la suscripcion", "pubsub.googleapis.com/subscription/ack_message_count",
     f'resource.labels.subscription_id="{SUSCRIPCION}"', "suma"),
    ("Mensajes sin entregar (backlog)", "pubsub.googleapis.com/subscription/num_undelivered_messages",
     f'resource.labels.subscription_id="{SUSCRIPCION}"', "ultimo"),
    ("Antiguedad mensaje sin ACK (s)", "pubsub.googleapis.com/subscription/oldest_unacked_message_age",
     f'resource.labels.subscription_id="{SUSCRIPCION}"', "ultimo"),
    ("Publicaciones en topico -failed", "pubsub.googleapis.com/topic/send_message_operation_count",
     f'resource.labels.topic_id="{TOPICO_FALLIDOS}"', "suma"),
]


def _h():
    return {"Authorization": f"Bearer {os.environ['GCP_TOKEN'].strip()}", "Content-Type": "application/json"}


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cot(dt):
    return dt.astimezone(COT).strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------- pub/sub ----
def publicar(data_bytes, atributos):
    msg = {"data": base64.b64encode(data_bytes).decode(), "attributes": atributos}
    t = datetime.now(timezone.utc)
    r = requests.post(f"https://pubsub.googleapis.com/v1/{TOPICO}:publish", headers=_h(),
                      json={"messages": [msg]}, timeout=TIMEOUT)
    r.raise_for_status()
    return {"messageId": r.json()["messageIds"][0], "publicado_utc": _iso(t), "publicado_cot": _cot(t),
            "topico": TOPICO, "atributos": atributos, "data": data_bytes.decode("utf-8", "replace")}


def metricas(desde, hasta):
    out = []
    for nombre, tipo, filtro, agg in METRICAS:
        r = requests.get(f"https://monitoring.googleapis.com/v3/projects/{PROYECTO}/timeSeries", headers=_h(),
                         params={"filter": f'metric.type="{tipo}" AND {filtro}',
                                 "interval.startTime": _iso(desde), "interval.endTime": _iso(hasta)},
                         timeout=TIMEOUT)
        r.raise_for_status()
        puntos = [(p["interval"]["endTime"], int(p["value"].get("int64Value", 0)))
                  for ts in r.json().get("timeSeries", []) for p in ts["points"]]
        puntos.sort()
        valor = sum(v for _, v in puntos) if agg == "suma" else (puntos[-1][1] if puntos else 0)
        out.append({"metrica": nombre, "tipo": tipo, "agregado": agg, "valor": valor, "puntos": puntos})
    return {m["metrica"]: m for m in out}


# ------------------------------------------------------------ mensajes ----
def atributos(resource_type, version="1"):
    return {"action": "CreateResource", "resourceType": resource_type, "payloadType": "FullResource",
            "versionId": version, "lastUpdatedTime": datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S UTC"),
            "origen": "QA-e2e_pubsub_rda HT1242637"}


def mensaje_valido(stamp):
    plantilla = fhir.obtener_plantilla(PLANTILLA)
    ident = f"QA-PUBSUB-{stamp}-OK"
    ev = fhir.llamar("POST", f"{fhir.BASE}/MedicationRequest", fhir.payload_valido(plantilla, ident))
    if ev["response"]["status"] not in (200, 201):
        raise SystemExit(f"[ERROR] No se pudo crear el MedicationRequest base: {ev['response']}")
    recurso = ev["response"]["body"]
    data = json.dumps(recurso, ensure_ascii=False).encode("utf-8")
    return data, atributos("MedicationRequest", recurso["meta"]["versionId"]), \
        {"identifier": ident, "recurso_creado": f"MedicationRequest/{recurso['id']}", "creacion_fhir": ev}


def mensaje_json_malformado(stamp):
    data = ('{"resourceType": "MedicationRequest", "id": "QA-PUBSUB-%s-JSON", "status": "active", '
            '"intent": "order", "subject": {"identifier": {"value": "QA"' % stamp).encode("utf-8")
    return data, atributos("MedicationRequest"), {"nota": "JSON truncado: faltan cierres de llaves"}


def mensaje_tipo_incorrecto(stamp):
    recurso = {"resourceType": "Patient", "id": f"QA-PUBSUB-{stamp}-PAT",
               "identifier": [{"system": fhir.SISTEMA_ID, "value": f"QA-PUBSUB-{stamp}-PAT"}],
               "name": [{"family": "QA", "given": ["Prueba Pub/Sub"]}], "gender": "unknown"}
    return json.dumps(recurso, ensure_ascii=False).encode("utf-8"), atributos("Patient"), \
        {"nota": "Recurso FHIR Patient valido en lugar de MedicationRequest"}


CASOS = [
    (1258872, "Desencolamiento y ACK de un MedicationRequestAddressing valido", mensaje_valido),
    (1258873, "Error de parsing y ACK de un mensaje con JSON mal formado", mensaje_json_malformado),
    (1258874, "Error de validacion y ACK de un mensaje con tipo de recurso FHIR incorrecto", mensaje_tipo_incorrecto),
]


# ---------------------------------------------------------- evaluacion ----
def evaluar(tc, m):
    ack = m["ACK de la suscripcion"]["valor"]
    backlog = m["Mensajes sin entregar (backlog)"]["valor"]
    edad = m["Antiguedad mensaje sin ACK (s)"]["valor"]
    fallidos = m["Publicaciones en topico -failed"]["valor"]
    pend = "Sin permiso de logs (kubectl / Cloud Logging). Pedir al equipo el log de rda-medications-ms en la ventana indicada."
    filas = [
        ["Mensaje publicado en rda-fhir-medication-routing", "messageId asignado", "OK", "PASA", ""],
        ["El microservicio desencola y confirma (ACK)", ">= 1 ACK en la ventana", f"{ack} ACK",
         "PASA" if ack >= 1 else "FALLA", "Cloud Monitoring: subscription/ack_message_count"],
        ["No queda pendiente de reentrega", "backlog 0", f"backlog {backlog} (antiguedad {edad}s)",
         "PASA" if backlog == 0 else "FALLA", "subscription/num_undelivered_messages"],
    ]
    if tc == 1258872:
        filas.append(["Extrae y registra en log el MedicationRequestAddressing (JSON, resourceType=MedicationRequest)",
                      "log con el recurso", "no verificable", "PENDIENTE", pend])
    else:
        filas.append(["Registra en log el error de parsing/validacion", "log de error", "no verificable",
                      "PENDIENTE", pend])
    filas.append(["Publicaciones en topico rda-fhir-medication-routing-failed", "informativo", str(fallidos),
                  "INFO", "Indica si el ms deriva el mensaje al topico de fallidos"])
    return filas


# ------------------------------------------------------------ evidencia ----
def guardar_xlsx(ruta, tc, titulo, ev, filas):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.append([f"HT 1242637 - TC {tc}: {titulo}"])
    ws["A1"].font = Font(bold=True, size=12)
    pub = ev["publicacion"]
    for k, v in [("Topico", pub["topico"]), ("Suscripcion", SUSCRIPCION), ("messageId", pub["messageId"]),
                 ("Publicado (hora Colombia)", pub["publicado_cot"]), ("Publicado (UTC)", pub["publicado_utc"]),
                 ("Ventana medida (UTC)", f"{ev['ventana_utc'][0]}  a  {ev['ventana_utc'][1]}")]:
        ws.append([k, v])
        ws.cell(ws.max_row, 1).font = Font(bold=True)
    ws.append([])
    ws.append(["Validacion", "Esperado", "Obtenido", "Resultado", "Nota"])
    for c in ws[ws.max_row]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = fhir.AZUL
    for f in filas:
        ws.append(f)
        fill = {"PASA": fhir.VERDE, "FALLA": fhir.ROJO, "INFO": None}.get(f[3], fhir.AMARILLO)
        for c in ws[ws.max_row]:
            if fill:
                c.fill = fill
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate([48, 26, 30, 13, 70], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws2 = wb.create_sheet("Mensaje publicado")
    ws2.append(["Atributo", "Valor"])
    for k, v in pub["atributos"].items():
        ws2.append([k, v])
    ws2.append([])
    ws2.append(["data (payload)", pub["data"][:32000]])
    for c in ws2[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = fhir.AZUL
    ws2.column_dimensions["A"].width = 20
    ws2.column_dimensions["B"].width = 120
    ws2.cell(ws2.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top")

    ws3 = wb.create_sheet("Metricas Monitoring")
    ws3.append(["Metrica", "Punto (UTC)", "Valor"])
    for c in ws3[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = fhir.AZUL
    for m in ev["metricas"].values():
        for t, v in m["puntos"] or [("(sin puntos en la ventana)", 0)]:
            ws3.append([m["metrica"], t, v])
    for i, w in enumerate([36, 26, 10], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w
    wb.save(ruta)


def main():
    if "--solo-metricas" in sys.argv:
        ahora = datetime.now(timezone.utc)
        for m in metricas(ahora - timedelta(hours=24), ahora).values():
            print(f"{m['metrica']:<36} {m['valor']}")
        return

    stamp = time.strftime("%Y%m%d%H%M%S")
    out = os.path.join("output", "HT_1242637", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    resumen = []
    for tc, titulo, construir in CASOS:
        data, attrs, extra = construir(stamp)
        pub = publicar(data, attrs)
        print(f"[{tc}] publicado messageId={pub['messageId']} {pub['publicado_cot']} COT; esperando {ESPERA_S}s...",
              flush=True)
        desde = datetime.strptime(pub["publicado_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) \
            - timedelta(seconds=60)
        time.sleep(ESPERA_S)
        hasta = datetime.now(timezone.utc)
        m = metricas(desde, hasta)
        filas = evaluar(tc, m)
        ev = {"tc": tc, "titulo": titulo, "publicacion": pub, "extra": extra,
              "ventana_utc": [_iso(desde), _iso(hasta)], "metricas": m, "resultado": filas}
        fhir.guardar_json(f"{out}/TC_{tc}.json", ev)
        guardar_xlsx(f"{out}/Evidencia_TC_{tc}.xlsx", tc, titulo, ev, filas)
        for f in filas:
            print(f"   {f[3]:<10} {f[0][:70]:<70} -> {f[2]}", flush=True)
        resumen.append((tc, pub["messageId"], pub["publicado_cot"], [f[3] for f in filas]))

    print(f"\nEvidencia: {os.path.abspath(out)}")
    for r in resumen:
        print(r)


if __name__ == "__main__":
    main()
