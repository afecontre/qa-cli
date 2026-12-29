# -*- coding: utf-8 -*-
"""
adapters_registry.py - Punto UNICO donde se declara que adaptador ejecuta
cada "tipo" de TC del catalogo.

PARA AGREGAR UN TIPO DE PRUEBA NUEVO AL ROBOT:
    1. Crea adapter_<tu_tipo>.py con la funcion:
         def ejecutar(tc_config, ambiente_config, dry_run=False, tc_id=None, ejecutor=None):
             ...
             return resultado, validaciones
       (y opcionalmente SOPORTA_KARATE = True/False, default True)
    2. Agrega una linea abajo en ADAPTERS.
    3. Listo. NO hace falta tocar ejecutar_tcs.py.

Tipos disponibles hoy:
    (sin "tipo" o "tipo": "endpoint_http")  -> adapter_http.py
    "e2e_devolucion"                        -> e2e_adapter.py
    "ariba_backoff"                         -> adapter_ariba_backoff.py
"""
import importlib

ADAPTERS = {
    "e2e_devolucion": "e2e_adapter",
    "ariba_backoff": "adapter_ariba_backoff",
}
DEFAULT_ADAPTER_MODULE = "adapter_http"

_modulos_cache = {}


def resolver_adaptador(tipo):
    """Devuelve (funcion_ejecutar, soporta_karate) para el 'tipo' declarado
    en el TC del catalogo. Si el tipo no esta registrado, usa el adaptador
    HTTP por defecto (compatibilidad con TCs sin campo 'tipo')."""
    nombre_modulo = ADAPTERS.get(tipo, DEFAULT_ADAPTER_MODULE)

    if nombre_modulo not in _modulos_cache:
        _modulos_cache[nombre_modulo] = importlib.import_module(nombre_modulo)
    modulo = _modulos_cache[nombre_modulo]

    if not hasattr(modulo, "ejecutar"):
        raise AttributeError(
            f"El adaptador '{nombre_modulo}' no expone una funcion ejecutar(). "
            f"Revisa la interfaz estandar en el docstring de este archivo."
        )

    soporta_karate = getattr(modulo, "SOPORTA_KARATE", True)
    return modulo.ejecutar, soporta_karate


def tipos_registrados():
    """Util para diagnostico: lista los tipos conocidos + el default."""
    return list(ADAPTERS.keys()) + [f"(default) -> {DEFAULT_ADAPTER_MODULE}"]