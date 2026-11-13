"""Evidencia consolidada del 400 TECH-001 del Composition: re-ejecuta las 6 llamadas al proxy y arma un xlsx
con 3 hojas (micro 05-nov, micro con request de Luis 06-nov, proxy directo hoy). El apikey se lee del pod en
memoria; no se imprime ni se guarda."""
import json
import os
import subprocess
import time
from datetime import datetime

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

OUTPUT = r"C:\Sura\AzureBoards-Workspace\output"
LOG_05 = os.path.join(OUTPUT, "HT_1242638", "20261105_162556", "log_rda_medications_20261105.txt")
LOG_06 = os.path.join(OUTPUT, "RDA_composition_datos_luis", "20261106_165550", "log_rda_medications_20261106.txt")
URL = "https://api.labsura.com/interoperability/v1/composition/prescripcion"
KUBE = ["kubectl", "exec", "deployment/rda-medications-ms", "-n", "interoperabilidad", "-c",
        "relevant-microservices", "--", "cat", "/var/secrets/medications_apikey"]

AZUL = PatternFill("solid", fgColor="1F4E78")
ROJO = PatternFill("solid", fgColor="FFC7CE")
AMARILLO = PatternFill("solid", fgColor="FFEB9C")
VERDE = PatternFill("solid", fgColor="C6EFCE")
CLAVES = ("Message received", "normalized", "failed normalization", "addressing data extracted",
          "Consulting prescription", "Composition request failed", "TECH-001", "ACK sent")


def parametros(last_start, last_end, humanuser=None, author=None, start="2026-07-22", end="2026-09-29"):
    p = [{"name": "eapb", "valueString": "EPS010"},
         {"name": "authoredOn", "part": [{"name": "start", "valueString": start}, {"name": "end", "valueString": end}]},
         {"name": "identifier", "part": [{"name": "type", "valueString": "CC"},
                                         {"name": "value", "valueString": "1037600201"}]}]
    if author:
        p.append({"name": "author", "valueString": author})
    p.append({"name": "lastUpdated", "part": [{"name": "start", "valueString": last_start},
                                              {"name": "end", "valueString": last_end}]})
    if humanuser:
        p.append({"name": "humanuser", "valueString": humanuser})
    p.append({"name": "reason", "valueString": "Consulta de prescripciones RDA por EAPB"})
    return {"resourceType": "Parameters", "parameter": p}


LICED = parametros("2024-01-01", "2026-12-31", "QA-afcontreras", "0500104259", "2026-01-01", "2026-12-31")
CASOS = [
    ("1", "Body igual al que arma el micro (lastUpdated vacío, sin humanuser)", parametros("", ""), "application/json", True, 400),
    ("2", "lastUpdated con fechas, sin humanuser", parametros("2024-01-01", "2026-12-31"), "application/json", True, 400),
    ("3", "lastUpdated con fechas + humanuser", parametros("2024-01-01", "2026-12-31", "QA-afcontreras"), "application/json", True, 400),
    ("4", "Body estilo colección Liced (author, lastUpdated, humanuser)", LICED, "application/json", True, 400),
    ("5", "Body estilo Liced con Content-Type application/fhir+json", LICED, "application/fhir+json", True, 415),
    ("6", "Control: sin apikey", LICED, "application/json", False, 401),
]


def llamar_proxy():
    apikey = subprocess.run(KUBE, capture_output=True, text=True, check=True).stdout.strip()
    filas = []
    for n, desc, body, ct, con_key, esperado in CASOS:
        h = {"Accept": "application/json", "Content-Type": ct} | ({"x-apikey": apikey} if con_key else {})
        t = datetime.now()
        r = requests.post(URL, headers=h, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), timeout=60)
        filas.append({"n": n, "caso": desc, "content_type": ct, "x_apikey": "sí (del pod)" if con_key else "no",
                      "hora_cot": t.strftime("%Y-%m-%d %H:%M:%S"), "status_esperado": esperado,
                      "status": r.status_code, "response": " ".join(r.text.split())[:1500], "request_body": body})
        print(f"{n}. {desc} -> HTTP {r.status_code}")
    return filas


def lineas_log(ruta):
    out = []
    for l in open(ruta, encoding="utf-8"):
        if any(k in l for k in CLAVES) and "GlobalErrorHandler" not in l:
            ts, _, resto = l.partition(" ")
            out.append((ts[:23].replace("T", " "), resto.split("[MEDICATIONS] ", 1)[-1].strip()[:400]))
    return out


