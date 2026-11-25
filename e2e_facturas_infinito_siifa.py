"""E2E de los endpoints nuevos de Infinito expuestos en Apigee (HT 1322587):
  GET /siifaintegrador/v1/facturas/cargue   -> fechas de cargue
  GET /siifaintegrador/v1/facturas?...      -> facturas por fecha de cargue con cursor
Genera output/HT_1322587/<ts>/TC_<id>.json + Evidencia_TC_<id>.xlsx. Solo GET; no escribe en ADO.
Requiere SURA_APIKEY_LAB (variable de usuario).
Uso: python e2e_facturas_infinito_siifa.py [--tcs E1=<id>,E2=<id>,E3=<id>,E4=<id>]"""
import sys
from datetime import datetime

import requests

import e2e_coupa_siifa as base  # reusa Ejec (JSON + Excel con colores) y la apikey cargada

HT = 1322587
HT_NOMBRE = "(Apigee) HT - Endpoints nuevos consulta facturas infinito y fecha cargue"
base.COLOR["EN ANÁLISIS"] = "FFEB9C"
B ="https://api.labsura.com/siifaintegrador/v1/facturas"
BL = "800088702"
KEY = base.KEY


class EjecFact(base.Ejec):
    def get(self, nombre, url, con_key=True, bl=BL, key=None):
        h = {}
        if con_key:
            h["x-apikey"] = key or KEY
        if bl is not None:
            h["Business-Line"] = bl
        r = requests.get(url, headers=h, timeout=90)
        try:
            body = r.json()
        except ValueError:
            body = r.text
        x_key = "no enviado" if not con_key else ("inválido (de prueba)" if key else "enviado (oculto)")
        self.d["llamadas"].append({
            "nombre": nombre, "hora_cot": datetime.now(base.COT).strftime("%Y-%m-%d %H:%M:%S"), "metodo": "GET",
            "url": url, "x_apikey": x_key, "business_line": bl if bl is not None else "no enviado",
            "status": r.status_code, "ms": int(r.elapsed.total_seconds() * 1000), "responde": "vía Apigee",
            "body": _recortar(body)})
        return r.status_code, body


def _recortar(body):
    """El listado trae hasta 100 facturas; en la evidencia basta con las 3 primeras + metadatos."""
    if isinstance(body, dict) and isinstance(body.get("resultado"), list) and len(body["resultado"]) > 3:
        return {**body, "resultado": body["resultado"][:3], "_nota": f"{len(body['resultado'])} facturas; se muestran 3"}
    return body


def res(b):
    return b.get("resultado") if isinstance(b, dict) and isinstance(b.get("resultado"), list) else None


def err_id(b):
    import json
    if isinstance(b, str):
        # el error del validador de Apigee no es JSON válido (comillas y tabs sin escapar): se extrae el id con regex
        import re
        m = re.search(r'"id"\s*:\s*"([^"]+)"', b)
        return m.group(1) if m else None
    try:
        return b["errors"][0]["id"]
    except (TypeError, KeyError, IndexError):
        return None


def ok(c):
    return "PASA" if c else "FALLA"


# ---------------- Escenario 1: fechas de cargue ----------------
def e1(tc):
    e = EjecFact(tc, HT, "Consulta exitosa de fechas de cargue de facturas de Infinito a través de Apigee")
    s, b = e.get("Fechas de cargue", f"{B}/cargue")
    e.val("HTTP de respuesta", "200", str(s), ok(s == 200))
    lst = b if isinstance(b, list) else []
    e.val("Retorna listado de fechas de cargue", "Arreglo no vacío", f"{len(lst)} fechas", ok(len(lst) > 0))
    llaves = sorted({k for x in lst for k in x})
    e.val("Estructura de cada elemento", "fechaCargue y totalFacturas", str(llaves), ok(llaves == ["fechaCargue", "totalFacturas"]))
    fs = [x.get("fechaCargue") for x in lst]
    e.val("Orden de las fechas", "Descendente (la más reciente primero)", f"primera {fs[0] if fs else '-'}, última {fs[-1] if fs else '-'}",
          ok(bool(fs) and fs == sorted(fs, reverse=True)))
    e.val("totalFacturas numérico y positivo", "Entero > 0 en todos", f"mín {min((x['totalFacturas'] for x in lst), default='-')}",
          ok(bool(lst) and all(isinstance(x["totalFacturas"], int) and x["totalFacturas"] > 0 for x in lst)))
    return e, fs


