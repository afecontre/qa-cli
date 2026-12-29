"""Correcciones en ADO (RDA Apigee):
 A. Reemplaza la evidencia de 1258982/1258980/1258976 (una por proxy, 405 con Content-Type válido) y de
    1259002/1259003/1259004 (texto "Esperado" aclarado). Los TC siguen Cerrados.
 B. Cierra 1258972, 1258974, 1313863 (HT 1242680) -> delega en cerrar_1242680.py.
 C. Quita nombres de desarrolladores de comentarios ya publicados (los reemplaza por "equipo de desarrollo").
Uso: python correcciones_apigee.py            (dry-run: ejecuta llamadas de lectura y muestra el plan)
     python correcciones_apigee.py --aplicar"""
import html
import json
import os
import re
import subprocess
import sys
import time

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

SCRATCH = os.path.dirname(os.path.abspath(__file__))
OUT = r"C:\Sura\AzureBoards-Workspace\output"
BASE = "https://api.labsura.com/interoperability/v1"
COMP = "283d9755-736e-4a43-b235-e594a5ae009c"
COLOR = {"PASA": "C6EFCE", "NO REPLICABLE": "FFEB9C"}
FIVEXX = ("Errores 5xx del Ministerio (500/503/504)", "5xx retransmitido",
          "No replicable en QA: los origina el Ministerio (confirmado por el equipo de desarrollo; documentados en el contrato OpenAPI)",
          "NO REPLICABLE")
TITULOS = {
    1258982: (1242683, "Retransmisión de errores de negocio e infraestructura del Ministerio a través del proxy"),
    1258980: (1242682, "Retransmisión de errores de negocio e infraestructura del Ministerio de Salud a través del proxy"),
    1258976: (1242681, "Retransmisión de errores del Ministerio de Salud a través del proxy"),
    1259002: (1242690, "Obtención exitosa del token de autenticación Bearer a través del proxy de Apigee"),
    1259003: (1242690, "Retransmisión del error y ausencia de reintento cuando las credenciales del proxy son inválidas"),
    1259004: (1242690, "Retransmisión del error 5xx cuando ocurre una falla transitoria en el servicio de autenticación de Entra ID"),
}


def llamar(metodo, ruta, ct=None, body=None):
    h = {"x-apikey": os.environ["RDA_APIKEY_MINSALUD"], "Accept": "application/json"}
    if ct:
        h["Content-Type"] = ct
    r = requests.request(metodo, BASE + ruta, headers=h, data=body, timeout=120)
    try:
        cuerpo = r.json()
    except ValueError:
        cuerpo = r.text
    return {"metodo": metodo, "url": BASE + ruta, "content_type": ct or "(sin header)", "status": r.status_code,
            "hora_cot": time.strftime("%Y-%m-%d %H:%M:%S"), "response": cuerpo}


def resumen(x):
    c = x["response"]
    if isinstance(c, dict) and c.get("resourceType") == "OperationOutcome":
        return f"HTTP {x['status']} · OperationOutcome"
    if isinstance(c, dict) and c.get("errors"):
        return f"HTTP {x['status']} · {c['errors'][0].get('id')} {c['errors'][0].get('message')}"
    return f"HTTP {x['status']}"


def ok(validacion, esperado, x, codigo):
    return (validacion, esperado, resumen(x), "PASA" if x["status"] == codigo else "FALLA")


def previa(ht, carpeta, tc):
    return json.load(open(os.path.join(OUT, f"HT_{ht}", carpeta, f"TC_{tc}.json"), encoding="utf-8"))


