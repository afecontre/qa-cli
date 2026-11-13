"""HT 1242638: adjunta evidencia + comentario; 1258875/77 a Cerrado, 1258876 a En progreso con hallazgo."""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

COLOR = {"PASA": "#C6EFCE", "FALLA": "#FFC7CE", "PENDIENTE": "#FFEB9C", "INFO": "#FFFFFF"}
LOG = "log_rda_medications_20261105.txt"
DESTINO = {1258875: ("Cerrado", "EXITOSO"), 1258877: ("Cerrado", "EXITOSO"), 1258876: ("En progreso", "CON HALLAZGO")}
NOTA = {
    1258875: "Se publicó el recurso con intent=plan, status=draft, reportedBoolean=false y category 02 con sistema local de "
             "SaludWeb. El ms registra cada regla aplicada con su valor original (WARN optional) y deja el recurso listo para "
             "resolución de referencias, sin errores obligatorios ni envío a -failed. La homologación de category no genera "
             "línea propia en el log; se evidencia por la ausencia de error mandatory y la continuidad del flujo.",
    1258877: "Se publicó el recurso con priority=urgent y courseOfTherapyType=acute (elementos 0..0 en el perfil). El ms los "
             "registra con path y razón ('elemento prohibido (0..0); eliminado'), los elimina y continúa el procesamiento.",
    1258876: "<b>Hallazgo (pendiente de análisis con desarrollo, aún no se reporta bug):</b> el ms registra el error mandatory "
             "de category, marca el recurso como fallido y lo publica en rda-fhir-medication-routing-failed, pero <b>continúa "
             "al enriquecimiento</b>: 260 ms después extrae los datos de direccionamiento y consulta el Composition al Gobierno "
             "(respondió 400 TECH-001, por eso no avanzó al envío). El criterio indica enviar a fallidos 'sin proceder al "
             "enriquecimiento de referencias'. Causa probable en código (develop @ 4f438d5, ProcessMedicationRequestEventUseCaseImpl): "
             "<code>normalize(...).thenReturn(resource)</code> continúa el flujo aunque la normalización haya fallado.",
}


def comentario(ev, adjuntos):
    estado, veredicto = DESTINO[ev["tc"]]
    pub = ev["publicacion"]
    filas = "".join(
        f'<tr style="background:{COLOR.get(f[3], "#FFEB9C")}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
        f'<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>' for f in ev["resultado"])
    claves = ("Normalization", "normalized", "failed normalization", "Failed message", "addressing data extracted",
              "Consulting prescription", "Composition request failed", "ACK sent")
    log = "<br>".join(html.escape(l.split("[MEDICATIONS] ", 1)[-1][:260]) for l in ev["log_microservicio"]
                      if any(k in l for k in claves))
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (
        f"<div><b>Ejecución QA - TC {ev['tc']}</b>: {html.escape(ev['titulo'])} → <b>{veredicto}</b></div>"
        f"<div>Cambios en el recurso: {html.escape(ev['extra']['cambios'])} · identifier <code>{ev['extra']['identifier']}</code></div>"
        f"<div>messageId: <code>{pub['messageId']}</code> · Publicado: {pub['publicado_cot']} (hora Colombia) / {pub['publicado_utc']}</div><br>"
        '<table border="1" cellpadding="4" style="border-collapse:collapse">'
        '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
        f"{filas}</table><br>"
        "<div><b>Log rda-medications-ms (kubectl, namespace interoperabilidad):</b></div>"
        f'<div style="font-family:Consolas,monospace;font-size:11px">{log}</div><br>'
        f"<div><b>Notas:</b> {NOTA[ev['tc']]}</div>"
        "<div>Disparador: publicación directa en el tópico rda-fhir-medication-routing (método acordado con desarrollo). "
        "Reglas esperadas tomadas del código desplegado en QA (develop @ 4f438d5).</div>"
        f"<div>Evidencia adjunta: {links}</div>")


def main():
    carpeta = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc in DESTINO:
        ev = json.load(open(os.path.join(carpeta, f"TC_{tc}.json"), encoding="utf-8"))
        print(tc, ado.get_wi(tc)["fields"]["System.State"], "->", DESTINO[tc][0], [f[3] for f in ev["resultado"]])
        if not aplicar:
            continue
        adjuntos = []
        for ruta, nombre in ((os.path.join(carpeta, f"Evidencia_TC_{tc}.xlsx"), f"Evidencia_TC_{tc}_HT1242638.xlsx"),
                             (os.path.join(carpeta, LOG), f"Log_rda_medications_TC_{tc}_20261105.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(ev, adjuntos)), "| estado", ado.set_estado(tc, DESTINO[tc][0]))
    if aplicar:
        for w in ado.get_varios(list(DESTINO)):
            print(w["id"], w["fields"]["System.State"], sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")


if __name__ == "__main__":
    main()
