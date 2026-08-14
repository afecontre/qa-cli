# -*- coding: utf-8 -*-
"""
adapter_ariba_backoff.py - Adaptador GENERICO de prueba de caja negra para
rate-limit/backoff: invoca un endpoint repetidamente (rotando entre varios
IDs si se declaran) hasta obtener HTTP 429, luego hace polling adaptativo
para MEDIR el tiempo real de recuperacion (en vez de asumir un valor fijo).

Reutilizable para cualquier endpoint con esta forma de prueba, no solo ARIBA:
basta con declarar "tipo": "backoff_recuperacion" en el catalogo (ver
adapters_registry.py) y los campos "path_template", "contratos" (opcional,
generico: cualquier lista de IDs para rotar) y "backoff" en el TC.

Interfaz estandar: ejecutar(tc_config, ambiente_config, dry_run, tc_id, ejecutor)
"""
import json
import time

import requests

from qa_core import resolver_path_params, obtener_apikey

SOPORTA_KARATE = False  # no aplica: no es un unico request HTTP, es una secuencia


def ejecutar_backoff(tc_config, ambiente_config, dry_run=False):
    """Llama repetidamente (rotando entre varios IDs si se dan) hasta obtener
    429, luego hace polling para medir el tiempo real de recuperacion.
    NOTA: no distingue en que capa se origina el 429 (gateway vs servicio
    interno); valida el comportamiento observable desde afuera."""
    host = ambiente_config["host"]
    template = tc_config["path_template"]
    ids_rotacion = tc_config.get("contratos") or tc_config.get("ids_rotacion") or [None]
    apikey = obtener_apikey(tc_config.get("apikey_tipo", "valida"), ambiente_config)
    headers = {}
    if apikey:
        headers["x-apikey"] = apikey
    headers.update(tc_config.get("headers_extra", {}))

    def url_para(indice):
        item_id = ids_rotacion[indice % len(ids_rotacion)]
        if item_id and "{" in template:
            import re
            path = re.sub(r"\{[^}]+\}", str(item_id), template, count=1)
        elif item_id:
            path = template.rsplit("/", 1)[0] + "/" + str(item_id)
        else:
            path = resolver_path_params(template, tc_config.get("path_params", {}))
        return f"https://{host}{path}", item_id

    url_muestra, _ = url_para(0)
    request_info = {"method": "GET", "url": f"{url_muestra} (rotando {len(ids_rotacion)} id(s))",
                    "headers": headers, "body": None,
                    "escenario": tc_config.get("escenario", "default")}

    if dry_run:
        return ({"status_code": None, "duracion_ms": 0, "body_response": "[DRY-RUN]",
                 "headers_response": {}, "error": None, "request": request_info}, [])

    backoff_cfg = tc_config.get("backoff", {})
    max_intentos = backoff_cfg.get("max_intentos", 10)

    validaciones = []
    intentos_log = []
    status_429_en_intento = None
    body_429 = ""
    inicio = time.time()

    for intento in range(1, max_intentos + 1):
        url, item_id = url_para(intento - 1)
        try:
            r = requests.get(url, headers=headers, timeout=30)
        except Exception as e:
            validaciones.append({"nombre": "Conexion al endpoint", "esperado": "sin errores",
                                 "obtenido": str(e), "paso": False})
            return ({"status_code": None, "duracion_ms": 0, "body_response": "",
                    "headers_response": {}, "error": str(e), "request": request_info}, validaciones)
        intentos_log.append({"id": item_id, "status": r.status_code})
        if r.status_code == 429:
            status_429_en_intento = intento
            body_429 = r.text
            break
        time.sleep(0.3)

    resumen_intentos = [f"{it['id']}={it['status']}" for it in intentos_log]
    validaciones.append({
        "nombre": f"Se obtuvo HTTP 429 dentro de {max_intentos} intentos",
        "esperado": "429 presente",
        "obtenido": f"secuencia: {resumen_intentos}",
        "paso": status_429_en_intento is not None,
    })

    mensaje_esperado = backoff_cfg.get("mensaje_429_esperado")
    if status_429_en_intento is not None and mensaje_esperado:
        contiene_mensaje = mensaje_esperado.lower() in body_429.lower()
        validaciones.append({
            "nombre": f"El 429 contiene el mensaje '{mensaje_esperado}'",
            "esperado": mensaje_esperado,
            "obtenido": body_429[:200] if body_429 else "(body vacio)",
            "paso": contiene_mensaje,
        })

    status_recuperacion = None
    recuperado = False
    segundos_reales_recuperacion = None
    if status_429_en_intento is not None:
        intervalo = backoff_cfg.get("intervalo_polling_segundos", 10)
        espera_maxima = backoff_cfg.get("espera_maxima_segundos", 120)
        transcurrido = 0
        idx = status_429_en_intento
        while transcurrido < espera_maxima:
            time.sleep(intervalo)
            transcurrido += intervalo
            url2, _ = url_para(idx)
            r2 = requests.get(url2, headers=headers, timeout=30)
            status_recuperacion = r2.status_code
            idx += 1
            if r2.status_code == 200:
                recuperado = True
                segundos_reales_recuperacion = transcurrido
                break

    espera_maxima_mostrar = backoff_cfg.get("espera_maxima_segundos", 120)
    intervalo_mostrar = backoff_cfg.get("intervalo_polling_segundos", 10)
    validaciones.append({
        "nombre": f"Recupera HTTP 200 dentro de {espera_maxima_mostrar}s (polling cada {intervalo_mostrar}s)",
        "esperado": "200",
        "obtenido": (f"recupero en ~{segundos_reales_recuperacion}s" if recuperado
                    else f"status={status_recuperacion} tras {espera_maxima_mostrar}s (no recupero)"),
        "paso": recuperado,
    })

    duracion_ms = int((time.time() - inicio) * 1000)
    body_resumen = json.dumps({
        "intentos": intentos_log,
        "intento_donde_broto_429": status_429_en_intento,
        "body_429": body_429[:500] if body_429 else None,
        "segundos_reales_hasta_recuperacion": segundos_reales_recuperacion,
        "status_final": status_recuperacion,
        "nota": "No se confirma en que capa se origina el 429 (gateway vs servicio interno)",
    }, ensure_ascii=False)

    resultado = {
        "status_code": status_recuperacion or (intentos_log[-1]["status"] if intentos_log else None),
        "duracion_ms": duracion_ms,
        "body_response": body_resumen,
        "headers_response": {},
        "error": None,
        "request": request_info,
    }
    return resultado, validaciones


def ejecutar(tc_config, ambiente_config, dry_run=False, tc_id=None, ejecutor=None):
    """Interfaz estandar del registry."""
    return ejecutar_backoff(tc_config, ambiente_config, dry_run=dry_run)