#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mover_colas_devoluciones.py — qa-cli | SIIFA Glosas
Publica payloads en las colas RabbitMQ (CloudAMQP) y drena el servicio integrador.

Uso:
  set RABBIT_PASS=xxxx          (PowerShell: $env:RABBIT_PASS="xxxx")
  set SIIFA_APIKEY=xxxx

  python mover_colas_devoluciones.py --flujo devolucion
  python mover_colas_devoluciones.py --flujo respuesta --drenar
  python mover_colas_devoluciones.py --flujo todo --drenar --leer
"""
import argparse
import json
import os
import sys
import time

import requests

# ----------------------------------------------------------------- config ---
RABBIT = {
    "base": "https://exotic-cobalt-camel.rmq2.cloudamqp.com/api",
    "vhost": "siifa",
    "user": "qa_usr",
    "password": os.environ.get("RABBIT_PASS", ""),
}

API = {
    "url": "https://api.labsura.com/siifaintegrador/v1/integradores-facturas-devoluciones/facturas/proceso",
    "apikey": os.environ.get("SIIFA_APIKEY", ""),
}

FLUJOS = {
    "devolucion": {
        "process": "refund",
        "in":   "sura.siifa.devolution.refund.billing.queue",
        "sent": "sura.siifa.devolution.refund.sent.queue",
        "payload": {
            "billingNumber": "281323862",
            "nitContractor": "800088702",
            "internalId": 1,
            "nitContracting": "811013792",   # <-- verificar: difiere de respuesta/reiteracion
            "formulationDate": "2026-06-25T11:20:30Z",
            "refundValue": 447280048.00,
            "observation": "DEVOLUCION duplicada htv",
            "refundCode": "DE1601",
        },
    },
    "respuesta": {
        "process": "response",
        "in":   "sura.siifa.devolution.response.billing.queue",
        "sent": "sura.siifa.devolution.response.sent.queue",
        "payload": {
            "billingNumber": "281323862",
            "nitContractor": "800088702",
            "internalId": 1,
            "nitContracting": "800225057",
            "formulationDate": "2026-06-25T11:30:30Z",
            "refundValue": 447280048.00,
            "observation": "RESPUESTA qa 281323862",
            "refundCode": "RE9601",
        },
    },
    "reiteracion": {
        "process": "reiteration",
        "in":   "sura.siifa.devolution.reiterate.billing.queue",
        "sent": "sura.siifa.devolution.reiteration.sent.queue",
        "payload": {
            "billingNumber": "281323862",
            "nitContractor": "800088702",
            "internalId": 3,
            "nitContracting": "800225057",
            "formulationDate": "2026-06-25T11:50:30Z",
            "refundValue": 447280048.00,
            "observation": "REITERACION REITERADA 281323862",
            "refundCode": "DRE003",
        },
    },
}

ORDEN_TODO = ["devolucion", "respuesta", "reiteracion"]


# ---------------------------------------------------------------- helpers ---
def _auth():
    if not RABBIT["password"]:
        sys.exit("[ERROR] Falta la variable de entorno RABBIT_PASS")
    return (RABBIT["user"], RABBIT["password"])


def publicar(cola: str, payload: dict) -> None:
    url = f"{RABBIT['base']}/exchanges/{RABBIT['vhost']}/amq.default/publish"
    body = {
        "properties": {"content_type": "application/json"},
        "routing_key": cola,
        "payload": json.dumps(payload, ensure_ascii=False),
        "payload_encoding": "string",
    }
    r = requests.post(url, auth=_auth(), json=body, timeout=30)
    r.raise_for_status()
    routed = r.json().get("routed")
    print(f"  [PUBLISH] {cola} -> routed={routed}")
    if not routed:
        sys.exit(f"[ERROR] El mensaje NO fue ruteado a {cola}. ¿Existe la cola en el vhost '{RABBIT['vhost']}'?")


def drenar(process: str) -> dict:
    if not API["apikey"]:
        sys.exit("[ERROR] Falta la variable de entorno SIIFA_APIKEY")
    headers = {
        "x-apikey": API["apikey"],
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    r = requests.post(API["url"], params={"process": process}, headers=headers, timeout=90)
    body = r.json()
    print(f"  [DRAIN]   process={process} -> {r.status_code} | {body.get('message', body)}")
    if r.status_code != 200 or body.get("status") != "SUCCESS":
        sys.exit(f"[ERROR] El drenado de '{process}' no fue exitoso: {body}")
    return body


def leer_sent(cola: str, count: int = 5) -> list:
    """Lee mensajes de la sent.queue SIN consumirlos (requeue=true)."""
    url = f"{RABBIT['base']}/queues/{RABBIT['vhost']}/{cola}/get"
    body = {
        "count": count,
        "ackmode": "ack_requeue_true",
        "encoding": "auto",
        "truncate": 50000,
    }
    r = requests.post(url, auth=_auth(), json=body, timeout=30)
    r.raise_for_status()
    msgs = []
    for m in r.json():
        try:
            msgs.append(json.loads(m["payload"]))
        except (json.JSONDecodeError, KeyError):
            msgs.append({"_raw": m.get("payload", "")})
    print(f"  [SENT]    {cola} -> {len(msgs)} mensaje(s) leídos (sin consumir)")
    for i, m in enumerate(msgs, 1):
        resumen = json.dumps(m, ensure_ascii=False)
        print(f"            #{i}: {resumen[:300]}{'...' if len(resumen) > 300 else ''}")
    return msgs


def ejecutar_flujo(nombre: str, hacer_drenado: bool, hacer_lectura: bool, espera: int) -> None:
    flujo = FLUJOS[nombre]
    print(f"\n=== Flujo: {nombre.upper()} (process={flujo['process']}) ===")
    publicar(flujo["in"], flujo["payload"])
    if hacer_drenado:
        drenar(flujo["process"])
        if espera:
            print(f"  [WAIT]    {espera}s para procesamiento asíncrono...")
            time.sleep(espera)
    if hacer_lectura:
        leer_sent(flujo["sent"])


# ------------------------------------------------------------------- main ---
def main():
    ap = argparse.ArgumentParser(description="Publicar y drenar colas de devoluciones SIIFA")
    ap.add_argument("--flujo", choices=list(FLUJOS) + ["todo"], required=True)
    ap.add_argument("--drenar", action="store_true", help="Ejecutar el servicio drenador tras publicar")
    ap.add_argument("--leer", action="store_true", help="Leer la sent.queue tras drenar (no consume)")
    ap.add_argument("--espera", type=int, default=10, help="Segundos de espera tras drenar (default 10)")
    args = ap.parse_args()

    flujos = ORDEN_TODO if args.flujo == "todo" else [args.flujo]
    for nombre in flujos:
        ejecutar_flujo(nombre, args.drenar, args.leer, args.espera)

    print("\n[OK] Ejecución finalizada.")


if __name__ == "__main__":
    main()
