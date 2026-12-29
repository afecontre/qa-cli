#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
e2e_pagos_arl.py — qa-cli | SIIFA Seguimiento a Pagos (SAP ARL)
Robot E2E de las HT 1236964 (desencolamiento de pagos), 1236962 (reporte
SeguimientoFacturaPago) y 1236963 (cambio de estado). Publica en el exchange
ARL real, dispara el job del integrador, consulta la BD y las colas de
respuesta, y deja la evidencia de cada TC en output/ejecuciones/.

Reglas aprendidas del ambiente:
  - Publicar al exchange con su routing key (ruta real de SAP), no a amq.default.
  - El job es asincrono: POST ?process=payment|paymentstatus&segment=ARL -> 202 RUNNING + jobId.
  - Correlacionar SIEMPRE por bankReference de esta corrida (prefijo QA<run>).
  - Colas de respuesta: leer con ack_requeue_true -> no consume mensajes.
  - issueDate = ayer: "ahora" choca con la validacion de fecha futura por zona horaria.
  - amount = 1: las facturas de prueba ya tienen pagos; montos altos dan 400 "excede el saldo disponible".
  - La API /v1/facturas ignora 'Pagina' (siempre devuelve las mismas); 1364674698 sin saldo, 1364674697 con saldo (2026-10-05).
  - Ciclo del pago: PENDING (persistido) -> resuelve factura/cuentas en SIIFA -> COMPLETED | FAILED_REPORTED (~60 s).

Uso:
  python e2e_pagos_arl.py --fase pagos
  python e2e_pagos_arl.py --fase pagos --tc 1286204 1286209
  python e2e_pagos_arl.py --fase estados   (usa pagos COMPLETED sin cambio de estado; requiere 7)