def evidencias():
    params = json.dumps({"resourceType": "Parameters", "parameter": [{"name": "eapb", "valueString": "EPS010"}]})
    ev, llamadas = {}, {}
    # 1258982 · $document
    a = llamar("GET", "/composition/00000000-0000-4000-8000-000000000000/document")
    b = llamar("DELETE", f"/composition/{COMP}/document", "application/json", "{}")
    c = llamar("POST", f"/composition/{COMP}/document", "application/json", "{}")
    llamadas[1258982] = [a, b, c]
    ev[1258982] = [ok("Composition inexistente: retransmite el 4xx del Ministerio", "404 con OperationOutcome", a, 404),
                   ok("DELETE sobre $document (solo GET), Content-Type válido", "405 FORMAT-003", b, 405),
                   ok("POST sobre $document (solo GET), Content-Type válido", "405 FORMAT-003", c, 405), FIVEXX]
    # 1258980 · $consultar-rda
    p = previa(1242682, "20261110_111442", 1258980)
    d = llamar("GET", "/composition/prescripcion", "application/json")
    e = llamar("POST", "/composition/prescripcion", "text/plain", params)
    llamadas[1258980] = p["llamadas"] + [d, e]
    ev[1258980] = [(f[0], f[1], str(f[2])[:120], f[3]) for f in p["resultado"] if f[3] != "PENDIENTE"] + \
                  [ok("GET sobre $consultar-rda (solo POST)", "405 FORMAT-003", d, 405),
                   ok("Content-Type text/plain", "415 FORMAT-004", e, 415), FIVEXX]
    # 1258976 · $enviar-direccionamiento (400/409 de la ejecución anterior: repetirlos crearía registros en el Ministerio)
    p = previa(1242681, "20261110_112358", 1258976)
    f_ = llamar("GET", "/medication/addressing", "application/json")
    g = llamar("POST", "/medication/addressing", "text/plain", "{}")
    llamadas[1258976] = p["llamadas"] + [f_, g]
    ev[1258976] = [(f[0], f[1], str(f[2])[:120], f[3]) for f in p["resultado"] if f[3] != "PENDIENTE"] + \
                  [ok("GET sobre $enviar-direccionamiento (solo POST)", "405 FORMAT-003", f_, 405),
                   ok("Content-Type text/plain", "415 FORMAT-004", g, 415), FIVEXX]
    # token (pruebas por headers del 2026-11-10 12:24, se aclara el esperado)
    tk = json.load(open(os.path.join(OUT, "HT_1242690", "20261110_122451", "pruebas_token_contrato.json"), encoding="utf-8"))
    filas_tk = [(x["caso"], "200: Apigee ignora el Bearer del cliente e inyecta el token de Entra ID "
                 "(si usara el Bearer falso, el Ministerio respondería 401)", f"HTTP {x['status']} · Bundle con datos del Ministerio",
                 "PASA" if x["status"] == 200 else "FALLA") for x in tk["token_indirecto"]]
    for tc in (1259002, 1259003, 1259004):
        llamadas[tc] = tk["token_indirecto"]
        ev[tc] = list(filas_tk)
    ev[1259003].append(("Credenciales inválidas en Entra ID", "4xx retransmitido",
                        "No replicable desde el consumidor: client_id/client_secret son internos de Apigee", "NO REPLICABLE"))
    ev[1259004].append(("Error 5xx de Entra ID", "5xx retransmitido", "No replicable en QA (depende de Microsoft)", "NO REPLICABLE"))
    return ev, llamadas


def xlsx(tc, filas, ruta):
    ht, titulo = TITULOS[tc]
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.append([f"HT {ht} · TC {tc} · {titulo}"]); ws["A1"].font = Font(bold=True, size=12)
    ws.append([f"Evidencia consolidada {time.strftime('%Y-%m-%d %H:%M')} (hora Colombia) · {BASE} · x-apikey no se registra"])
    ws.append([])
    ws.append(["Validación", "Esperado", "Obtenido", "Resultado"])
    for c in ws[4]:
        c.fill, c.font = PatternFill("solid", fgColor="1F4E78"), Font(bold=True, color="FFFFFF")
    for f in filas:
        ws.append(list(f))
        for c in ws[ws.max_row]:
            c.fill = PatternFill("solid", fgColor=COLOR.get(f[3], "FFC7CE"))
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCD", (55, 50, 60, 16)):
        ws.column_dimensions[col].width = w
    wb.save(ruta)


