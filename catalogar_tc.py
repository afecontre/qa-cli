# -*- coding: utf-8 -*-
"""
catalogar_tc.py - Genera el esqueleto JSON para tcs_catalog.json a partir de TCs en ADO.

Lee el TC de Azure DevOps, extrae lo que puede (titulo, metodo HTTP, path),
y genera la entrada lista para copiar en tcs_catalog.json.

Uso:
    py catalogar_tc.py <ID_TC> [<ID_TC2> ...]
    py qa.py catalogar 1177770 1177771
"""

import json
import re
import sys

from qa_core import Config, ADO, limpiar_html

_cfg = Config()
_ado = ADO(_cfg)

# Patrones para inferir metodo y path desde el Gherkin del TC
_RE_METODO = re.compile(r'\b(GET|POST|PUT|DELETE|PATCH)\b', re.I)
_RE_PATH = re.compile(r'(/[a-zA-Z0-9_\-/{}]+){2,}')

TEMPLATE_HTTP = {
    "ht_id": None,
    "descripcion": "",
    "escenario": "happy_path",
    "method": "GET",
    "path_template": "/COMPLETAR/path",
    "path_params": {},
    "query_params": {},
    "headers_extra": {},
    "apikey_tipo": "valida",
    "body": None,
    "validaciones": {
        "status_esperado": [200],
        "tiempo_max_ms": 3000,
        "body_es_json": True,
        "body_min_length": 10,
        "body_contiene": [],
    },
}


def _inferir_metodo(texto):
    m = _RE_METODO.search(texto)
    return m.group(0).upper() if m else None


def _inferir_path(texto):
    m = _RE_PATH.search(texto)
    return m.group(0) if m else None


def _inferir_escenario(titulo):
    t = titulo.lower()
    for kw in ("exitosa", "exitoso", "correcto", "valido", "happy"):
        if kw in t:
            return "happy_path"
    for kw in ("invalido", "error", "fallo", "rechazo", "sin", "inexistente"):
        if kw in t:
            return "error"
    for kw in ("unauthorized", "apikey", "clave", "autenticacion"):
        if kw in t:
            return "auth_fail"
    return "happy_path"


def generar_entrada(tc_id):
    tc = _ado.get_wi(tc_id)
    if not tc:
        print(f"  [ERROR] No se encontro TC #{tc_id}")
        return None

    fields = tc.get("fields", {})
    titulo = fields.get("System.Title", "")
    tipo = fields.get("System.WorkItemType", "")
    desc = limpiar_html(fields.get("System.Description", ""))
    ht_id = None

    # Intentar obtener HT padre desde relaciones
    for rel in tc.get("relations", []) or []:
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            try:
                ht_id = int(rel["url"].rsplit("/", 1)[-1])
            except (ValueError, IndexError):
                pass
            break

    entrada = {**TEMPLATE_HTTP}
    entrada["ht_id"] = ht_id
    entrada["descripcion"] = titulo

    metodo = _inferir_metodo(desc) or _inferir_metodo(titulo)
    if metodo:
        entrada["method"] = metodo

    path = _inferir_path(desc)
    if path:
        entrada["path_template"] = path

    entrada["escenario"] = _inferir_escenario(titulo)

    return str(tc_id), entrada


def main():
    if len(sys.argv) < 2:
        print("\nUso: py catalogar_tc.py <ID_TC> [<ID_TC2> ...]")
        print("Ejemplo: py catalogar_tc.py 1177770 1177771")
        sys.exit(1)

    ids = [int(x) for x in sys.argv[1:] if x.isdigit()]
    if not ids:
        print("[ERROR] IDs invalidos")
        sys.exit(1)

    print()
    print("#" * 70)
    print(f"#  GENERADOR DE ENTRADAS tcs_catalog.json")
    print(f"#  TCs a procesar: {len(ids)}")
    print("#" * 70)

    entradas = {}
    for tc_id in ids:
        print(f"\n[INFO] Leyendo TC #{tc_id}...")
        result = generar_entrada(tc_id)
        if result:
            key, entrada = result
            entradas[key] = entrada
            inferidos = []
            if entrada["method"] != "GET" or "COMPLETAR" not in entrada["path_template"]:
                inferidos.append(f"method={entrada['method']}")
            if "COMPLETAR" not in entrada["path_template"]:
                inferidos.append(f"path={entrada['path_template']}")
            if inferidos:
                print(f"  [OK] Inferido: {', '.join(inferidos)}")
            else:
                print(f"  [OK] Esqueleto generado (completa method/path manualmente)")

    if not entradas:
        print("\n[ERROR] No se pudo generar ninguna entrada.")
        sys.exit(1)

    print()
    print("=" * 70)
    print("ENTRADAS GENERADAS — copia en la seccion \"tcs\" de tcs_catalog.json")
    print("=" * 70)
    print()

    # Imprimir JSON listo para copiar
    fragmento = json.dumps(entradas, indent=2, ensure_ascii=False)
    # Indentar para facilitar pegar dentro de "tcs": { ... }
    print(fragmento)

    print()
    print("Campos marcados con COMPLETAR requieren revision manual.")
    print()


if __name__ == "__main__":
    main()
