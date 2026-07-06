# -*- coding: utf-8 -*-
"""test_smoke.py - Smoke tests de piezas criticas de qa-cli.
Correr desde la raiz del repo con:  python tests\\test_smoke.py
(no requiere conexion a ADO/BD/RabbitMQ, es logica pura)
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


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
        except Exception as e:
            fallos += 1
            print(f"  ERROR {fn.__name__}: {type(e).__name__}: {e}")
    print(f"\n{len(fns) - fallos}/{len(fns)} smoke tests OK")
    return fallos


if __name__ == "__main__":
    sys.exit(1 if _run() else 0)