def quitar_adjuntos(ado, tc, nombres):
    w = ado.get_wi(tc, relations=True)
    idx = [i for i, r in enumerate(w.get("relations", []))
           if r["rel"] == "AttachedFile" and r.get("attributes", {}).get("name") in nombres]
    if not idx:
        return 0
    ops = [{"op": "test", "path": "/rev", "value": w["rev"]}] + [{"op": "remove", "path": f"/relations/{i}"} for i in sorted(idx, reverse=True)]
    r = ado._req("PATCH", ado._wit(f"workitems/{tc}?api-version=7.1"), headers=ado._headers(patch=True), json=ops, timeout=60)
    return len(idx) if r.status_code == 200 else f"error {r.status_code}"


NOTA_ERRORES = ("Los errores 5xx (500, 503, 504) los origina la plataforma del Ministerio de Salud y <b>no es posible "
                "replicarlos en QA</b>, según confirmó el equipo de desarrollo (2026-11-10); están documentados en el contrato "
                "OpenAPI del proxy (respuestas 500/503/504 con el esquema ErrorResponse). Errores propios del proxy: el método no "
                "permitido responde 405 FORMAT-003 y un Content-Type no soportado 415 FORMAT-004 (el proxy valida primero el "
                "formato y luego el método).")
NOTA_TOKEN = ("La HT no expone un servicio propio: Apigee obtiene internamente el token OAuth2 de Entra ID y lo aplica en los "
              "proxies del Ministerio (confirmado por el equipo de desarrollo). Se valida de forma indirecta modificando los "
              "headers: sin Authorization y con un Authorization Bearer falso los proxies responden 200 con datos del Ministerio, "
              "porque Apigee ignora la credencial del cliente e inyecta el token de Entra ID (si usara el Bearer falso, el "
              "Ministerio respondería 401).")
EXTRA = {1259003: " El escenario de credenciales inválidas <b>no es replicable desde el consumidor</b>: client_id y client_secret "
                  "son internos de Apigee.",
         1259004: " Los errores 5xx de Entra ID dependen de Microsoft y <b>no es posible replicarlos en QA</b>."}
VEREDICTO = {1259002: "EXITOSO (validación indirecta)", 1259003: "NO REPLICABLE EN QA", 1259004: "NO REPLICABLE EN QA"}


def editar_cierre(ado, tc, filas, adj):
    r = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=60)
    cierres = [c for c in r.json().get("comments", [])
               if "Ejecución QA - TC" in html.unescape(c["text"]) and "Contreras" in c["createdBy"]["displayName"]]
    if not cierres:
        return "sin comentario de cierre"
    cid = max(cierres, key=lambda c: c["id"])["id"]
    ht, titulo = TITULOS[tc]
    color = {"PASA": "#C6EFCE", "NO REPLICABLE": "#FFEB9C"}
    tabla = "".join(f'<tr style="background:{color.get(f[3], "#FFC7CE")}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
                    f'<td>{html.escape(str(f[2])[:200])}</td><td><b>{f[3]}</b></td></tr>' for f in filas)
    nota = (NOTA_TOKEN + EXTRA.get(tc, "")) if ht == 1242690 else NOTA_ERRORES
    texto = (f"<div><b>Ejecución QA - TC {tc}</b>: {html.escape(titulo)} → <b>{VEREDICTO.get(tc, 'EXITOSO')}</b></div><br>"
             '<table border="1" cellpadding="4" style="border-collapse:collapse">'
             '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
             f"{tabla}</table><br><div><b>Notas:</b> {nota}</div>"
             "<div>Ambiente QA: https://api.labsura.com/interoperability/v1 (el x-apikey no se registra en la evidencia).</div>"
             f"<div>Evidencia adjunta: {' · '.join(adj)}</div>"
             "<div><i>Evidencia actualizada el 2026-11-10: pruebas separadas por proxy; el 405 se valida con un Content-Type válido.</i></div>")
    e = ado._req("PATCH", ado._wit(f"workItems/{tc}/comments/{cid}?api-version=7.1-preview.4"),
                 headers=ado._headers(), json={"text": texto}, timeout=60)
    return f"{cid} → {e.status_code}"