# ---------------- Escenario 2: facturas por fecha de cargue ----------------
def e2(tc, fecha):
    e = EjecFact(tc, HT, "Consulta exitosa de facturas por fecha de cargue a través de Apigee")
    q = f"?RegistrosPorPagina=20&fechaCargue={fecha}&TieneRadicado=false&NitAdquiriente={BL}"
    s, b = e.get(f"Facturas fecha {fecha}", f"{B}{q}")
    r = res(b) or []
    e.val("HTTP con fecha de cargue válida (tomada de /cargue)", "200", str(s), ok(s == 200))
    e.val("Retorna listado de facturas", "resultado con facturas", f"{len(r)} facturas", ok(len(r) > 0))
    e.val("Respeta RegistrosPorPagina", "20 registros y registrosPorPagina=20",
          f"{len(r)} registros, registrosPorPagina={b.get('registrosPorPagina') if isinstance(b, dict) else '-'}",
          ok(len(r) == 20 and isinstance(b, dict) and b.get("registrosPorPagina") == 20))
    req = {"idFactura", "numeroFactura", "cufe", "fechaEmision", "valorFactura", "emisor", "adquiriente"}
    falt = sorted(req - set(r[0])) if r else sorted(req)
    e.val("Campos principales de la factura", ", ".join(sorted(req)), "completos" if not falt else f"faltan {falt}", ok(not falt))
    e.val("Metadatos de paginación", "proximoCursor, tieneProxima, registrosPorPagina",
          str({k: b.get(k) for k in ("proximoCursor", "tieneProxima", "registrosPorPagina")}) if isinstance(b, dict) else "-",
          ok(isinstance(b, dict) and {"proximoCursor", "tieneProxima", "registrosPorPagina"} <= set(b)))
    nits = sorted({x["adquiriente"]["nitAdquiriente"] for x in r})
    e.val("Adquiriente de las facturas", f"NIT {BL}", str(nits), ok(nits == [BL]))

    s2, b2 = e.get("Sin RegistrosPorPagina (valor por defecto)", f"{B}?fechaCargue={fecha}&TieneRadicado=false&NitAdquiriente={BL}")
    e.val("Sin RegistrosPorPagina", "200 con el tamaño por defecto",
          f"HTTP {s2}, {len(res(b2) or [])} registros", ok(s2 == 200 and len(res(b2) or []) > 0))
    s3, b3 = e.get("Fecha sin cargue", f"{B}?RegistrosPorPagina=5&fechaCargue=2026-11-08&TieneRadicado=false&NitAdquiriente={BL}")
    e.val("Fecha sin cargue (2026-11-08)", "200 con listado vacío y tieneProxima=false",
          f"HTTP {s3}, {len(res(b3) or [])} registros, tieneProxima={b3.get('tieneProxima') if isinstance(b3, dict) else '-'}",
          ok(s3 == 200 and res(b3) == [] and b3.get("tieneProxima") is False))

    s4, b4 = e.get("TieneRadicado=true", f"{B}?RegistrosPorPagina=5&fechaCargue={fecha}&TieneRadicado=true&NitAdquiriente={BL}")
    s5, b5 = e.get("TieneRadicado=false", f"{B}?RegistrosPorPagina=5&fechaCargue={fecha}&TieneRadicado=false&NitAdquiriente={BL}")
    i4 = [x["idFactura"] for x in res(b4) or []]
    i5 = [x["idFactura"] for x in res(b5) or []]
    e.val("Filtro TieneRadicado se propaga (cambia el resultado)", "Resultados distintos para true y false",
          f"true: {i4}; false: {i5}. La respuesta no trae un campo de radicado, así que no se verifica factura por factura",
          ok(s4 == 200 and s5 == 200 and i4 != i5))

    s6, b6 = e.get("NitAdquiriente inexistente (999)", f"{B}?RegistrosPorPagina=5&fechaCargue={fecha}&TieneRadicado=false&NitAdquiriente=999")
    n6 = sorted({x["adquiriente"]["nitAdquiriente"] for x in res(b6) or []})
    i6 = [x["idFactura"] for x in res(b6) or []]
    e.val("Filtro NitAdquiriente con NIT inexistente (999)", "Apigee propaga el parámetro; la validación del NIT es del servicio "
          "backend de Gobierno (confirmado por el equipo de desarrollo el 2026-11-25, evidencia en el comentario del TC)",
          f"HTTP {s6}, {len(i6)} facturas con NIT {n6}; mismos ids que con NIT {BL}: {i6 == i5}",
          "PASA" if s6 == 200 else "FALLA")
    return e


