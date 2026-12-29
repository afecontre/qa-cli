"""Sube la evidencia de HT 1242637 a cada TC: adjunto xlsx + comentario en Discusion. No cambia estados."""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

COLOR = {"PASA": "#C6EFCE", "FALLA": "#FFC7CE", "PENDIENTE": "#FFEB9C", "INFO": "#FFFFFF"}


def comentario(ev, url_adj, nombre):
    pub = ev["publicacion"]
    filas = "".join(
        f'<tr style="background:{COLOR.get(f[3], "#FFEB9C")}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
        f'<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in ev["resultado"])
    return (
        f"<div><b>Ejecución QA - TC {ev['tc']}</b>: {html.escape(ev['titulo'])}</div>"
        f"<div>Tópico: <code>{pub['topico'].split('/')[-1]}</code> · Suscripción: <code>rda-fhir-medication-routing-sub</code></div>"
        f"<div>messageId: <code>{pub['messageId']}</code> · Publicado: {pub['publicado_cot']} (hora Colombia) / {pub['publicado_utc']}</div>"
        f"<div>Ventana medida (UTC): {ev['ventana_utc'][0]} a {ev['ventana_utc'][1]}</div><br>"
        '<table border="1" cellpadding="4" style="border-collapse:collapse">'
        '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
        f"{filas}</table><br>"
        "<div><b>Notas:</b> el FHIR store RDAMedicamentos-R4 no tiene notificationConfigs, por lo que el mensaje se "
        "publicó directo en el tópico imitando la notificación de Healthcare API (recurso completo + atributos). "
        "El ACK se verificó con Cloud Monitoring. La validación de logs queda PENDIENTE: la cuenta de QA no tiene "
        "permiso de logs (kubectl / Cloud Logging); se solicitará al equipo el log de rda-medications-ms en la ventana indicada.</div>"
        f'<div>Evidencia adjunta: <a href="{url_adj}">{nombre}</a></div>')


def main():
    carpeta = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config()) if aplicar else None
    for tc in (1258872, 1258873, 1258874):
        ev = json.load(open(os.path.join(carpeta, f"TC_{tc}.json"), encoding="utf-8"))
        xlsx = os.path.join(carpeta, f"Evidencia_TC_{tc}.xlsx")
        print(tc, [f[3] for f in ev["resultado"]], os.path.basename(xlsx))
        if not aplicar:
            continue
        nombre = f"Evidencia_TC_{tc}_HT1242637.xlsx"
        url = ado.subir_attachment(xlsx, nombre)
        ado.vincular_attachment(tc, url, nombre)
        ado.comentar(tc, comentario(ev, url, nombre))
        print("   adjunto + comentario OK")


if __name__ == "__main__":
    main()
