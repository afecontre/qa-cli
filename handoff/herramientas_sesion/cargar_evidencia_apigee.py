"""Adjunta evidencia + comentario a los TC ejecutados de las HT Apigee (RDA) y ajusta su estado.
Uso: python cargar_evidencia_apigee.py            (dry-run)
     python cargar_evidencia_apigee.py --aplicar"""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

OUT = r"C:\Sura\AzureBoards-Workspace\output"
CARPETA = {1242683: "20261110_111438", 1242682: "20261110_111442", 1242681: "20261110_112358", 1242680: "20261110_113132"}
COLOR = {"PASA": "#C6EFCE", "FALLA": "#FFC7CE", "PENDIENTE": "#FFEB9C", "INFO": "#FFFFFF"}
PEND_5XX = ("Escenario 4xx validado con éxito. <b>Pendiente el escenario 5xx</b>: no es posible provocarlo desde QA; "
            "se solicitó a desarrollo (José Daniel Bernal) simularlo cambiando temporalmente el target del proxy o "
            "aportar la traza de Apigee.")
BUNDLE = ("<b>Pendiente de validar con desarrollo:</b> el proxy responde 201, pero en Healthcare API (store "
          "RDAMedicamentos-R4) el contenido queda persistido como un recurso <b>Bundle</b> (type=collection, id del "
          "Bundle en la evidencia) y no como MedicationRequest; por eso no se crea el MedicationRequestAddressing en el "
          "store ni llega evento al microservicio. Se consulta con José Daniel Bernal si el Bundle debe ser de tipo "
          "transaction o si el proxy debe extraer el MedicationRequest.")
# tc: (ht, estado destino, veredicto, nota)
PLAN = {
    1258981: (1242683, "Cerrado", "EXITOSO", "Probado con dos Composition reales (283d9755… y 35761e99…): ambos retornan Bundle con el Composition y sus recursos asociados."),
    1258983: (1242683, "Cerrado", "EXITOSO", "Sin x-apikey y con x-apikey inválido el proxy responde 401 Authentication-001 sin exponer datos clínicos."),
    1258982: (1242683, "En progreso", "PARCIAL", "Id de Composition inexistente: el proxy retransmite 404 con OperationOutcome del Ministerio. " + PEND_5XX),
    1258978: (1242682, "Cerrado", "EXITOSO", "Consulta por EAPB EPS010 retorna Bundle searchset (30 Compositions) y la consulta por la paciente CC 1037600201 retorna su RDA 35761e99…."),
    1258979: (1242682, "Cerrado", "EXITOSO", "Sin x-apikey y con x-apikey inválido el proxy responde 401 sin exponer datos clínicos."),
    1258980: (1242682, "En progreso", "PARCIAL", "Fechas inválidas y Parameters vacío: el proxy retransmite 400 con OperationOutcome. " + PEND_5XX),
    1258975: (1242681, "Cerrado", "EXITOSO", "El Ministerio registra el direccionamiento desacoplado y el proxy retransmite el recurso con el id asignado. "
              "<b>Observación:</b> el proxy responde HTTP 201 (Created); el criterio indica 200 OK."),
    1258977: (1242681, "Cerrado", "EXITOSO", "Sin x-apikey y con x-apikey inválido el proxy responde 401."),
    1258976: (1242681, "En progreso", "PARCIAL", "Direccionamiento con errores de negocio: 400 con OperationOutcome; reenvío del mismo direccionamiento: 409 "
              "(el Ministerio detecta duplicado por medicamento, paciente, farmacia, EAPB, authoredOn y validityPeriod.end). " + PEND_5XX),
    1258973: (1242680, "Cerrado", "EXITOSO", "Recurso con perfil mal escrito, status inválido y sin subject: el proxy responde 400 con OperationOutcome; "
              "no se persiste en Healthcare API ni se genera evento."),
    1258972: (1242680, "En progreso", "PENDIENTE", BUNDLE),
    1258974: (1242680, "En progreso", "PENDIENTE", "Los códigos ministeriales inexistentes (IUM, reasonCode 999, NIT 000000000) son aceptados (201), "
              "como indica el criterio. " + BUNDLE),
    1313863: (1242680, "En progreso", "PENDIENTE", "El recurso sin referencias gubernamentales (solo identifier) es aceptado (201). " + BUNDLE),
}


def comentario(ev, veredicto, nota, adjuntos):
    filas = "".join(
        f'<tr style="background:{COLOR.get(f[3], "#FFFFFF")}"><td>{html.escape(str(f[0]))}</td><td>{html.escape(str(f[1]))}</td>'
        f'<td>{html.escape(str(f[2])[:200])}</td><td><b>{f[3]}</b></td></tr>' for f in ev["resultado"])
    llamadas = "<br>".join(f"{html.escape(x['hora_cot'])} · {x['metodo']} {html.escape(x['url'])} · x-apikey {html.escape(x['x_apikey'])} "
                           f"→ <b>HTTP {x['status']}</b> ({x['ms']} ms)" for x in ev["llamadas"])
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (f"<div><b>Ejecución QA - TC {ev['tc']}</b>: {html.escape(ev['titulo'])} → <b>{veredicto}</b></div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse">'
            '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
            f"{filas}</table><br>"
            f'<div><b>Llamadas:</b><br><span style="font-family:Consolas,monospace;font-size:11px">{llamadas}</span></div><br>'
            f"<div><b>Notas:</b> {nota}</div>"
            "<div>Ambiente QA: https://api.labsura.com/interoperability/v1 con credenciales de consumo entregadas por desarrollo "
            "(el x-apikey no se registra en la evidencia).</div>"
            f"<div>Evidencia adjunta: {links}</div>")


EXCLUIR = {1258972, 1258974, 1313863}  # en análisis con desarrollo (Bundle), se cargan después


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc, (ht, destino, veredicto, nota) in ((k, x) for k, x in PLAN.items() if k not in EXCLUIR):
        base = os.path.join(OUT, f"HT_{ht}", CARPETA[ht])
        ev = json.load(open(os.path.join(base, f"TC_{tc}.json"), encoding="utf-8"))
        actual = ado.get_wi(tc)["fields"]["System.State"]
        print(f"HT {ht} · TC {tc} | {actual} -> {destino} | {veredicto} | {[f[3] for f in ev['resultado']]}")
        if not aplicar:
            continue
        adjuntos = []
        for archivo, nombre in ((f"Evidencia_TC_{tc}.xlsx", f"Evidencia_TC_{tc}_HT{ht}.xlsx"),
                                (f"TC_{tc}.json", f"Llamadas_TC_{tc}_HT{ht}.json")):
            url = ado.subir_attachment(os.path.join(base, archivo), nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(ev, veredicto, nota, adjuntos)), "| estado", ado.set_estado(tc, destino))
    if aplicar:
        for w in ado.get_varios([k for k in PLAN if k not in EXCLUIR]):
            print(w["id"], w["fields"]["System.State"],
                  sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
    else:
        tc = 1258975
        ht = PLAN[tc][0]
        ev = json.load(open(os.path.join(OUT, f"HT_{ht}", CARPETA[ht], f"TC_{tc}.json"), encoding="utf-8"))
        print("\n--- comentario ejemplo TC 1258975 ---\n", comentario(ev, PLAN[tc][2], PLAN[tc][3], [("Evidencia_TC_1258975_HT1242681.xlsx", "<url>")])[:1800])


if __name__ == "__main__":
    main()

