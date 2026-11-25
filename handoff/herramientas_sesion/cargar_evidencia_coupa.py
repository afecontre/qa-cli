"""Adjunta evidencia + comentario a los TC de las HT COUPA (SIIFA) y ajusta su estado.
Uso: python cargar_evidencia_coupa.py <carpeta_ts>            (dry-run)
     python cargar_evidencia_coupa.py <carpeta_ts> --aplicar"""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

OUT = r"C:\Sura\AzureBoards-Workspace\output"
COLOR = {"PASA": "#C6EFCE", "FALLA": "#FFC7CE", "PENDIENTE": "#FFEB9C", "NO REPLICABLE": "#FFEB9C", "INFO": "#FFFFFF"}
HTS = [1312671, 1312672, 1312673]
PEND = ("Los escenarios marcados en amarillo no se pueden provocar desde el consumidor (token interno del proxy, caída o "
        "rechazo de COUPA); se solicitará al equipo de desarrollo la traza de Apigee o la simulación del escenario.")
# tc: (ht, estado destino, veredicto, nota)
PLAN = {
    1326914: (1312672, "Cerrado", "EXITOSO", "El proxy retorna el listado con la estructura de COUPA y los ids sirven para el detalle. "
              "<b>Observación:</b> COUPA pagina de a 50 registros; con offset=50 se obtiene la página siguiente, por lo que el "
              "consumidor debe recorrer las páginas."),
    1326915: (1312672, "En progreso", "FALLIDO", "Sin checkpoint y con formato inválido el proxy responde 400 sin consultar COUPA. "
              "<b>Falla:</b> con formato inválido el mensaje es 'Formato de fecha inválido' y no indica el formato esperado, como pide el criterio."),
    1326916: (1312672, "En progreso", "PARCIAL", "Rango sin contratos: 200 con listado vacío []. " + PEND),
    1326917: (1312673, "En progreso", "FALLIDO", "Detalle con filter=contract y distintos tipos de contrato: 200 con la estructura de COUPA. "
              "<b>Falla:</b> al agregar parámetros adicionales el proxy responde 400 TECH-001 y sin parámetros responde 401 AUTH-001; "
              "el criterio indica que debe reenviar los parámetros recibidos sin lista fija y funcionar sin filter."),
    1326918: (1312673, "En progreso", "FALLIDO", "contract_id con formato inválido: 400 con mensaje descriptivo. "
              "<b>Falla:</b> sin contract_id (se probó GET /contratos/detalles/?filter=contract) el proxy responde 404 FORMAT-002; "
              "el criterio indica 400. " + PEND),
    1326919: (1312673, "En progreso", "PARCIAL", "Contrato inexistente: 404 con mensaje. " + PEND),
    1326920: (1312671, "En progreso", "PARCIAL", "El proxy de autenticación entrega un token válido: los proxies de listado y detalle responden 200 desde COUPA. " + PEND),
    1326921: (1312671, "En progreso", "PENDIENTE", PEND),
    1326922: (1312671, "En progreso", "PENDIENTE", PEND),
}


def comentario(ev, veredicto, nota, adjuntos):
    filas = "".join(
        f'<tr style="background:{COLOR.get(f[3], "#FFFFFF")}"><td>{html.escape(str(f[0]))}</td><td>{html.escape(str(f[1]))}</td>'
        f'<td>{html.escape(str(f[2])[:260])}</td><td><b>{f[3]}</b></td></tr>' for f in ev["resultado"])
    llamadas = "<br>".join(f"{html.escape(x['hora_cot'])} · {x['metodo']} {html.escape(x['url'])} · x-apikey {html.escape(x['x_apikey'])} "
                           f"→ <b>HTTP {x['status']}</b> ({x['ms']} ms)" for x in ev["llamadas"]) or "Sin llamadas: escenario no ejecutable desde el consumidor."
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (f"<div><b>Ejecución QA - TC {ev['tc']}</b>: {html.escape(ev['titulo'])} → <b>{veredicto}</b></div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse">'
            '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
            f"{filas}</table><br>"
            f'<div><b>Llamadas:</b><br><span style="font-family:Consolas,monospace;font-size:11px">{llamadas}</span></div><br>'
            f"<div><b>Notas:</b> {nota}</div>"
            "<div>Ambiente: https://api.labsura.com/siifaintegrador/v1/contratos (labsura) con credencial de consumo "
            "(el x-apikey no se registra en la evidencia).</div>"
            f"<div>Evidencia adjunta: {links}</div>")


def main():
    ts = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for ht in HTS:
        est = ado.get_wi(ht)["fields"]["System.State"]
        destino = "En pruebas" if est == "Disponible pruebas" else est
        print(f"HT {ht} | {est} -> {destino}")
        if aplicar and destino != est:
            print("   estado", ado.set_estado(ht, destino))
    for tc, (ht, destino, veredicto, nota) in PLAN.items():
        base = os.path.join(OUT, f"HT_{ht}", ts)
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
        print("   comentario", ado.comentar(tc, comentario(ev, veredicto, nota, adjuntos)))
        if actual == "New" and destino == "Cerrado":
            print("   estado intermedio", ado.set_estado(tc, "En progreso"))
        print("   estado", ado.set_estado(tc, destino))
    if aplicar:
        for w in ado.get_varios(HTS + list(PLAN)):
            print(w["id"], w["fields"]["System.State"],
                  sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
    else:
        tc = 1326917
        ev = json.load(open(os.path.join(OUT, f"HT_{PLAN[tc][0]}", ts, f"TC_{tc}.json"), encoding="utf-8"))
        print(f"\n--- comentario ejemplo TC {tc} ---\n", comentario(ev, PLAN[tc][2], PLAN[tc][3], [(f"Evidencia_TC_{tc}.xlsx", "<url>")]))


if __name__ == "__main__":
    main()
