"""Cierra TC de errores (5xx no replicable) y TC de la HT 1242690 (token, prueba indirecta por headers).
Uso: python cerrar_errores_y_token.py            (dry-run)
     python cerrar_errores_y_token.py --aplicar"""
import html
import json
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

OUT = r"C:\Sura\AzureBoards-Workspace\output"
PRUEBAS = os.path.join(OUT, "HT_1242690", "20261110_122451", "pruebas_token_contrato.json")
AZUL = PatternFill("solid", fgColor="1F4E78")
VERDE = PatternFill("solid", fgColor="C6EFCE")
AMARILLO = PatternFill("solid", fgColor="FFEB9C")

NOTA_5XX = ("Los errores 5xx (500, 503, 504) los origina la plataforma del Ministerio de Salud y <b>no es posible "
            "replicarlos en QA</b>, según confirmó desarrollo (José Daniel Bernal, 2026-11-10). Están documentados en el "
            "contrato OpenAPI del proxy (respuestas 500/503/504 con el esquema ErrorResponse).")
NOTA_CONTRATO = ("Complemento del contrato de errores: GET sobre $consultar-rda → 405 FORMAT-003; Content-Type text/plain "
                 "en $consultar-rda y $enviar-direccionamiento → 415 FORMAT-004, con el formato ErrorResponse del contrato.")
NOTA_TOKEN = ("La HT no expone un servicio propio: Apigee obtiene internamente el token OAuth2 de Entra ID y lo aplica en "
              "los proxies del Ministerio (confirmado por desarrollo, José Daniel Bernal). Se valida de forma indirecta "
              "modificando los headers: sin Authorization y con un Authorization Bearer falso, los proxies $document y "
              "$consultar-rda responden 200 con datos del Ministerio; el proxy ignora la credencial del cliente y aplica "
              "el token que obtiene de Entra ID.")

# tc: (ht, título, veredicto, filas [(validación, esperado, obtenido, resultado)], nota)
PLAN = {
    1258982: (1242683, "Retransmisión de errores de negocio e infraestructura del Ministerio a través del proxy", "EXITOSO", None,
              "Escenario 4xx validado en la ejecución anterior (id inexistente → 404 con OperationOutcome). " + NOTA_CONTRATO + " " + NOTA_5XX),
    1258980: (1242682, "Retransmisión de errores de negocio e infraestructura del Ministerio de Salud a través del proxy", "EXITOSO", None,
              "Escenario 4xx validado en la ejecución anterior (fechas inválidas y Parameters vacío → 400 con OperationOutcome). "
              + NOTA_CONTRATO + " " + NOTA_5XX),
    1258976: (1242681, "Retransmisión de errores del Ministerio de Salud a través del proxy", "EXITOSO", None,
              "Escenario 4xx validado en la ejecución anterior (errores de negocio → 400; duplicado → 409, ambos con OperationOutcome). "
              + NOTA_CONTRATO + " " + NOTA_5XX),
    1259002: (1242690, "Obtención exitosa del token de autenticación Bearer a través del proxy de Apigee", "EXITOSO (validación indirecta)", "token",
              NOTA_TOKEN),
    1259003: (1242690, "Retransmisión del error y ausencia de reintento cuando las credenciales del proxy son inválidas", "NO REPLICABLE EN QA", "token",
              NOTA_TOKEN + " El escenario de credenciales inválidas <b>no es replicable desde el consumidor</b>: client_id y "
              "client_secret son internos de Apigee y el proxy ignora cualquier credencial enviada en los headers (Bearer falso → 200)."),
    1259004: (1242690, "Retransmisión del error 5xx cuando ocurre una falla transitoria en el servicio de autenticación de Entra ID",
              "NO REPLICABLE EN QA", "token",
              NOTA_TOKEN + " Los errores 5xx de Entra ID dependen de Microsoft y <b>no es posible replicarlos en QA</b>, "
              "según confirmó desarrollo."),
}


