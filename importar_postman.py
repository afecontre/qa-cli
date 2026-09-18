# -*- coding: utf-8 -*-
"""Importa una coleccion Postman a un inventario seguro de endpoints.

Uso:
    py importar_postman.py coleccion.json --salida endpoints_importados.json

El resultado no contiene valores de x-apikey, Cookie ni Authorization.
Es un inventario intermedio; los IDs de TC y sus validaciones se agregan
despues de consultar Azure DevOps.
"""
import argparse
import json
from pathlib import Path


HEADERS_SENSIBLES = {"authorization", "cookie", "set-cookie", "x-apikey"}


def _items(items, carpeta=""):
    for item in items or []:
        nombre = item.get("name", "Sin nombre")
        ruta = f"{carpeta} / {nombre}" if carpeta else nombre
        if item.get("item"):
            yield from _items(item["item"], ruta)
        elif item.get("request"):
            yield ruta, item["request"]


def _url(request):
    url = request.get("url", {})
    if isinstance(url, str):
        return {"raw": url}

    result = {
        "raw": url.get("raw", ""),
        "path": "/" + "/".join(url.get("path", [])),
    }
    query = {
        entry.get("key"): entry.get("value", "")
        for entry in url.get("query", [])
        if entry.get("key") and not entry.get("disabled", False)
    }
    if query:
        result["query"] = query
    return result


def _headers(request):
    result = {}
    for header in request.get("header", []):
        key = header.get("key", "")
        if not key or header.get("disabled", False):
            continue
        if key.lower() in HEADERS_SENSIBLES:
            continue
        result[key] = header.get("value", "")
    return result


def _body(request):
    body = request.get("body") or {}
    if body.get("mode") != "raw" or not body.get("raw", "").strip():
        return None
    raw = body["raw"]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw": raw}


def importar(origen):
    with Path(origen).open(encoding="utf-8") as archivo:
        coleccion = json.load(archivo)

    endpoints = []
    for nombre, request in _items(coleccion.get("item", [])):
        metodo = request.get("method", "GET").upper()
        endpoints.append({
            "nombre": nombre,
            "method": metodo,
            "url": _url(request),
            "headers": _headers(request),
            "body": _body(request),
        })

    return {
        "coleccion": coleccion.get("info", {}).get("name", "Sin nombre"),
        "total_endpoints": len(endpoints),
        "endpoints": endpoints,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coleccion", type=Path)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()

    inventario = importar(args.coleccion)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("w", encoding="utf-8") as archivo:
        json.dump(inventario, archivo, indent=2, ensure_ascii=False)
    print(f"[OK] {inventario['total_endpoints']} endpoints exportados a {args.salida}")


if __name__ == "__main__":
    main()