"""
import argparse
import json
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import psycopg2
import requests

from e2e_devoluciones import cargar_credenciales_ps1, rabbit_headers

RAIZ = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(RAIZ, "output", "ejecuciones")
RABBIT = {"base": "https://exotic-cobalt-camel.rmq2.cloudamqp.com/api", "vhost": "siifa", "user": "qa_usr"}
API = "https://api.labsura.com/siifaintegrador/v1"
JOB_URL = f"{API}/integradores-facturas-pagos/facturas/pagos"
BD = {"host": "35.185.27.40", "port": 5432, "dbname": "db-siifa-integrador", "user": "postgres"}
ESQ = "sc_siifa_payment_integrator"
NIT_CONTRACTOR = "811007832"   # emisor (prestador)
NIT_CONTRACTING = "890903790"  # adquiriente ARL
COL = timezone(timedelta(hours=-5))


def topic(t):
    p = f"sura.siifa.invoice.{t}"
    return {"exchange": f"{p}.exchange", "routing": f"{p}.routing", "queue": f"{p}.queue", "dlq": f"{p}.queue.DLQ"}


T_PAGO, T_PAGO_RESP = topic("payment.arl"), topic("payment.response.arl")
T_EST, T_EST_RESP = topic("payment.state.arl"), topic("payment.state.response.arl")


# ================================================================== infra ===
def facturas(radicadas=True, n=20):
    """La API pagina de a 10 sin importar TamanoPagina -> se recorren paginas hasta juntar n."""
    h = {"x-apikey": os.environ["SIIFA_APIKEY"], "Business-Line": NIT_CONTRACTING, "Accept": "application/json"}
    out, pagina = [], 1
    while len(out) < n:
        p = {"NitEmisor": NIT_CONTRACTOR, "NitAdquiriente": NIT_CONTRACTING, "TieneRadicado": str(radicadas).lower(),
             "Pagina": pagina, "TamanoPagina": n}
        r = requests.get(f"{API}/facturas", params=p, headers=h, timeout=180)
        r.raise_for_status()
        j = r.json()
        out += [{"numero": f["numeroFactura"], "emision": f["fechaEmision"][:10]} for f in j.get("resultado") or []]
        if pagina >= (j.get("totalPaginas") or 1):
            break
        pagina += 1
    return out[:n]


def publicar(t, payload, crudo=None):
    """Publica al exchange real. `crudo` permite enviar un cuerpo no-JSON (caso de mensaje mal formado)."""
    url = f"{RABBIT['base']}/exchanges/{RABBIT['vhost']}/{t['exchange']}/publish"
    body = {"properties": {"delivery_mode": 2, "content_type": "application/json", "app_id": "qa-cli"},
            "routing_key": t["routing"], "payload": crudo if crudo is not None else json.dumps(payload, ensure_ascii=False),
            "payload_encoding": "string"}
    r = requests.post(url, headers=rabbit_headers(RABBIT), json=body, timeout=30)
    r.raise_for_status()
    return r.json()


def cola(nombre):
    r = requests.get(f"{RABBIT['base']}/queues/{RABBIT['vhost']}/{nombre}", headers=rabbit_headers(RABBIT), timeout=30)
    r.raise_for_status()
    j = r.json()
    return {"messages": j.get("messages", 0), "consumers": j.get("consumers", 0)}


def leer_cola(nombre, n=500):
    url = f"{RABBIT['base']}/queues/{RABBIT['vhost']}/{nombre}/get"
    r = requests.post(url, headers=rabbit_headers(RABBIT), json={"count": n, "ackmode": "ack_requeue_true", "encoding": "auto"}, timeout=60)
    r.raise_for_status()
    return [m["payload"] for m in r.json()]


def disparar_job(process):
    h = {"x-apikey": os.environ["SIIFA_APIKEY"], "Content-Type": "application/json"}
    r = requests.post(JOB_URL, params={"process": process, "segment": "ARL"}, headers=h, timeout=120)
    try:
        body = r.json()
    except ValueError:
        body = r.text
    print(f"  [JOB] process={process} segment=ARL -> {r.status_code} {body}")
    return {"http": r.status_code, "body": body, "at": datetime.now(timezone.utc).isoformat()}


def bd():
    con = psycopg2.connect(password=os.environ["BD_PASS"], connect_timeout=15, **BD)
    con.autocommit = True
    return con


def filas(con, tabla, refs):
    cur = con.cursor()
    cur.execute(f"select * from {ESQ}.{tabla} where bank_reference = any(%s) order by 1", (list(refs),))
    cols = [d[0] for d in cur.description]
    return [{c: (v.isoformat() if hasattr(v, "isoformat") else (float(v) if type(v).__name__ == "Decimal" else v))
             for c, v in zip(cols, r)} for r in cur.fetchall()]


def esperar(con, tabla, refs, cola_in, timeout=420, cada=20):
    """Espera a que la cola de entrada se vacie y cada referencia tenga fila con estado final."""
    fin = time.time() + timeout
    while True:
        rows = filas(con, tabla, refs)
        # PENDING sin attempt_message = aun no se reporta a SIIFA; con attempt_message = quedo para reintento
        vistos = {r["bank_reference"] for r in rows if r.get("attempt_message") or r.get("status") not in (None, "", "PENDING")}
        pend = cola(cola_in)["messages"]
        print(f"  [BD] {len(vistos)}/{len(refs)} referencias con estado | cola entrada={pend}")
        if (vistos >= set(refs) and pend == 0) or time.time() > fin:
            return rows
        time.sleep(cada)


# ================================================================ casos ===
def base_pago(factura, ref, issue):
    return {"nitContracting": NIT_CONTRACTING, "nitContractor": NIT_CONTRACTOR, "billingNumber": factura,
            "originBankAccount": "00125616101", "originBankCode": 7, "destinationBankAccount": "2323232323",
            "destinationBankCode": 13, "sourceCode": 111002, "subSourceCode": 112005, "amount": 1,
            "issueDate": issue, "bankReference": ref, "observation": ""}


def casos_pago(run, rad, sin_rad):
    """(tcs, descripcion, esperado, factura, cambios). esperado: 'ok' | 'rechazo'."""
    ayer = (datetime.now(COL) - timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
    futuro = (ayer + timedelta(days=6)).isoformat()
    f = iter(rad)
    c = []

    def add(tcs, desc, esp, cambios=None, factura=None):
        fac = factura or next(f)
        c.append({"tcs": tcs, "desc": desc, "esperado": esp, "factura": fac["numero"], "emision": fac["emision"],
                  "cambios": cambios or {}})

    add(["1286204", "1286206", "1286224", "1286225"], "Pago ARL valido (sin IdContratoAnticipo)", "ok")
    add(["1286226"], "Segundo pago valido en el mismo lote (unicidad de id)", "ok")
    add(["1286209", "1286227", "1286231"], "Valor igual a 0", "rechazo", {"amount": 0})
    add(["1286210"], "Valor negativo", "rechazo", {"amount": -1})
    add(["1286211"], "Fecha de pago futura", "rechazo", {"issueDate": futuro})
    fac = next(f)
    antes = (datetime.fromisoformat(fac["emision"]).replace(hour=10, tzinfo=COL) - timedelta(days=1)).isoformat()
    add(["1286212"], f"Fecha de pago anterior a la emision/radicacion ({fac['emision']})", "rechazo", {"issueDate": antes}, fac)
    add(["1286214"], "Codigo de fuente/subfuente invalido", "rechazo", {"sourceCode": 999999, "subSourceCode": 999999})
    add(["1286215"], "Cuenta bancaria destino inexistente", "rechazo", {"destinationBankAccount": "9999999999"})
    add(["1286216"], "Factura sin radicacion previa", "rechazo", factura=sin_rad[0])
    add(["1286217", "1286228"], "Factura inexistente en SIIFA", "rechazo", factura={"numero": f"QA{run}NOEXISTE", "emision": "-"})
    add(["1286218"], "Referencia bancaria de 30 caracteres", "ok", {"bankReference": "__30__"})
    add(["1286219"], "Referencia bancaria de 31 caracteres", "rechazo", {"bankReference": "__31__"})
    add(["1286222", "1286230"], "NIT contratante distinto al adquiriente de la factura", "rechazo", {"nitContracting": "800088702"})

    for i, k in enumerate(c, 1):
        ref = f"QA{run}{i:02d}"
        largo = {"__30__": 30, "__31__": 31}.get(k["cambios"].get("bankReference"))
        if largo:
            ref = (ref + "X" * largo)[:largo]
        k["payload"] = {**base_pago(k["factura"], ref, ayer.isoformat()), **k["cambios"], "bankReference": ref,
                        "observation": f"QA {run} TC {'/'.join(k['tcs'])}"}
    return c


# ============================================================== ejecucion ===
def guardar(carpeta, nombre, data):
    with open(os.path.join(carpeta, nombre), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1, default=str)


def evidencia_tc(carpeta, caso, extra):
    """Un .txt por TC, listo para adjuntar en ADO."""
    for tc in caso["tcs"]:
        with open(os.path.join(carpeta, f"TC_{tc}.txt"), "a", encoding="utf-8") as fh:
            fh.write(f"=== TC {tc} | {caso['desc']} | esperado: {caso['esperado']}\n")
            fh.write(json.dumps({k: v for k, v in caso.items() if k != "tcs"} | extra, ensure_ascii=False, indent=1, default=str))
            fh.write("\n\n")


def fase_pagos(args):
    run = uuid.uuid4().hex[:6].upper()
    carpeta = os.path.join(SALIDA, f"ARL_pagos_{datetime.now():%Y%m%d_%H%M%S}")
    os.makedirs(carpeta)
    print(f"[RUN] {run} -> {carpeta}")

    topo = {t["exchange"]: cola(t["queue"]) for t in (T_PAGO, T_PAGO_RESP, T_EST, T_EST_RESP)}
    print("  [RABBIT] estado inicial:", topo)
    if topo[T_PAGO["exchange"]]["messages"]:
        sys.exit(f"[ABORT] {T_PAGO['queue']} ya tiene mensajes ajenos; no se mezcla la corrida.")

    # Una sola factura CON saldo para todos los casos: asi el rechazo de un negativo viene solo del campo alterado.
    # (la API de facturas ignora 'Pagina' y las primeras ya no tienen saldo -> se pasa explicita)
    rad = [{"numero": args.factura, "emision": args.emision}] * 20
    sin_rad = facturas(False, 3)
    casos = casos_pago(run, rad, sin_rad)
    if args.tc:
        casos = [c for c in casos if set(c["tcs"]) & set(args.tc)]
    refs = [c["payload"]["bankReference"] for c in casos]

    for c in casos:
        c["publicacion"] = publicar(T_PAGO, c["payload"])
        print(f"  [PUBLISH] {c['payload']['bankReference']:<32} routed={c['publicacion'].get('routed')} | {c['desc']}")
    job = disparar_job("payment")
    con = bd()
    rows = esperar(con, "payments", refs, T_PAGO["queue"])
    resp = [m for m in leer_cola(T_PAGO_RESP["queue"]) if any(r in m for r in refs)]
    dlq = cola(T_PAGO["dlq"])

    resumen = []
    for c in casos:
        ref = c["payload"]["bankReference"]
        mis = [r for r in rows if r["bank_reference"] == ref]
        eventos = [m for m in resp if ref in m]
        estado = mis[0]["status"] if mis else None
        if c["esperado"] == "ok":
            res = "PASSED" if estado == "COMPLETED" else "FAILED"
        else:  # PENDING = queda para reintento, contradice "no reintentar ante error de negocio"
            res = "FAILED" if estado == "COMPLETED" else ("REVISAR" if estado == "PENDING" else "PASSED")
        evidencia_tc(carpeta, c, {"job": job, "filas_bd_payments": mis, "eventos_cola_respuesta": eventos, "dlq": dlq, "resultado": res})
        resumen.append((res, "/".join(c["tcs"]), ref, estado, mis[0].get("response_status_code") if mis else None, c["desc"]))

    guardar(carpeta, "evidencia.json", {"run": run, "topologia_inicial": topo, "job": job, "casos": casos,
                                        "filas": rows, "eventos_respuesta": resp, "dlq": dlq})
    print("\n[RESUMEN]")
    for r in resumen:
        print("  {:<7} {:<32} {:<32} {:<10} {:<5} {}".format(*[str(x) for x in r]))
    print(f"\nEvidencia: {carpeta}")


def pagos_1402(con, n):
    """Pagos ARL reportados (COMPLETED, con IdSeguimientoFacturaPago) que aun no tienen cambio de estado."""
    cur = con.cursor()
    cur.execute(f"""select p.bank_reference, p.billing_number, p.nit_contracting, p.nit_contractor, p.amount, p.payment_tracking_siifa_id
                    from {ESQ}.payments p
                    where p.segment = 'ARL' and p.status = 'COMPLETED' and p.payment_tracking_siifa_id is not null
                      and not exists (select 1 from {ESQ}.payment_status s where s.bank_reference = p.bank_reference)
                    order by p.payment_id""")
    out = [dict(zip(("ref", "factura", "contracting", "contractor", "amount", "id_seg"), r)) for r in cur.fetchall()]
    if len(out) < n:
        sys.exit(f"[ABORT] Se necesitan {n} pagos COMPLETED sin cambio de estado y hay {len(out)}: corre antes --fase pagos.")
    return out[:n]


def msg_estado(pago, estado, obs):
    m = {"nitContractor": pago["contractor"], "nitContracting": pago["contracting"], "billingNumber": pago["factura"],
         "invoiceStatus": str(estado), "amount": float(pago["amount"]), "bankReference": pago["ref"]}
    if obs is not None:
        m["observacion"] = obs
    return m


def casos_estado(run, pagos):
    """Lote 1. El caso de transicion no permitida va en un lote 2 sobre el pago que paso a 1404."""
    p = iter(pagos)
    obs = f"QA {run} cambio de estado"
    c = []

    def add(tcs, desc, esp, msg, pago):
        c.append({"tcs": tcs, "desc": desc, "esperado": esp, "id_seg": pago.get("id_seg"), "payload": msg})

    a = next(p); add(["1286237"], "Cambio 1402 -> 1404 (pago recibido)", "ok", msg_estado(a, 1404, obs), a)
    b = next(p); add(["1286238"], "Cambio 1402 -> 1405 (pago no recibido)", "ok", msg_estado(b, 1405, obs), b)
    x = next(p); add(["1286239"], "Cambio a 1404 sin observacion", "ok", msg_estado(x, 1404, None), x)
    x = next(p); add(["1286240"], "Observacion de 1000 caracteres", "ok", msg_estado(x, 1404, ("QA " + run + " ").ljust(1000, "X")), x)
    x = next(p); add(["1286241"], "Observacion de 1001 caracteres", "rechazo", msg_estado(x, 1404, ("QA " + run + " ").ljust(1001, "X")), x)
    x = next(p); add(["1286242"], "Codigo de estado no permitido (1403)", "rechazo", msg_estado(x, 1403, obs), x)
    x = next(p); add(["1286246"], "NIT del prestador distinto al contratista de la factura",
                     "rechazo", {**msg_estado(x, 1404, obs), "nitContractor": "800088702"}, x)
    fake = {"ref": f"QE{run}NOEXISTE", "factura": a["factura"], "contracting": a["contracting"],
            "contractor": a["contractor"], "amount": 1, "id_seg": None}
    add(["1286243"], "Pago (bankReference) inexistente en SIIFA", "rechazo", msg_estado(fake, 1404, obs), fake)
    falt = {k: v for k, v in msg_estado(fake, 1404, obs).items() if k not in ("bankReference", "invoiceStatus")}
    add(["1286249"], "Mensaje sin bankReference ni invoiceStatus", "rechazo", falt, fake)
    transicion = {"tcs": ["1286244"], "desc": "Transicion no permitida: pago ya en 1404 pasa a 1405", "esperado": "rechazo",
                  "id_seg": a["id_seg"], "payload": msg_estado(a, 1405, obs)}
    return c, transicion


def correr_lote(con, casos, carpeta, job_nombre):
    for c in casos:
        c["publicacion"] = publicar(T_EST, c["payload"])
        print(f"  [PUBLISH] {c['payload'].get('bankReference', '(sin ref)'):<22} {c['payload'].get('invoiceStatus', '-'):<5} "
              f"routed={c['publicacion'].get('routed')} | {c['desc']}")
    job = disparar_job("paymentstatus")
    refs = [c["payload"]["bankReference"] for c in casos if "bankReference" in c["payload"]]
    rows = esperar(con, "payment_status", refs, T_EST["queue"])
    resp = [m for m in leer_cola(T_EST_RESP["queue"]) if any(r in m for r in refs)]
    dlq = cola(T_EST["dlq"])
    resumen = []
    for c in casos:
        ref = c["payload"].get("bankReference")
        st = str(c["payload"].get("invoiceStatus"))
        mis = [r for r in rows if r["bank_reference"] == ref and str(r.get("invoice_status")) == st] if ref else []
        eventos = [m for m in resp if ref and ref in m]
        estado = mis[-1]["status"] if mis else None
        if c["esperado"] == "ok":
            res = "PASSED" if estado == "COMPLETED" else "FAILED"
        else:
            res = "FAILED" if estado == "COMPLETED" else ("REVISAR" if estado == "PENDING" else "PASSED")
        evidencia_tc(carpeta, c, {"job": job, "filas_bd_payment_status": mis, "eventos_cola_respuesta": eventos,
                                  "dlq": dlq, "resultado": res})
        resumen.append((res, "/".join(c["tcs"]), ref, estado, mis[-1].get("response_status_code") if mis else None, c["desc"]))
    return {"job": job, "filas": rows, "eventos": resp, "dlq": dlq}, resumen


def fase_estados(args):
    run = uuid.uuid4().hex[:6].upper()
    carpeta = os.path.join(SALIDA, f"ARL_estados_{datetime.now():%Y%m%d_%H%M%S}")
    os.makedirs(carpeta)
    print(f"[RUN] {run} -> {carpeta}")
    topo = {t["exchange"]: cola(t["queue"]) for t in (T_EST, T_EST_RESP)}
    print("  [RABBIT] estado inicial:", topo)
    if topo[T_EST["exchange"]]["messages"]:
        sys.exit(f"[ABORT] {T_EST['queue']} ya tiene mensajes ajenos; no se mezcla la corrida.")
    con = bd()
    casos, transicion = casos_estado(run, pagos_1402(con, 7))
    if args.tc:
        casos = [c for c in casos if set(c["tcs"]) & set(args.tc)]

    print("[LOTE 1]")
    ev1, resumen = correr_lote(con, casos, carpeta, "lote1")
    ev2 = None
    paso_1404 = any(r[0] == "PASSED" and r[1] == "1286237" for r in resumen)
    if paso_1404 and (not args.tc or "1286244" in args.tc):
        print("[LOTE 2] transicion no permitida sobre el pago que ya quedo en 1404")
        ev2, r2 = correr_lote(con, [transicion], carpeta, "lote2")
        resumen += r2

    guardar(carpeta, "evidencia.json", {"run": run, "topologia_inicial": topo, "casos": casos, "transicion": transicion,
                                        "lote1": ev1, "lote2": ev2})
    print("\n[RESUMEN]")
    for r in resumen:
        print("  {:<7} {:<10} {:<22} {:<16} {:<5} {}".format(*[str(x) for x in r]))
    print(f"\nEvidencia: {carpeta}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fase", choices=["pagos", "estados"], required=True)
    ap.add_argument("--tc", nargs="*", help="Filtra por ID de TC en ADO")
    ap.add_argument("--factura", default="1364674697", help="Factura ARL radicada con saldo disponible")
    ap.add_argument("--emision", default="2026-09-23", help="Fecha de emision de --factura (YYYY-MM-DD)")
    args = ap.parse_args()
    for k in ("RABBIT_PASS", "SIIFA_APIKEY", "BD_PASS"):
        os.environ.pop(k, None)
    cargar_credenciales_ps1(os.path.join(RAIZ, "set_env.ps1"))
    fase_estados(args) if args.fase == "estados" else fase_pagos(args)


if __name__ == "__main__":
    main()