def hoja(ws, titulo, nota, encabezado, filas, color_fila, anchos):
    ws.append([titulo]); ws["A1"].font = Font(bold=True, size=13)
    ws.append([nota]); ws["A2"].alignment = Alignment(wrap_text=True)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(encabezado))
    ws.row_dimensions[2].height = 45
    ws.append([])
    ws.append(encabezado)
    for c in ws[4]:
        c.fill, c.font = AZUL, Font(bold=True, color="FFFFFF")
    for f in filas:
        ws.append(list(f))
        relleno = color_fila(f)
        for c in ws[ws.max_row]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if relleno:
                c.fill = relleno
    for i, w in enumerate(anchos):
        ws.column_dimensions[chr(65 + i)].width = w


def color_log(f):
    return ROJO if ("400" in f[1] or "TECH-001" in f[1]) else (AMARILLO if "Consulting" in f[1] else None)


def main():
    carpeta = os.path.join(OUTPUT, "RDA_composition_evidencia_400", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    proxy = llamar_proxy()
    json.dump(proxy, open(os.path.join(carpeta, "llamadas_proxy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    wb = Workbook()
    ws = wb.active; ws.title = "Resumen"
    hoja(ws, "Evidencia 400 TECH-001 · consulta Composition (RDA Medicamentos, QA)",
         "POST https://api.labsura.com/interoperability/v1/composition/prescripcion responde 400 TECH-001 "
         "'Error de validación en la solicitud' (fields vacío) desde el micro y en llamada directa, con cualquier body. "
         "Bloquea HT 1242640, 1242643, 1282949 y 1242646.",
         ["Fecha", "Origen", "Qué se envió", "Resultado"],
         [("2026-11-05", "rda-medications-ms (Pub/Sub)", "3 direccionamientos HT 1242638 (TC 1258875/76/77)", "400 TECH-001 en los 3"),
          ("2026-11-06", "rda-medications-ms (Pub/Sub)", "Request de referencia de desarrollo (Luis), fechas 2026-07-22 a 2026-09-29", "400 TECH-001"),
          (datetime.now().strftime("%Y-%m-%d"), "Llamada directa al proxy", "6 variantes de body/headers (ver hoja 3)",
           ", ".join(f"#{p['n']}={p['status']}" for p in proxy))],
         lambda f: ROJO, [14, 30, 60, 40])
    hoja(wb.create_sheet("1 Micro 05-nov"), "rda-medications-ms · 2026-11-05 (imagen Beta-Estable-4f438d5)",
         "Líneas del log kubectl (hora UTC). Cada mensaje llega a la consulta del Composition y recibe 400 TECH-001.",
         ["Hora (UTC)", "Línea del log"], lineas_log(LOG_05), color_log, [24, 140])
    hoja(wb.create_sheet("2 Micro request Luis 06-nov"), "rda-medications-ms · 2026-11-06 · request de referencia de desarrollo",
         "Mismo 400 con el JSON entregado por Luis (perfil MinSalud, fechas pasadas, referencias del Gobierno).",
         ["Hora (UTC)", "Línea del log"], lineas_log(LOG_06), color_log, [24, 140])
    hoja(wb.create_sheet("3 Proxy directo"), f"Llamada directa al proxy · {datetime.now():%Y-%m-%d} (hora Colombia)",
         "Mismo endpoint que usa el micro, con el apikey del micro. Todas las variantes con apikey y application/json dan 400 "
         "TECH-001; los controles 415 y 401 muestran que el proxy sí valida formato y credencial. Body completo en llamadas_proxy.json.",
         ["#", "Caso", "Content-Type", "x-apikey", "Hora", "HTTP esperado", "HTTP obtenido", "Respuesta"],
         [(p["n"], p["caso"], p["content_type"], p["x_apikey"], p["hora_cot"], p["status_esperado"], p["status"], p["response"])
          for p in proxy],
         lambda f: ROJO if f[6] == 400 else (VERDE if f[6] == f[5] else AMARILLO), [4, 45, 22, 14, 20, 10, 10, 80])
    ruta = os.path.join(carpeta, "Evidencia_400_Composition_RDA.xlsx")
    wb.save(ruta)
    print("Excel:", ruta)


if __name__ == "__main__":
    main()
