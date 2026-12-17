"""E2E de los proxies Apigee COUPA del Integrador SIIFA (HT 1312671, 1312672, 1312673).
Ejecuta las llamadas de cada TC y genera output/HT_<id>/<ts>/TC_<id>.json + Evidencia_TC_<id>.xlsx.
Requiere SURA_APIKEY_LAB (variable de usuario). Solo hace GET; no escribe en ADO.
Uso: python e2e_coupa_siifa.py"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

KEY = os.environ.get("SURA_APIKEY_LAB") or os.environ.get("COUPA_KEY")
if not KEY:
    raise SystemExit("[ERROR] falta SURA_APIKEY_LAB en la sesión")
# basePath vigente desde 2026-12-17 (estándar Apigee). El anterior /siifaintegrador/v1/contratos ya responde 404.
BASE = os.environ.get("COUPA_BASE", "https://api.labsura.com/coupa/v1/contratos")
DET = f"{BASE}/detalles"
CP_OK = "2026-11-11T13%3A39%3A45.837Z"
COT = timezone(timedelta(hours=-5))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
TS = datetime.now(COT).strftime("%Y%m%d_%H%M%S")
COLOR = {"PASA": "C6EFCE", "FALLA": "FFC7CE", "PENDIENTE": "FFEB9C", "NO REPLICABLE": "FFEB9C", "INFO": "FFFFFF"}


PII = {"login", "fullname", "email", "firstname", "lastname", "first-name", "last-name", "phone", "phone-work", "phone-mobile"}


def enmascarar(x):
    """Oculta datos personales de terceros (contract-owner, usuarios) antes de guardar evidencia."""
    if isinstance(x, dict):
        return {k: ("***" if (k.lower() in PII or "documento" in k.lower()) and v else enmascarar(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [enmascarar(v) for v in x]
    return x


class Ejec:
    def __init__(self, tc, ht, titulo):
        self.d = {"tc": tc, "ht": ht, "titulo": titulo, "llamadas": [], "resultado": []}

    def get(self, nombre, url, con_key=True):
        t = time.time()
        r = requests.get(url, headers={"x-apikey": KEY} if con_key else {}, timeout=60)
        try:
            body = r.json()
        except ValueError:
            body = r.text
        origen = "COUPA" if any(k.lower() == "x-coupa-request-id" for k in r.headers) else "Apigee"
        self.d["llamadas"].append({
            "nombre": nombre, "hora_cot": datetime.now(COT).strftime("%Y-%m-%d %H:%M:%S"), "metodo": "GET",
            "url": url, "x_apikey": "enviado (oculto)" if con_key else "no enviado", "status": r.status_code,
            "ms": int((time.time() - t) * 1000), "responde": origen, "body": enmascarar(body)})
        return r.status_code, body, origen

    def val(self, validacion, esperado, obtenido, resultado):
        self.d["resultado"].append([validacion, esperado, obtenido, resultado])

    def guardar(self):
        base = os.path.join(OUT, f"HT_{self.d['ht']}", TS)
        os.makedirs(base, exist_ok=True)
        tc = self.d["tc"]
        with open(os.path.join(base, f"TC_{tc}.json"), "w", encoding="utf-8") as f:
            json.dump(self.d, f, ensure_ascii=False, indent=2)
        wb = Workbook()
        ws = wb.active
        ws.title = "Validaciones"
        ws.append([f"TC {tc} - {self.d['titulo']} (HT {self.d['ht']})"])
        ws["A1"].font = Font(bold=True, size=12)
        ws.append([])
        ws.append(["Validación", "Esperado", "Obtenido", "Resultado"])
        for c in ws[3]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
        for fila in self.d["resultado"]:
            ws.append(fila)
            for c in ws[ws.max_row]:
                c.fill = PatternFill("solid", fgColor=COLOR.get(fila[3], "FFFFFF"))
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, w in zip("ABCD", (45, 45, 60, 16)):
            ws.column_dimensions[col].width = w
        ws2 = wb.create_sheet("Llamadas")
        ws2.append(["Hora (COT)", "Caso", "Método", "URL", "x-apikey", "HTTP", "ms", "Responde", "Body (extracto)"])
        for c in ws2[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
        for x in self.d["llamadas"]:
            ws2.append([x["hora_cot"], x["nombre"], x["metodo"], x["url"], x["x_apikey"], x["status"], x["ms"],
                        x["responde"], json.dumps(x["body"], ensure_ascii=False)[:1500]])
            ok = 200 <= x["status"] < 300
            ws2.cell(ws2.max_row, 6).fill = PatternFill("solid", fgColor="C6EFCE" if ok else "FFEB9C")
            for c in ws2[ws2.max_row]:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, w in zip("ABCDEFGHI", (19, 30, 8, 70, 16, 7, 7, 10, 90)):
            ws2.column_dimensions[col].width = w
        wb.save(os.path.join(base, f"Evidencia_TC_{tc}.xlsx"))
        print(f"TC {tc} (HT {self.d['ht']}) -> {[f[3] for f in self.d['resultado']]}  [{base}]")


def msg(body):
    return json.dumps(body, ensure_ascii=False)[:250]


NO_REPL_COUPA = "No replicable desde QA: requiere simular la caída o el rechazo de COUPA (cambiar target o credenciales del proxy) o la traza de Apigee del equipo de desarrollo"
NO_REPL_TOKEN = "No verificable desde el consumidor: el token es interno al proxy; requiere traza de Apigee o logs de caché del equipo de desarrollo"


# ---------------- HT 1312672 – listado por checkpoint ----------------
def tc_1326914():
    e = Ejec(1326914, 1312672, "Listado exitoso de contratos en COUPA cuando se envía un checkpoint válido")
    s, b, o = e.get("Listado con checkpoint válido", f"{BASE}?status=published&checkpoint={CP_OK}&returnObject=limited")
    ids = [x.get("id") for x in b] if isinstance(b, list) else []
    e.val("HTTP de respuesta con checkpoint válido", "200", f"{s} (responde {o})", "PASA" if s == 200 else "FALLA")
    e.val("Retorna listado de contratos con identificadores", "Arreglo con objetos {id}", f"{len(ids)} contratos, ej. {ids[:5]}",
          "PASA" if ids and all(isinstance(i, int) for i in ids) else "FALLA")
    e.val("Conserva la estructura de COUPA (return_object=limited)", "Solo el campo id por contrato, sin envoltorio",
          f"llaves por elemento: {sorted({k for x in b for k in x}) if isinstance(b, list) else b}",
          "PASA" if isinstance(b, list) and all(set(x) == {"id"} for x in b) else "FALLA")
    s2, b2, _ = e.get("Detalle del primer id del listado", f"{DET}/{ids[0]}?filter=contract") if ids else (0, None, "")
    e.val("Los identificadores sirven para el flujo siguiente (detalle)", "El primer id del listado consulta su detalle con 200",
          f"id {ids[0] if ids else '-'} -> HTTP {s2}", "PASA" if s2 == 200 else "FALLA")
    s3, b3, _ = e.get("Listado página 2 (offset=50)", f"{BASE}?status=published&checkpoint={CP_OK}&returnObject=limited&offset=50")
    e.val("Observación: paginación de COUPA", "Informativo (no está en el criterio)",
          f"La página 1 trae {len(ids)} ids (límite de COUPA); con offset=50 llegan {len(b3) if isinstance(b3, list) else '-'} más (HTTP {s3}). "
          "El consumidor debe recorrer las páginas.", "INFO")
    return e


def tc_1326915():
    e = Ejec(1326915, 1312672, "Rechazo de la solicitud cuando el parámetro checkpoint es inválido o está ausente")
    s, b, o = e.get("Sin checkpoint", f"{BASE}?status=published&returnObject=limited")
    e.val("Sin checkpoint -> HTTP 400", "400", f"{s}", "PASA" if s == 400 else "FALLA")
    e.val("Sin checkpoint -> no consulta COUPA", "Respuesta generada por Apigee (sin x-coupa-request-id)", f"Responde {o}",
          "PASA" if o == "Apigee" else "FALLA")
    obl = "obligatorio" in msg(b)
    e.val("Sin checkpoint -> mensaje indica que es obligatorio", "Mensaje 'obligatorio' para checkpoint", msg(b), "PASA" if obl else "FALLA")
    for nombre, cp in (("checkpoint con texto", "fecha-mala"), ("checkpoint fecha sin hora", "2026-11-11")):
        s, b, o = e.get(f"Formato inválido: {nombre}", f"{BASE}?status=published&checkpoint={cp}&returnObject=limited")
        e.val(f"Formato inválido ({cp}) -> HTTP 400 sin consultar COUPA", "400, responde Apigee", f"{s}, responde {o}",
              "PASA" if s == 400 and o == "Apigee" else "FALLA")
    fmt = any(t in msg(b) for t in ("ISO", "yyyy", "YYYY", "formato esperado", "T00", "8601"))
    e.val("Formato inválido -> mensaje indica el formato esperado", "Mensaje con el formato de fecha esperado (ej. ISO-8601)", msg(b),
          "PASA" if fmt else "FALLA")
    return e


def tc_1326916():
    e = Ejec(1326916, 1312672, "Respuesta controlada cuando no hay contratos en el rango o COUPA no responde")
    s, b, o = e.get("Checkpoint futuro (rango sin contratos)", f"{BASE}?status=published&checkpoint=2030-01-01T00%3A00%3A00.000Z&returnObject=limited")
    e.val("Rango sin contratos -> respuesta exitosa", "HTTP 200", f"{s} (responde {o})", "PASA" if s == 200 else "FALLA")
    e.val("Rango sin contratos -> listado vacío distinguible de una falla", "Cuerpo [] (no un objeto errors)", msg(b),
          "PASA" if b == [] else "FALLA")
    e.val("COUPA responde error o no responde -> HTTP correspondiente con mensaje", "Código 5xx/4xx con mensaje, sin datos sensibles", NO_REPL_COUPA, "NO REPLICABLE")
    e.val("Falla de COUPA -> no retorna vacío como exitoso", "No 200 con []", NO_REPL_COUPA, "NO REPLICABLE")
    e.val("COUPA responde 401 por token vencido -> renueva y reintenta una vez", "Un reintento con token nuevo", NO_REPL_TOKEN, "NO REPLICABLE")
    return e


# ---------------- HT 1312673 – detalle por id ----------------
def tc_1326917():
    e = Ejec(1326917, 1312673, "Obtención exitosa del detalle de un contrato en COUPA reenviando parámetros variables")
    s, b, o = e.get("Detalle id 209 con filter=contract", f"{DET}/209?filter=contract")
    e.val("Detalle con contract_id válido y filter -> 200", "200 con el detalle", f"{s}, id={b.get('id') if isinstance(b, dict) else '-'}, nombre={b.get('name') if isinstance(b, dict) else '-'}",
          "PASA" if s == 200 and isinstance(b, dict) and b.get("id") == 209 else "FALLA")
    e.val("Conserva la estructura de COUPA sin transformaciones", "Llaves nativas de COUPA (kebab-case: created-at, contract-type, supplier…)",
          (f"{len(b)} llaves kebab-case; incluye created-at={'created-at' in b}, contract-type={'contract-type' in b}, "
           f"supplier={'supplier' in b}, contract-detail={'contract-detail' in b}") if isinstance(b, dict) else str(b),
          "PASA" if isinstance(b, dict) and all(k in b for k in ("contract-type", "created-at", "supplier")) else "FALLA")
    tipos = []
    for i in (227, 258, 374):
        s, b, o = e.get(f"Detalle id {i} (otro tipo)", f"{DET}/{i}?filter=contract")
        tipos.append(f"{i}: HTTP {s}, {(b.get('contract-type') or {}).get('name') if isinstance(b, dict) else '-'}")
    e.val("Mismo proxy para distintos tipos de contrato", "200 en todos, sin lógica por tipo", " | ".join(tipos),
          "PASA" if all("HTTP 200" in t for t in tipos) else "FALLA")
    s, b, o = e.get("filter con otro valor", f"{DET}/209?filter=otro_filtro_qa")
    e.val("Observación: otro valor de filter", "Informativo: el proxy no restringe el valor de filter",
          f"HTTP {s}: {msg(b)}. El mensaje tiene formato de COUPA, pero la respuesta no trae x-coupa-request-id; "
          "confirmar con la traza de Apigee", "INFO")
    s, b, o = e.get("filter + parámetro adicional", f"{DET}/209?filter=contract&return_object=limited")
    e.val("Agregar un parámetro adicional -> se reenvía sin lista fija", "Solicitud procesada (no rechazada por el proxy)", f"HTTP {s} (responde {o}): {msg(b)}",
          "PASA" if s == 200 else "FALLA")
    s, b, o = e.get("filter + parámetro arbitrario", f"{DET}/209?filter=contract&foo=bar")
    e.val("Agregar un parámetro arbitrario -> se reenvía sin lista fija", "Solicitud procesada (no rechazada por el proxy)", f"HTTP {s} (responde {o}): {msg(b)}",
          "PASA" if s == 200 else "FALLA")
    s, b, o = e.get("Sin ningún parámetro", f"{DET}/209")
    e.val("Funciona igual sin filter ni parámetros", "200 con el detalle", f"HTTP {s} (responde {o}): {msg(b)}", "PASA" if s == 200 else "FALLA")
    return e


def tc_1326918():
    e = Ejec(1326918, 1312673, "Rechazo de solicitud con contract_id inválido y renovación de token vencido")
    s, b, o = e.get("contract_id con formato inválido", f"{DET}/abc?filter=contract")
    e.val("contract_id inválido -> HTTP 400 sin consultar COUPA", "400, responde Apigee", f"{s}, responde {o}", "PASA" if s == 400 and o == "Apigee" else "FALLA")
    e.val("contract_id inválido -> mensaje descriptivo", "Mensaje con el motivo del rechazo", msg(b), "PASA" if "tipo de dato" in msg(b) else "FALLA")
    s, b, o = e.get("contract_id ausente", f"{DET}/?filter=contract")
    e.val("contract_id ausente -> HTTP 400 sin consultar COUPA", "400 con mensaje descriptivo", f"HTTP {s} (responde {o}): {msg(b)}",
          "PASA" if s == 400 else "FALLA")
    e.val("COUPA responde 401 por token vencido -> renueva y reintenta una vez", "Un reintento con token nuevo", NO_REPL_TOKEN, "NO REPLICABLE")
    return e


def tc_1326919():
    e = Ejec(1326919, 1312673, "Respuesta controlada cuando el contrato no existe o COUPA no responde")
    s, b, o = e.get("contract_id inexistente", f"{DET}/999999999?filter=contract")
    e.val("Contrato inexistente -> HTTP 404", "404", f"{s} (responde {o})", "PASA" if s == 404 else "FALLA")
    e.val("Contrato inexistente -> mensaje descriptivo, no vacío como exitoso", "Cuerpo con errors y mensaje", msg(b),
          "PASA" if s == 404 and "errors" in msg(b) else "FALLA")
    e.val("COUPA responde error o no responde -> HTTP correspondiente sin datos sensibles", "Código 5xx/4xx con mensaje", NO_REPL_COUPA, "NO REPLICABLE")
    return e


# ---------------- HT 1312671 – autenticación ----------------
def tc_1326920():
    e = Ejec(1326920, 1312671, "Generación exitosa del token de COUPA y reutilización desde caché")
    r1 = e.get("Consumo 1 (usa token del proxy de autenticación)", f"{BASE}?status=published&checkpoint={CP_OK}&returnObject=limited")
    r2 = e.get("Consumo 2 inmediato", f"{DET}/209?filter=contract")
    e.val("El proxy obtiene un token válido y permite consumir los endpoints de COUPA", "Listado y detalle responden 200 desde COUPA",
          f"listado HTTP {r1[0]} ({r1[2]}), detalle HTTP {r2[0]} ({r2[2]})", "PASA" if r1[0] == 200 == r2[0] and r1[2] == "COUPA" == r2[2] else "FALLA")
    e.val("Retorna el token temporal junto con su tiempo de expiración", "token + expires_in", NO_REPL_TOKEN, "PENDIENTE")
    e.val("Segundo consumo reutiliza el token en caché sin consultar COUPA", "Cache hit en Apigee", NO_REPL_TOKEN, "PENDIENTE")
    e.val("TTL de caché menor a la vigencia real del token", "TTL < expires_in con margen", "Requiere la configuración del proxy (TTL) o la traza de Apigee", "PENDIENTE")
    return e


def tc_1326921():
    e = Ejec(1326921, 1312671, "Renovación automática del token cuando la caché alcanza su tiempo de vida")
    e.val("Al vencer el TTL de caché el proxy genera un token nuevo contra COUPA", "Cache miss + llamada de autenticación", NO_REPL_TOKEN, "PENDIENTE")
    e.val("Actualiza la caché con el token nuevo", "Cache populate", NO_REPL_TOKEN, "PENDIENTE")
    e.val("El token renovado sirve para consumir los endpoints", "200 en consumos posteriores al TTL", "Requiere conocer el TTL configurado para consumir después de su vencimiento", "PENDIENTE")
    return e


def tc_1326922():
    e = Ejec(1326922, 1312671, "Rechazo controlado cuando las credenciales son inválidas o COUPA no responde")
    e.val("Credenciales rechazadas por COUPA -> HTTP correspondiente con mensaje sin datos sensibles", "4xx con mensaje", NO_REPL_COUPA, "NO REPLICABLE")
    e.val("COUPA no responde -> HTTP correspondiente con mensaje", "5xx/504 con mensaje", NO_REPL_COUPA, "NO REPLICABLE")
    e.val("No almacena en caché una respuesta fallida", "Sin cache populate en error", NO_REPL_TOKEN, "NO REPLICABLE")
    return e


if __name__ == "__main__":
    for f in (tc_1326914, tc_1326915, tc_1326916, tc_1326917, tc_1326918, tc_1326919, tc_1326920, tc_1326921, tc_1326922):
        f().guardar()
    print("carpeta:", TS)
