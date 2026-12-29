# -*- coding: utf-8 -*-
"""
test_smoke.py - Smoke tests de las piezas criticas de qa-cli.

No requieren conexion a ADO/BD/RabbitMQ: prueban logica pura.
Correr desde la raiz del repo con:  python -m pytest tests/test_smoke.py -v
O sin pytest: python tests/test_smoke.py
"""
import os
import json
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- qa_core: utilidades ----
def test_limpiar_html():
    from qa_core import limpiar_html
    assert limpiar_html("<p>Hola <b>mundo</b></p>") == "Hola mundo"
    assert limpiar_html("") == ""
    assert limpiar_html("linea1<br>linea2") == "linea1\nlinea2"


def test_es_gherkin():
    from qa_core import es_gherkin
    valido = {"fields": {"System.Description":
              "Feature: login Scenario: ok Given user When submit Then welcome"}}
    invalido = {"fields": {"System.Description": "solo un texto plano"}}
    assert es_gherkin(valido) is True
    assert es_gherkin(invalido) is False


# ---- e2e_devoluciones: fechas e internalId ----
def test_resolver_fecha():
    from e2e_devoluciones import resolver_fecha
    assert resolver_fecha("2026-06-25T11:20:30Z") == "2026-06-25T11:20:30Z"
    r = resolver_fecha("auto")
    assert r.endswith("Z") and "T" in r and len(r) == 20
    r2 = resolver_fecha("auto-30")
    assert r2.endswith("Z") and len(r2) == 20


def test_obtener_internal_id():
    import e2e_devoluciones as m
    m.RUN_INTERNAL_ID = None
    assert m.obtener_internal_id("3") == 3
    assert m.obtener_internal_id(99) == 99
    m.RUN_INTERNAL_ID = None
    a = m.obtener_internal_id("auto")
    b = m.obtener_internal_id("auto")
    assert a == b


# ---- adapters_registry: resolucion correcta de tipos ----
def test_registry_resuelve_tipos_conocidos():
    from adapters_registry import resolver_adaptador
    fn_default, karate_default = resolver_adaptador(None)
    fn_e2e, karate_e2e = resolver_adaptador("e2e_devolucion")
    fn_backoff, karate_backoff = resolver_adaptador("ariba_backoff")
    fn_desconocido, _ = resolver_adaptador("tipo_que_no_existe")

    assert fn_default.__module__ == "adapter_http"
    assert karate_default is True
    assert fn_e2e.__module__ == "e2e_adapter"
    assert karate_e2e is False
    assert fn_backoff.__module__ == "adapter_ariba_backoff"
    assert karate_backoff is False
    # tipo desconocido cae al default (compatibilidad hacia atras)
    assert fn_desconocido.__module__ == "adapter_http"


def test_adaptadores_dry_run_no_llaman_red():
    from qa_core import cargar_catalogo
    if not os.path.exists("tcs_catalog.json"):
        with open("tcs_catalog.json", "w") as f:
            json.dump({"tcs": {}, "ambientes": {}, "datos_prueba": {}}, f)
    cargar_catalogo("tcs_catalog.json")

    from adapters_registry import resolver_adaptador
    ambiente_config = {"host": "api.ejemplo.com", "apikey_env": "NO_EXISTE_ENV"}

    fn_http, _ = resolver_adaptador(None)
    r, v = fn_http({"method": "GET", "path_template": "/x", "apikey_tipo": "valida"},
                   ambiente_config, dry_run=True, tc_id=1, ejecutor="t")
    assert r["body_response"] == "[DRY-RUN]"
    assert v == []

    fn_backoff, _ = resolver_adaptador("ariba_backoff")
    r2, v2 = fn_backoff({"path_template": "/x/{id}", "apikey_tipo": "valida", "backoff": {}},
                        ambiente_config, dry_run=True, tc_id=2, ejecutor="t")
    assert r2["body_response"] == "[DRY-RUN]"
    assert v2 == []


# ---- runner sin pytest ----
def _run():
    fns = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    fallos = 0
    for fn in fns:
        try:
            fn()
            print(f"  PASS  {fn.__name__}")
        except AssertionError as e:
            fallos += 1
            print(f"  FAIL  {fn.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            fallos += 1
            print(f"  ERROR {fn.__name__}: {type(e).__name__}: {e}")
    print(f"\n{len(fns) - fallos}/{len(fns)} smoke tests OK")
    return fallos


if __name__ == "__main__":
    sys.exit(1 if _run() else 0)