# ---- C. nombres de desarrolladores en comentarios ----
REEMPLAZOS = [
    ("Luis Rafael Vicent (HT 1242639", "El equipo de desarrollo (HT 1242639"),
    ("se solicitó a desarrollo (José Daniel Bernal) simularlo", "se solicitó al equipo de desarrollo simularlo"),
    ("según confirmó desarrollo (José Daniel Bernal, 2026-11-10)", "según confirmó el equipo de desarrollo (2026-11-10)"),
    ("(confirmado por desarrollo, José Daniel Bernal)", "(confirmado por el equipo de desarrollo)"),
]
NOMBRES = re.compile(r"Luis Rafael|Vicent|Jos(é|&eacute;) Daniel|Bernal|Bol[ií]var|Mosquera", re.I)
REVISAR = [1242640, 1242643, 1282949, 1242646, 1258982, 1258980, 1258976, 1259002, 1259003, 1259004,
           1258981, 1258983, 1258978, 1258979, 1258975, 1258977, 1258973,
           1258872, 1258873, 1258874, 1258875, 1258876, 1258877, 1258866, 1258867, 1258868, 1258869, 1258870, 1258871]


def comentarios_con_nombres(ado):
    out = []
    for wid in REVISAR:
        r = ado._req("GET", ado._wit(f"workItems/{wid}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=60)
        for c in r.json().get("comments", []):
            texto = html.unescape(c["text"])
            if NOMBRES.search(texto):
                nuevo = texto
                for a, b in REEMPLAZOS:
                    nuevo = nuevo.replace(a, b)
                out.append((wid, c["id"], c["createdBy"]["displayName"], texto, nuevo))
    return out


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    print("=== A. Evidencia por proxy ===")
    ev, llamadas = evidencias()
    carpeta = os.path.join(OUT, "Apigee_evidencia_v2", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    for tc, filas in ev.items():
        ht = TITULOS[tc][0]
        print(f"TC {tc} (HT {ht}): " + " | ".join(f"{f[0][:45]} → {f[2][:40]} [{f[3]}]" for f in filas))
        if aplicar:
            ruta = os.path.join(carpeta, f"Evidencia_TC_{tc}_HT{ht}_v2.xlsx")
            xlsx(tc, filas, ruta)
            jr = os.path.join(carpeta, f"Llamadas_TC_{tc}_v2.json")
            json.dump(llamadas[tc], open(jr, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            quitados = quitar_adjuntos(ado, tc, {f"Evidencia_TC_{tc}_HT{ht}.xlsx", f"Pruebas_headers_contrato_TC_{tc}.json"})
            adj = []
            for archivo, nombre in ((ruta, os.path.basename(ruta)), (jr, os.path.basename(jr))):
                url = ado.subir_attachment(archivo, nombre)
                ado.vincular_attachment(tc, url, nombre)
                adj.append(f'<a href="{url}">{nombre}</a>')
            print(f"   adjuntos quitados: {quitados} | comentario de cierre editado: {editar_cierre(ado, tc, filas, adj)}")
    print("\n=== B. Cierre 1242680 (1258972, 1258974, 1313863) ===")
    cmd = [sys.executable, os.path.join(SCRATCH, "cerrar_1242680.py")] + (["--aplicar"] if aplicar else [])
    print(subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").stdout.strip())
    print("\n=== C. Comentarios con nombres de desarrolladores ===")
    for wid, cid, autor, antes, despues in comentarios_con_nombres(ado):
        restantes = sorted(set(m.group(0) for m in NOMBRES.finditer(despues)))
        print(f"WI {wid} · comentario {cid} ({autor}) · nombres tras reemplazo: {restantes or 'ninguno'}")
        if aplicar and "Contreras" in autor and not restantes:
            r = ado._req("PATCH", ado._wit(f"workItems/{wid}/comments/{cid}?api-version=7.1-preview.4"),
                         headers=ado._headers(), json={"text": despues}, timeout=60)
            print("   editado", r.status_code)


if __name__ == "__main__":
    main()
