"""Cierre de TCs de HT 1242637 con la evidencia de logs (corrida 2026-11-05): adjuntos + comentario + estado Cerrado."""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

COLOR = {"PASA": "#C6EFCE", "FALLA": "#FFC7CE", "PENDIENTE": "#FFEB9C", "INFO": "#FFFFFF"}
LOG = "log_rda_medications_20261105.txt"
NOTA = {
    1258872: "Hallazgo fuera de alcance (no afecta este TC): tras normalizar, la consulta de Composition al Gobierno "
             "respondió 400 TECH-001 'Error de validación en la solicitud' (eapb=EPS010, CC 1037600201). "
             "Se analizará en las HT 1242639 / 1281924.",
    1258873: "Además del log de error y el ACK, el ms publica el mensaje en rda-fhir-medication-routing-failed y "
             "notifica a SaludWeb con outcome=UNPROCESSABLE.",
    1258874: "Observación para el equipo: el descarte del recurso Patient se registra en nivel INFO, sin publicar en "
             "-failed ni notificar a SaludWeb (a diferencia del JSON mal formado). Cumple el criterio; se consultará "
             "si el comportamiento es intencional.",
}


def comentario(ev, adjuntos):
    pub = ev["publicacion"]
    filas = "".join(
        f'<tr style="background:{COLOR.get(f[3], "#FFEB9C")}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
        f'<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in ev["resultado"])
    log = "<br>".join(html.escape(l.split("  ", 1)[-1]) for l in ev["log_microservicio"])
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (
        f"<div><b>Ejecución QA (re-ejecución con logs) - TC {ev['tc']}</b>: {html.escape(ev['titulo'])} → <b>EXITOSO</b></div>"
        f"<div>Tópico: <code>{pub['topico'].split('/')[-1]}</code> · Suscripción: <code>rda-fhir-medication-routing-sub</code></div>"
        f"<div>messageId: <code>{pub['messageId']}</code> · Publicado: {pub['publicado_cot']} (hora Colombia) / {pub['publicado_utc']}</div><br>"
        '<table border="1" cellpadding="4" style="border-collapse:collapse">'
        '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
        f"{filas}</table><br>"
        f"<div><b>Log rda-medications-ms (kubectl, namespace interoperabilidad):</b></div>"
        f'<div style="font-family:Consolas,monospace;font-size:11px">{log}</div><br>'
        f"<div><b>Notas:</b> {NOTA[ev['tc']]}</div>"
        "<div>Precondición simulada: el FHIR store RDAMedicamentos-R4 no tiene notificationConfigs, por lo que el mensaje "
        "se publicó directo en el tópico imitando la notificación de Healthcare API. Esta ejecución reemplaza el "
        "pendiente de logs de la corrida del 2026-11-04.</div>"
        f"<div>Evidencia adjunta: {links}</div>")


def main():
    carpeta = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc in (1258872, 1258873, 1258874):
        ev = json.load(open(os.path.join(carpeta, f"TC_{tc}.json"), encoding="utf-8"))
        estado = ado.get_wi(tc)["fields"]["System.State"]
        print(tc, estado, [f[3] for f in ev["resultado"]], len(ev["log_microservicio"]), "lineas log")
        if not aplicar:
            continue
        adjuntos = []
        for ruta, nombre in ((os.path.join(carpeta, f"Evidencia_TC_{tc}.xlsx"), f"Evidencia_TC_{tc}_HT1242637_v2.xlsx"),
                             (os.path.join(carpeta, LOG), f"Log_rda_medications_TC_{tc}_20261105.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(ev, adjuntos)))
        print("   Cerrado", ado.set_estado(tc, "Cerrado"))


if __name__ == "__main__":
    main()
