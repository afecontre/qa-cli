# -*- coding: utf-8 -*-
"""
inventario_modulo.py - Inventario de endpoints de un modulo y su cobertura QA actual.

Sin red y sin ADO: solo lee archivos del repo.
  Fuentes de endpoints: colecciones Postman (handoff/contratos_api, docs/postman) y el OpenAPI de los proxies RDA.
  Cobertura: tcs_catalog.json, endpoints_catalog.json, scripts *.py de la raiz (e2e, smoke...),
             handoff/contratos_api/ejemplos_reales y curls_*.txt.
La coincidencia es POR RUTA (los parametros {x}, :x y {{x}} se tratan como comodin). Es una heuristica:
sirve para ver huecos, no reemplaza la revision de QA.

Salida en output/inventario/<filtro>_<ts>/: inventario.xlsx, inventario.json, inventario.md
Uso:
    py inventario_modulo.py                       (todo)
    py inventario_modulo.py --filtro contratos    (solo rutas/nombres que contengan "contratos")
    py inventario_modulo.py --filtro composition --coleccion otra.postman_collection.json
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

from importar_postman import importar

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

COLECCIONES = sorted(set(glob.glob("handoff/contratos_api/*.postman_collection.json")
                         + glob.glob("docs/postman/*.postman_collection.json")))
OPENAPIS = glob.glob("handoff/contratos_api/*.yaml") + glob.glob("handoff/contratos_api/*.yml")
METODOS = ("get", "post", "put", "patch", "delete")


def normalizar(path):
    path = (path or "").split("?")[0].strip()
    path = re.sub(r"^https?://[^/]+", "", path)
    path = re.sub(r"^\{\{[^}]+\}\}", "", path)            # {{base_url}} al inicio
    segs = []
    for s in path.strip("/").split("/"):
        if not s:
            continue
        # parametro explicito, o valor literal de ejemplo: numero, codigo tipo CW123456, uuid
        if re.fullmatch(r"v\d+", s, re.I):                       # version de API: se conserva
            segs.append(s.lower())
        elif re.fullmatch(r"\{\{.*\}\}|\{.*\}|:.+|[A-Za-z]{0,4}\d{1,}|[0-9a-fA-F-]{32,36}", s):
            segs.append("{}")
        else:
            segs.append(s.lower())
    return "/" + "/".join(segs)


def patron(path_norm):
    partes = [r"[^/\s\"'?]+" if s == "{}" else re.escape(s) for s in path_norm.strip("/").split("/")]
    return re.compile(r"/" + r"/".join(partes) + r"(?![\w-])", re.I)


def leer_openapi(ruta):
    """Parser minimo (sin PyYAML): rutas a 2 espacios y metodos a 4 dentro de 'paths:'."""
    eps, en_paths, actual = [], False, None
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if re.match(r"^paths:\s*$", linea):
                en_paths = True
                continue
            if en_paths and re.match(r"^\S", linea):
                break
            m = re.match(r"^  (/\S*):\s*$", linea)
            if en_paths and m:
                actual = m.group(1)
                continue
            m = re.match(r"^    (\w+):\s*$", linea)
            if en_paths and actual and m and m.group(1).lower() in METODOS:
                eps.append({"nombre": f"{m.group(1).upper()} {actual}", "method": m.group(1).upper(), "path": actual})
    return eps


def recolectar_endpoints(extra):
    eps = []
    for c in COLECCIONES + extra:
        inv = importar(c)
        for e in inv["endpoints"]:
            p = e["url"].get("path") or e["url"].get("raw", "")
            eps.append({"fuente": os.path.basename(c), "nombre": e["nombre"], "method": e["method"], "path": p})
    for o in OPENAPIS:
        for e in leer_openapi(o):
            eps.append({"fuente": os.path.basename(o), **e})
    vistos, out = set(), []
    for e in eps:
        e["path_norm"] = normalizar(e["path"])
        clave = (e["method"], e["path_norm"])
        if e["path_norm"] == "/" or clave in vistos:
            continue
        vistos.add(clave)
        out.append(e)
    return out


def textos_cobertura():
    grupos = {"catalogo_tc": ["tcs_catalog.json", "endpoints_catalog.json"],
              "scripts": [p for p in glob.glob("*.py") if p not in ("inventario_modulo.py", "importar_postman.py")],
              "ejemplos_reales": glob.glob("handoff/contratos_api/ejemplos_reales/**/*.json", recursive=True)
              + glob.glob("handoff/contratos_api/curls_*.txt")}
    out = {}
    for g, rutas in grupos.items():
        out[g] = {}
        for r in rutas:
            try:
                with open(r, encoding="utf-8-sig", errors="ignore") as f:
                    out[g][r] = f.read()
            except OSError:
                pass
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--filtro", default="", help="Texto que debe aparecer en la ruta o el nombre (ej. contratos)")
    p.add_argument("--coleccion", action="append", default=[], help="Coleccion Postman adicional")
    a = p.parse_args()

    eps = recolectar_endpoints(a.coleccion)
    if a.filtro:
        eps = [e for e in eps if a.filtro.lower() in (e["path_norm"] + " " + e["nombre"]).lower()]
    textos = textos_cobertura()
    for e in eps:
        rx = patron(e["path_norm"])
        e["cobertura"] = {g: sorted(os.path.basename(r) if g != "ejemplos_reales" else os.path.relpath(r, "handoff/contratos_api")
                                    for r, t in docs.items() if rx.search(t))
                          for g, docs in textos.items()}
        c = e["cobertura"]
        e["estado"] = ("Con TC catalogado" if c["catalogo_tc"] else
                       "Con script e2e" if c["scripts"] else
                       "Solo ejemplo real" if c["ejemplos_reales"] else "Sin cobertura")
    eps.sort(key=lambda e: (e["estado"] != "Sin cobertura", e["path_norm"], e["method"]))

    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = os.path.join("output", "inventario", f"{re.sub(r'[^A-Za-z0-9]+', '_', a.filtro) or 'todo'}_{ts}")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "inventario.json"), "w", encoding="utf-8") as f:
        json.dump({"filtro": a.filtro, "fuentes": COLECCIONES + OPENAPIS + a.coleccion, "endpoints": eps}, f,
                  ensure_ascii=False, indent=2)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    col = {"Con TC catalogado": "C6EFCE", "Con script e2e": "C6EFCE", "Solo ejemplo real": "FFEB9C", "Sin cobertura": "FFC7CE"}
    wb = Workbook(); ws = wb.active; ws.title = "Inventario"
    ws.append(["Estado", "Método", "Ruta", "Nombre", "Fuente", "Catálogo TC", "Scripts", "Ejemplos reales"])
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", start_color="1F4E78")
    for e in eps:
        cv = e["cobertura"]
        ws.append([e["estado"], e["method"], e["path"], e["nombre"], e["fuente"], ", ".join(cv["catalogo_tc"]),
                   ", ".join(cv["scripts"]), ", ".join(cv["ejemplos_reales"][:5])])
        ws.cell(ws.max_row, 1).fill = PatternFill("solid", start_color=col[e["estado"]])
    for i, w in enumerate([18, 8, 55, 45, 30, 25, 40, 45]):
        ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    wb.save(os.path.join(out, "inventario.xlsx"))

    cnt = {}
    for e in eps:
        cnt[e["estado"]] = cnt.get(e["estado"], 0) + 1
    L = [f"# Inventario de endpoints{' - ' + a.filtro if a.filtro else ''}", "",
         f"{len(eps)} endpoints: " + ", ".join(f"{v} {k}" for k, v in cnt.items()) + ". Coincidencia por ruta (heurística).",
         "", "| Estado | Método | Ruta | Fuente | Cubierto por |", "|---|---|---|---|---|"]
    for e in eps:
        cv = e["cobertura"]
        por = ", ".join(cv["catalogo_tc"] + cv["scripts"]) or (cv["ejemplos_reales"][0] if cv["ejemplos_reales"] else "—")
        L.append(f"| {e['estado']} | {e['method']} | `{e['path_norm']}` | {e['fuente']} | {por} |")
    with open(os.path.join(out, "inventario.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"[OK] {len(eps)} endpoints | " + " · ".join(f"{k}: {v}" for k, v in cnt.items()))
    print(f"[OK] Salida: {out}")


if __name__ == "__main__":
    main()
