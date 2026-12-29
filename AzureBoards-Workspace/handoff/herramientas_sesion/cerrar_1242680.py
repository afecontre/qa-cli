"""Cierra 1258972, 1258974, 1313863 (HT 1242680): el proxy recibe y envía a Healthcare (alcance confirmado por
desarrollo); persistencia como MedicationRequest y evento Pub/Sub quedan como observación fuera del alcance del proxy.
Uso: python cerrar_1242680.py            (dry-run, verifica Bundles en el store)
     python cerrar_1242680.py --aplicar"""
import html
import json
import os
import sys

import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1242680
CARPETA = r"C:\Sura\AzureBoards-Workspace\output\HT_1242680\20261110_113132"
STORE = ("https://healthcare.googleapis.com/v1/projects/gcp-relevant-ws1-interoper-qa/locations/us-east1/"
         "datasets/gcp-relevant-ws1-dataproviders-de-qa-ok/fhirStores/gcp-relevant-ws1-RDAMedicamentos-R4/fhir")
FUERA = "FUERA DE ALCANCE"
COLOR = {"PASA": "C6EFCE", "INFO": "FFFFFF", FUERA: "FFEB9C"}
ALCANCE = ("Alcance del proxy confirmado por desarrollo (2026-11-10): recibir la información de SaludWeb y enviarla a "
           "Healthcare API. El proxy responde 201 y el contenido queda persistido en el store RDAMedicamentos-R4. "
           "<b>Observación fuera del alcance del proxy:</b> el contenido se persiste como recurso Bundle (type=collection) "
           "y no como MedicationRequest, por lo que no se genera evento de MedicationRequest en Pub/Sub hacia "
           "rda-medications-ms; se comunicó al equipo de desarrollo para su revisión.")
NOTAS = {
    1258972: "Recurso MedicationRequestAddressing válido enviado en Bundle: aceptado por el proxy y enviado a Healthcare API. "
             "Observación: el proxy responde 201 (Created); el criterio indica 200.",
    1258974: "Recurso con códigos ministeriales inexistentes (IUM, reasonCode 999, NIT 000000000): el proxy no valida "
             "terminologías ni reglas de negocio del Ministerio, lo acepta (201) y lo envía a Healthcare API.",
    1313863: "Recurso sin referencias FHIR gubernamentales (subject, requester y performer solo con identifier): aceptado (201) "
             "y enviado a Healthcare API. Control sin x-apikey → 401.",
}


def bundle_en_store(ev):
    tok = os.environ["GCP_TOKEN"].strip()
    bid = ev["llamadas"][0]["response"].get("id")
    r = requests.get(f"{STORE}/Bundle/{bid}", headers={"Authorization": f"Bearer {tok}"}, timeout=60)
    if r.status_code not in (200, 404):
        raise SystemExit(f"[ERROR] store respondió {r.status_code}: renovar GCP_TOKEN")
    return bid, r.status_code == 200


def filas(ev, bid, existe):
    out = []
    for f in ev["resultado"]:
        validacion, esperado, obtenido, res = f
        if ("Healthcare" in validacion or "Persistido" in validacion) and res == "FALLA":
            out.append(("Persistido como MedicationRequest en Healthcare API", esperado, "Se persiste como Bundle", FUERA))
        elif "Pub/Sub" in validacion and res == "FALLA":
            out.append(("Evento MedicationRequest en Pub/Sub", esperado, "Sin evento (persistido como Bundle)", FUERA))
        else:
            out.append((validacion, esperado, str(obtenido), res))
    out.insert(1, ("Enviado a Healthcare API (alcance del proxy)", "Recurso presente en el store",
                   f"Bundle/{bid} → {'existe (GET 200)' if existe else 'NO encontrado'}", "PASA" if existe else "FALLA"))
    return out


def xlsx(tc, ev, f, ruta):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.append([f"HT {HT} · TC {tc} · {ev['titulo']}"]); ws["A1"].font = Font(bold=True, size=12)
    ws.append(["Ejecutado 2026-11-10 11:31 (hora Colombia) · POST https://api.labsura.com/interoperability/v1/addressing/medications"])
    ws.append([])
    ws.append(["Validación", "Esperado", "Obtenido", "Resultado"])
    for c in ws[4]:
        c.fill, c.font = PatternFill("solid", fgColor="1F4E78"), Font(bold=True, color="FFFFFF")
    for fila in f:
        ws.append(list(fila))
        for c in ws[ws.max_row]:
            c.fill = PatternFill("solid", fgColor=COLOR.get(fila[3], "FFC7CE"))
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCD", (55, 40, 55, 18)):
        ws.column_dimensions[col].width = w
    wb.save(ruta)


def comentario(tc, ev, f, adjuntos):
    tabla = "".join(f'<tr style="background:#{COLOR.get(x[3], "FFC7CE")}"><td>{html.escape(x[0])}</td><td>{html.escape(str(x[1]))}</td>'
                    f'<td>{html.escape(x[2][:200])}</td><td><b>{x[3]}</b></td></tr>' for x in f)
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (f"<div><b>Ejecución QA - TC {tc}</b>: {html.escape(ev['titulo'])} → <b>EXITOSO (alcance del proxy)</b></div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse">'
            '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
            f"{tabla}</table><br><div><b>Notas:</b> {NOTAS[tc]}</div><div>{ALCANCE}</div>"
            "<div>x-apikey de consumo entregado por desarrollo (no se registra en la evidencia).</div>"
            f"<div>Evidencia adjunta: {links}</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc in NOTAS:
        ev = json.load(open(os.path.join(CARPETA, f"TC_{tc}.json"), encoding="utf-8"))
        bid, existe = bundle_en_store(ev)
        f = filas(ev, bid, existe)
        print(f"TC {tc} | {ado.get_wi(tc)['fields']['System.State']} -> Cerrado | Bundle {bid} en store: {existe} | {[x[3] for x in f]}")
        if not aplicar:
            continue
        if not existe or "FALLA" in [x[3] for x in f]:
            print("   [OMITIDO] tiene FALLA, no se cierra")
            continue
        ruta = os.path.join(CARPETA, f"Evidencia_TC_{tc}_final.xlsx")
        xlsx(tc, ev, f, ruta)
        adjuntos = []
        for archivo, nombre in ((ruta, f"Evidencia_TC_{tc}_HT{HT}.xlsx"), (os.path.join(CARPETA, f"TC_{tc}.json"), f"Llamadas_TC_{tc}_HT{HT}.json")):
            url = ado.subir_attachment(archivo, nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(tc, ev, f, adjuntos)), "| estado", ado.set_estado(tc, "Cerrado"))
    if aplicar:
        for w in ado.get_varios(list(NOTAS)):
            print(w["id"], w["fields"]["System.State"], sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")


if __name__ == "__main__":
    main()
