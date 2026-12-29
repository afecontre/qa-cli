# -*- coding: utf-8 -*-
"""
adapter_http.py - Adaptador GENERICO para TCs de tipo endpoint HTTP
(GET/POST/PUT/DELETE). Es el adaptador por defecto: se usa cuando el TC
no declara "tipo" en el catalogo, o declara "tipo": "endpoint_http".

Interfaz estandar de adaptador (todos los adaptadores la implementan):
    ejecutar(tc_config, ambiente_config, dry_run=False, tc_id=None, ejecutor=None)
        -> (resultado: dict, validaciones: list[dict])

Para agregar un tipo de prueba NUEVO al robot:
    1. Crea un archivo adapter_<tu_tipo>.py con esta misma interfaz.
    2. Agrega una linea en adapters_registry.py: ADAPTERS["tu_tipo"] = "adapter_<tu_tipo>"
    3. Listo. No hace falta tocar ejecutar_tcs.py.
"""
import json
import time

import requests

from qa_core import resolver_path_params, obtener_apikey, cargar_catalogo

SOPORTA_KARATE = True  # este adaptador SI genera .feature Karate como entregable


def ejecutar_endpoint(tc_config, ambiente_config, dry_run=False):
    host = ambiente_config["host"]
    method = tc_config["method"]
    datos_prueba = cargar_catalogo().get("datos_prueba", {})
    path = resolver_path_params(
        tc_config["path_template"],
        tc_config.get("path_params", {}),
        datos_prueba,
    )
    query = tc_config.get("query_params", {})
    headers_extra = tc_config.get("headers_extra", {})
    body = tc_config.get("body")

    apikey = obtener_apikey(tc_config.get("apikey_tipo", "valida"), ambiente_config)

    url = f"https://{host}{path}"
    if query:
        qs = "&".join(f"{k}={v}" for k, v in query.items())
        url = f"{url}?{qs}"

    # Content-Type solo si hay body real (Postman no lo envia en GET sin body;
    # el WAF de SIIFA rechazaba con Formato-002 cuando se enviaba sin body real)
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if apikey:
        headers["x-apikey"] = apikey
    headers.update(headers_extra)

    headers_masked = {
        k: ("***" if k.lower() == "x-apikey" and len(v) > 10 else v)
        for k, v in headers.items()
    }

    request_info = {
        "method": method,
        "url": url,
        "headers": headers_masked,
        "body": body,
        "escenario": tc_config.get("escenario", "default"),
    }

    if dry_run:
        return {
            "status_code": None,
            "duracion_ms": 0,
            "body_response": "[DRY-RUN]",
            "headers_response": {},
            "error": None,
            "request": request_info,
        }

    inicio = time.time()
    error = None
    status = None
    response_body = ""
    response_headers = {}

    try:
        if method == "GET":
            r = requests.get(url, headers=headers, timeout=30)
        elif method == "POST":
            r = requests.post(url, headers=headers, json=body, timeout=30)
        elif method == "PUT":
            r = requests.put(url, headers=headers, json=body, timeout=30)
        elif method == "DELETE":
            r = requests.delete(url, headers=headers, timeout=30)
        else:
            error = f"Metodo no soportado: {method}"
            r = None

        if r is not None:
            status = r.status_code
            response_body = r.text
            response_headers = dict(r.headers)
    except requests.exceptions.ConnectionError as e:
        error = f"Sin conexion: {e}"
    except requests.exceptions.Timeout:
        error = "Timeout (30s)"
    except Exception as e:
        error = str(e)

    duracion_ms = int((time.time() - inicio) * 1000)

    return {
        "status_code": status,
        "duracion_ms": duracion_ms,
        "body_response": response_body,
        "headers_response": response_headers,
        "error": error,
        "request": request_info,
    }


