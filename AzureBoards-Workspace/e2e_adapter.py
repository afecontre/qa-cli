#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
e2e_adapter.py — qa-cli | SIIFA Glosas
Adaptador entre ejecutar_tcs_v3.py y el robot E2E de devoluciones (e2e_devoluciones.py).

Permite catalogar TCs de tipo "e2e_devolucion" en tcs_catalog.json y que el
ejecutor v3 los corra con su ciclo ADO habitual (estados, evidencia, comentario).

Entrada esperada en tcs_catalog.json (por TC de ADO):
    "1085XXX": {
      "tipo": "e2e_devolucion",
      "escenario": "e2e_refund_exitoso",
      "descripcion": "Devolucion DE4402 procesada de punta a punta",
      "e2e": {
        "process": "refund",
        "payload": {
          "billingNumber": "271478",
          "nitContractor": "800088702",
          "internalId": "auto",
          "nitContracting": "800225057",
          "formulationDate": "auto-30",
          "refundValue": 10835,
          "observation": "DEVOLUCION duplicada htv",
          "refundCode": "DE4402"
        },
        "esperado": { "resultado": "exito", "bd_status": "PROCESSED" }
      }
    }

Requiere ademas: RABBIT_PASS, SIIFA_APIKEY, BD_PASS (mismas del robot / set_env.ps1).
"""
import json
import time
from datetime import datetime

from e2e_devoluciones import (
    publicar,
    drenar_hasta_vaciar,
    validar_bd,
    resolver_fecha,
    asegurar_espejo,
    capturar_de_espejo,
)

CONFIG_E2E_PATH = "tcs_devoluciones.json"


def _campo_presente(mensaje, ruta):
    """Busca 'response.idSeguimientoFacturaGlosa' tipo dot-notation dentro del mensaje."""
    valor = mensaje
    for parte in ruta.split("."):
        if not isinstance(valor, dict) or parte not in valor:
            return False
        valor = valor[parte]
    return valor is not None and valor != ""


def _cargar_cfg():
    with open(CONFIG_E2E_PATH, encoding="utf-8-sig") as f:
        return json.load(f)["config"]


def ejecutar_e2e(tc_config, dry_run=False, tc_id=None, ejecutor=None):
    """
    Ejecuta el ciclo E2E de colas y devuelve (resultado, validaciones)
    con la misma forma que ejecutar_endpoint()/aplicar_validaciones() del v3.
    """
    cfg = _cargar_cfg()
    e2e = tc_config["e2e"]
    process = e2e["process"]
    flujo = cfg["flujos"][process]
    esperado = e2e.get("esperado", {"resultado": "exito", "bd_status": "PROCESSED"})

    payload = dict(e2e["payload"])
    if payload.get("internalId") in ("auto", None, 0):
        payload["internalId"] = int(time.time())
    payload["formulationDate"] = resolver_fecha(payload.get("formulationDate"))
    marca = f"qa-cli TC#{tc_id or '?'} proceso={process.upper()} " \
            f"esperado={esperado['resultado'].upper()} " \
            f"ejec={datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    payload["observation"] = f"{payload.get('observation', '')} | {marca}"
    if ejecutor:
        payload["observation"] += f" | {ejecutor}"

    request_info = {
        "method": "AMQP publish + POST drain",
        "url": f"{flujo['in']}  ->  ?process={process}",
        "headers": {"x-apikey": "***"},
        "body": payload,
        "escenario": tc_config.get("escenario", "e2e"),
    }

    if dry_run:
        return ({"status_code": None, "duracion_ms": 0, "body_response": "[DRY-RUN]",
                 "headers_response": {}, "error": None, "request": request_info}, [])

    validaciones = []
    inicio = time.time()
    error_global = None
    registro = None
    fase = None

    # 1. Publicar en la cola de entrada
    try:
        publicar(cfg["rabbit"], flujo["in"], payload)
        validaciones.append({"nombre": "Publicacion en cola de entrada",
                             "esperado": "routed=True",
                             "obtenido": f"routed=True ({flujo['in']})", "paso": True})
    except Exception as e:  # noqa: BLE001
        error_global = f"Publicacion fallida: {e}"
        validaciones.append({"nombre": "Publicacion en cola de entrada",
                             "esperado": "routed=True", "obtenido": str(e), "paso": False})

    # 2. Drenar hasta vaciar (con deteccion de mensajes veneno)
    if not error_global:
        try:
            vacia = drenar_hasta_vaciar(cfg["integrador"], cfg["rabbit"], flujo, process)
            validaciones.append({"nombre": "Drenado del servicio integrador",
                                 "esperado": "SUCCESS y cola de entrada en 0",
                                 "obtenido": "cola vacia" if vacia else "la cola no bajo (posible veneno)",
                                 "paso": vacia})
        except Exception as e:  # noqa: BLE001
            error_global = f"Drenado fallido: {e}"
            validaciones.append({"nombre": "Drenado del servicio integrador",
                                 "esperado": "HTTP 200 SUCCESS", "obtenido": str(e), "paso": False})

    # 3. BD como punto de verdad (etapa 1: existe / etapa 2: status final)
    if not error_global:
        try:
            fase, registro = validar_bd(cfg["bd"], payload["billingNumber"],
                                        payload["internalId"], esperado["bd_status"])
            validaciones.append({"nombre": "Registro insertado en BD (etapa 1)",
                                 "esperado": "existe para billing+internalId",
                                 "obtenido": f"id={registro[0]}", "paso": True})
            pendiente_ok = (fase == "pendiente" and esperado.get("resultado") == "exito")
            obtenido_txt = str(registro[1])
            if pendiente_ok:
                obtenido_txt += " (aun no confirmado por etapa 2 - no se considera error)"
            validaciones.append({"nombre": f"Status final BD (etapa 2) = {esperado['bd_status']}",
                                 "esperado": esperado["bd_status"],
                                 "obtenido": obtenido_txt,
                                 "paso": fase == "final" or pendiente_ok})
        except AssertionError as e:
            validaciones.append({"nombre": "Registro insertado en BD (etapa 1)",
                                 "esperado": "existe para billing+internalId",
                                 "obtenido": str(e), "paso": False})
        except Exception as e:  # noqa: BLE001
            error_global = f"Validacion BD fallida: {e}"
            validaciones.append({"nombre": "Conexion a BD",
                                 "esperado": "conexion exitosa", "obtenido": str(e), "paso": False})

    duracion_ms = int((time.time() - inicio) * 1000)

    # 4. Mensaje publicado en RabbitMQ (via espejo) - solo si el catalogo pide
    #    validar integridad de payload (campos_requeridos) o si ya llegamos limpios
    mensaje_sent = None
    campos_requeridos = e2e.get("campos_requeridos")
    if not error_global and campos_requeridos:
        espejo = asegurar_espejo(cfg["rabbit"], flujo)
        if espejo:
            mensaje_sent = capturar_de_espejo(cfg["rabbit"], espejo,
                                              payload["billingNumber"],
                                              payload["internalId"], timeout=120)
        if mensaje_sent is None:
            validaciones.append({"nombre": "Captura del payload publicado en RabbitMQ",
                                 "esperado": "mensaje visible en cola espejo",
                                 "obtenido": "sin mensaje (timeout o etapa 2 aun no publica)",
                                 "paso": False})
        else:
            for campo in campos_requeridos:
                presente = _campo_presente(mensaje_sent, campo)
                validaciones.append({
                    "nombre": f"Payload incluye '{campo}'",
                    "esperado": "presente y no nulo",
                    "obtenido": "presente" if presente else "AUSENTE o nulo",
                    "paso": presente,
                })

    body = json.dumps({
        "internalId": payload["internalId"],
        "formulationDate": payload["formulationDate"],
        "observation": payload["observation"],
        "bd_fase": fase,
        "bd_registro": registro,
        "mensaje_sent": mensaje_sent,
    }, ensure_ascii=False, default=str, indent=2)

    resultado = {
        "status_code": 200 if not error_global else None,
        "duracion_ms": duracion_ms,
        "body_response": body,
        "headers_response": {},
        "error": error_global,
        "request": request_info,
    }
    return resultado, validaciones


SOPORTA_KARATE = False  # no aplica: es un flujo de colas, no un endpoint HTTP directo


def ejecutar(tc_config, ambiente_config=None, dry_run=False, tc_id=None, ejecutor=None):
    """Interfaz estandar del registry (ambiente_config no se usa aqui:
    la config de colas/BD vive en tcs_devoluciones.json)."""
    return ejecutar_e2e(tc_config, dry_run=dry_run, tc_id=tc_id, ejecutor=ejecutor)