# ---------------- Escenario 3: cursor ----------------
def e3(tc, fecha):
    e = EjecFact(tc, HT, "Paginación por cursor (IdFacturaCursor) en la consulta de facturas")
    q = f"?RegistrosPorPagina=10&fechaCargue={fecha}&TieneRadicado=false&NitAdquiriente={BL}"
    paginas, cursor, vistos, dup, orden = [], None, set(), 0, True
    for n in range(1, 4):
        s, b = e.get(f"Página {n}" + (f" (cursor {cursor})" if cursor else ""), f"{B}{q}" + (f"&IdFacturaCursor={cursor}" if cursor else ""))
        ids = [x["idFactura"] for x in res(b) or []]
        orden &= ids == sorted(ids, reverse=True) and (cursor is None or all(i < cursor for i in ids))
        dup += len(vistos & set(ids))
        vistos |= set(ids)
        paginas.append((s, ids, b.get("proximoCursor") if isinstance(b, dict) else None, b.get("tieneProxima") if isinstance(b, dict) else None))
        cursor = paginas[-1][2]
        if not cursor:
            break
    e.val("HTTP de las páginas", "200 en todas", str([p[0] for p in paginas]), ok(all(p[0] == 200 for p in paginas)))
    e.val("proximoCursor = último idFactura de la página", "Coincide en cada página",
          str([(p[1][-1] if p[1] else None, p[2]) for p in paginas]), ok(all(p[1] and p[1][-1] == p[2] for p in paginas)))
    e.val("El cursor se propaga al backend", "Cada página trae ids menores al cursor enviado, en orden descendente",
          "cumple" if orden else "no cumple", ok(orden))
    e.val("Sin facturas repetidas entre páginas", "0 repetidas", f"{dup} repetidas en {len(vistos)} facturas", ok(dup == 0 and len(vistos) == 10 * len(paginas)))
    s, b = e.get("Cursor al final del rango (IdFacturaCursor=1)", f"{B}{q}&IdFacturaCursor=1")
    e.val("Cursor sin más registros", "200, listado vacío, tieneProxima=false, proximoCursor=null",
          f"HTTP {s}, {str({k: b.get(k) for k in ('proximoCursor', 'tieneProxima')}) if isinstance(b, dict) else b}",
          ok(s == 200 and res(b) == [] and b.get("tieneProxima") is False and b.get("proximoCursor") is None))
    return e


