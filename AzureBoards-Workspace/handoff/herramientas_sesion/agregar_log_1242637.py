"""Agrega el log de rda-medications-ms a la evidencia de cada TC y resuelve las filas PENDIENTE."""
import json, os, sys
sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
os.chdir(r"C:\Sura\AzureBoards-Workspace")
import e2e_pubsub_rda as e2e

CARPETA = r"output\HT_1242637\20261105_141001"
lineas = [l.rstrip("\n") for l in open(os.path.join(CARPETA, "log_rda_medications_20261105.txt"), encoding="utf-8-sig") if l.strip()]

VEREDICTO = {
    1258872: ("PASA", "Log: 'MedicationRequestAddressing received' con resourceId, identifier QA-PUBSUB-...-OK y "
              "action=CreateResource; luego 'MedicationRequest normalized' y 'Message processed and ACK sent'."),
    1258873: ("PASA", "Log ERROR (BusinessException): 'Invalid message: payload is not valid JSON'; publica en "
              "rda-fhir-medication-routing-failed, notifica a SaludWeb outcome=UNPROCESSABLE y envía ACK."),
    1258874: ("PASA", "Log: 'Event discarded, not a processable MedicationRequest event: resourceType=Patient' y ACK. "
              "Observación: queda en nivel INFO, sin publicar en -failed ni notificar a SaludWeb."),
}

for tc, (res, nota) in VEREDICTO.items():
    pj = os.path.join(CARPETA, f"TC_{tc}.json")
    ev = json.load(open(pj, encoding="utf-8"))
    mid = ev["publicacion"]["messageId"]
    extracto = []
    for l in lineas:
        if mid in l:
            extracto.append(l)
        elif extracto and tc == 1258872 and "[MEDICATIONS]" in l and "messageId=" not in l and not l.split("Z ", 1)[-1].startswith("2026-11-05T19:13"):
            extracto.append(l)  # lineas del mismo flujo sin messageId (normalizacion, consulta Composition)
        elif extracto and tc == 1258872 and l.startswith("2026-11-05T19:10:13") :
            extracto.append(l)
    extracto = list(dict.fromkeys(extracto))
    for f in ev["resultado"]:
        if f[3] == "PENDIENTE":
            f[2], f[3], f[4] = "registrado en log", res, nota
    ev["log_microservicio"] = extracto
    json.dump(ev, open(pj, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    ruta = os.path.join(CARPETA, f"Evidencia_TC_{tc}.xlsx")
    e2e.guardar_xlsx(ruta, tc, ev["titulo"], ev, ev["resultado"])
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font
    wb = load_workbook(ruta)
    ws = wb.create_sheet("Log microservicio", 1)
    ws.append(["kubectl logs deployment/rda-medications-ms -n interoperabilidad -c relevant-microservices"])
    ws["A1"].font = Font(bold=True)
    ws.append([f"Filtrado por messageId {mid}"])
    ws.append([])
    for l in extracto:
        ws.append([l[:32000]])
        c = ws.cell(ws.max_row, 1)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        c.font = Font(name="Consolas", size=9, color="A3272E" if " ERROR " in l else ("8A5A00" if " WARN " in l else "16231F"))
    ws.column_dimensions["A"].width = 180
    wb.save(ruta)
    print(tc, res, f"{len(extracto)} lineas de log")