def aplicar_validaciones(resultado, tc_config):
    validaciones = []
    val_config = tc_config.get("validaciones", {})

    if resultado["error"]:
        validaciones.append({
            "nombre": "Conexion al endpoint",
            "esperado": "Sin errores",
            "obtenido": resultado["error"],
            "paso": False,
        })
        return validaciones

    validaciones.append({
        "nombre": "Conexion al endpoint",
        "esperado": "Sin errores de red",
        "obtenido": "Conexion exitosa",
        "paso": True,
    })

    status = resultado["status_code"]
    expected = val_config.get("status_esperado", [200])
    validaciones.append({
        "nombre": "HTTP Status segun TC",
        "esperado": f"En {expected}",
        "obtenido": str(status),
        "paso": status in expected,
    })

    duracion = resultado["duracion_ms"]
    tmax = val_config.get("tiempo_max_ms", 3000)
    validaciones.append({
        "nombre": f"Tiempo < {tmax}ms",
        "esperado": f"< {tmax}ms",
        "obtenido": f"{duracion}ms",
        "paso": duracion < tmax,
    })

    body = resultado["body_response"] or ""

    if val_config.get("body_es_json"):
        try:
            json.loads(body) if body else None
            validaciones.append({
                "nombre": "Response es JSON valido",
                "esperado": "JSON parseable",
                "obtenido": "JSON valido" if body else "Body vacio",
                "paso": bool(body),
            })
        except json.JSONDecodeError:
            validaciones.append({
                "nombre": "Response es JSON valido",
                "esperado": "JSON parseable",
                "obtenido": "No es JSON valido",
                "paso": False,
            })

    if "body_min_length" in val_config:
        min_len = val_config["body_min_length"]
        validaciones.append({
            "nombre": f"Body longitud >= {min_len}",
            "esperado": f">= {min_len} chars",
            "obtenido": f"{len(body)} chars",
            "paso": len(body) >= min_len,
        })

    if "body_contiene" in val_config:
        for texto in val_config["body_contiene"]:
            validaciones.append({
                "nombre": f"Body contiene '{texto}'",
                "esperado": f"Contiene '{texto}'",
                "obtenido": "Contiene" if texto.lower() in body.lower() else "NO contiene",
                "paso": texto.lower() in body.lower(),
            })

    if "body_contiene_alguno" in val_config:
        opciones = val_config["body_contiene_alguno"]
        encontrado = None
        for texto in opciones:
            if texto.lower() in body.lower():
                encontrado = texto
                break
        validaciones.append({
            "nombre": f"Body contiene alguno de {opciones}",
            "esperado": f"Cualquiera de {opciones}",
            "obtenido": f"Encontrado '{encontrado}'" if encontrado else "No encontrado",
            "paso": encontrado is not None,
        })

    if "body_min_items" in val_config or "body_max_items" in val_config:
        try:
            data = json.loads(body) if body else {}
            items = data.get("resultado", data) if isinstance(data, dict) else data
            n_items = len(items) if isinstance(items, list) else 0

            if "body_min_items" in val_config:
                mn = val_config["body_min_items"]
                validaciones.append({
                    "nombre": f"Items >= {mn}",
                    "esperado": f">= {mn} items",
                    "obtenido": f"{n_items} items",
                    "paso": n_items >= mn,
                })

            if "body_max_items" in val_config:
                mx = val_config["body_max_items"]
                validaciones.append({
                    "nombre": f"Items <= {mx}",
                    "esperado": f"<= {mx} items",
                    "obtenido": f"{n_items} items",
                    "paso": n_items <= mx,
                })
        except Exception:
            pass

    return validaciones


def ejecutar(tc_config, ambiente_config, dry_run=False, tc_id=None, ejecutor=None):
    """Interfaz estandar del registry. tc_id/ejecutor no se usan aqui
    (los necesita el adaptador de colas para correlacionar), se aceptan
    para que todos los adaptadores compartan la misma firma."""
    resultado = ejecutar_endpoint(tc_config, ambiente_config, dry_run=dry_run)
    validaciones = [] if dry_run else aplicar_validaciones(resultado, tc_config)
    return resultado, validaciones