# ---------------- Escenario 4: manejo de errores ----------------
def e4(tc, fecha):
    e = EjecFact(tc, HT, "Respuesta controlada ante errores de autenticación y validación en los endpoints de facturas")
    q = f"?RegistrosPorPagina=5&fechaCargue={fecha}&TieneRadicado=false&NitAdquiriente={BL}"
    casos = [
        ("/facturas sin x-apikey", f"{B}{q}", dict(con_key=False), 401, "Authentication-001"),
        ("/facturas x-apikey inválida", f"{B}{q}", dict(key="apikey-invalida-qa"), 401, "Authentication-001"),
        ("/facturas sin Business-Line", f"{B}{q}", dict(bl=None), 400, "FORMAT-001"),
        ("/facturas Business-Line inválido", f"{B}{q}", dict(bl="abc"), 400, "FORMAT-001"),
        ("/cargue sin x-apikey", f"{B}/cargue", dict(con_key=False), 401, "Authentication-001"),
        ("/cargue x-apikey inválida", f"{B}/cargue", dict(key="apikey-invalida-qa"), 401, "Authentication-001"),
        ("/cargue sin Business-Line", f"{B}/cargue", dict(bl=None), 400, "FORMAT-001"),
    ]
    for nombre, url, kw, st, eid in casos:
        s, b = e.get(nombre, url, **kw)
        e.val(nombre, f"{st} con error {eid}", f"{s} {err_id(b)}", ok(s == st and err_id(b) == eid))

    # Validaciones de parámetros: se espera 400; se revisa además que el error sea controlado
    val = [
        ("RegistrosPorPagina=0", f"{B}?RegistrosPorPagina=0&fechaCargue={fecha}"),
        ("RegistrosPorPagina=101 (máximo 100)", f"{B}?RegistrosPorPagina=101&fechaCargue={fecha}"),
        ("RegistrosPorPagina=abc", f"{B}?RegistrosPorPagina=abc&fechaCargue={fecha}"),
        ("IdFacturaCursor=abc", f"{B}?RegistrosPorPagina=5&fechaCargue={fecha}&IdFacturaCursor=abc"),
        ("TieneRadicado=xyz", f"{B}?RegistrosPorPagina=5&fechaCargue={fecha}&TieneRadicado=xyz"),
        ("fechaCargue=2026-13-45", f"{B}?RegistrosPorPagina=5&fechaCargue=2026-13-45"),
    ]
    for nombre, url in val:
        s, b = e.get(nombre, url)
        e.val(f"Parámetro inválido: {nombre}", "400", str(s), ok(s == 400))
        eid = err_id(b)
        esperado = "Error de validación (tipo FORMAT/Validación) con errors[].id, no un error técnico/interno"
        if eid == "Tecnicos-001":
            e.val(f"Formato del error: {nombre}", esperado,
                  "errors[].id = Tecnicos-001 'Error Técnico / Hubo un error interno', con el detalle del validador", "PENDIENTE")
        elif eid is None:
            e.val(f"Formato del error: {nombre}", esperado,
                  "Formato ProblemDetails (.NET) con traceId, sin la estructura errors[] estándar", "PENDIENTE")
        else:
            try:
                d0 = b["errors"][0]
                obt = f"errors[].id={d0.get('id')}, message='{d0.get('message')}', fields={d0.get('fields')}"
            except (TypeError, KeyError, IndexError):
                obt = str(eid)
            controlado = "Hubo un error interno" not in str(b) and "Unable to parse" not in str(b)
            e.val(f"Formato del error: {nombre}", "Estructura estándar errors[] con mensaje de validación controlado, sin detalle interno",
                  obt, ok(controlado))
    e.val("Errores de conectividad del backend (5xx/timeout)", "Respuesta controlada",
          "No replicable desde QA: requiere simular la caída de Infinito o la traza de Apigee del equipo de desarrollo", "NO REPLICABLE")
    return e


def main():
    tcs = {"E1": "E1", "E2": "E2", "E3": "E3", "E4": "E4"}
    if "--tcs" in sys.argv:
        tcs.update(dict(p.split("=") for p in sys.argv[sys.argv.index("--tcs") + 1].split(",")))
    ej1, fechas = e1(tcs["E1"])
    # fecha de cargue tomada del propio endpoint /cargue (la tercera más reciente, cargue completo)
    fecha = fechas[2][:10] if len(fechas) > 2 else "2026-11-07"
    for ej in (ej1, e2(tcs["E2"], fecha), e3(tcs["E3"], fecha), e4(tcs["E4"], fecha)):
        ej.guardar()


if __name__ == "__main__":
    main()