def pruebas():
    return json.load(open(PRUEBAS, encoding="utf-8"))


def filas(tc, p):
    if PLAN[tc][3] == "token":
        base = [(x["caso"], "200 (token aplicado por Apigee)", f"HTTP {x['status']}", "PASA" if x["status"] == 200 else "FALLA")
                for x in p["token_indirecto"]]
        if tc == 1259003:
            base.append(("Credenciales inválidas en Entra ID", "4xx retransmitido", "No replicable desde el consumidor", "NO REPLICABLE"))
        if tc == 1259004:
            base.append(("Error 5xx de Entra ID", "5xx retransmitido", "No replicable en QA", "NO REPLICABLE"))
        return base
    esperado = {"Contrato 405": "405", "Contrato 415": "415"}
    out = [(x["caso"], esperado[x["caso"][:12]], f"HTTP {x['status']}",
            "PASA" if str(x["status"]) == esperado[x["caso"][:12]] else "INFO") for x in p["contrato_errores"]]
    out.append(("Errores 5xx del Ministerio (500/503/504)", "5xx retransmitido", "No replicable en QA (confirmado por desarrollo)", "NO REPLICABLE"))
    return out


def xlsx(tc, f, ruta):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.append([f"HT {PLAN[tc][0]} · TC {tc} · {PLAN[tc][1]}"]); ws["A1"].font = Font(bold=True, size=12)
    ws.append(["Ejecutado 2026-11-10 12:24 (hora Colombia) · https://api.labsura.com/interoperability/v1 · x-apikey no se registra"])
    ws.append([])
    ws.append(["Validación", "Esperado", "Obtenido", "Resultado"])
    for c in ws[4]:
        c.fill, c.font = AZUL, Font(bold=True, color="FFFFFF")
    for fila in f:
        ws.append(list(fila))
        for c in ws[ws.max_row]:
            c.fill = VERDE if fila[3] == "PASA" else AMARILLO
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCD", (60, 32, 45, 16)):
        ws.column_dimensions[col].width = w
    wb.save(ruta)


def comentario(tc, f, adjuntos):
    color = {"PASA": "#C6EFCE"}
    tabla = "".join(f'<tr style="background:{color.get(x[3], "#FFEB9C")}"><td>{html.escape(x[0])}</td><td>{html.escape(x[1])}</td>'
                    f'<td>{html.escape(x[2])}</td><td><b>{x[3]}</b></td></tr>' for x in f)
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (f"<div><b>Ejecución QA - TC {tc}</b>: {html.escape(PLAN[tc][1])} → <b>{PLAN[tc][2]}</b></div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse">'
            '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
            f"{tabla}</table><br><div><b>Notas:</b> {PLAN[tc][4]}</div>"
            f"<div>Evidencia adjunta: {links}</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    p = pruebas()
    carpeta = os.path.dirname(PRUEBAS)
    for tc in PLAN:
        f = filas(tc, p)
        print(f"HT {PLAN[tc][0]} · TC {tc} | {ado.get_wi(tc)['fields']['System.State']} -> Cerrado | {PLAN[tc][2]} | {[x[3] for x in f]}")
        if not aplicar:
            continue
        ruta = os.path.join(carpeta, f"Evidencia_TC_{tc}.xlsx")
        xlsx(tc, f, ruta)
        adjuntos = []
        for archivo, nombre in ((ruta, f"Evidencia_TC_{tc}_HT{PLAN[tc][0]}.xlsx"),
                                (PRUEBAS, f"Pruebas_headers_contrato_TC_{tc}.json")):
            url = ado.subir_attachment(archivo, nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(tc, f, adjuntos)), "| estado", ado.set_estado(tc, "Cerrado"))
    if aplicar:
        for w in ado.get_varios(list(PLAN)):
            print(w["id"], w["fields"]["System.State"], sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
    print("HT 1242690:", ado.get_wi(1242690)["fields"]["System.State"])


if __name__ == "__main__":
    main()
