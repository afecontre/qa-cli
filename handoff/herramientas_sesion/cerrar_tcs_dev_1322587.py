"""Cierra los TC 1338117 y 1338118 de la HT 1322587 (creados en paralelo por el equipo de desarrollo, duplican el alcance
de los TC de QA 1337829-1337832) adjuntando la evidencia de QA y un comentario que remite a los TC de QA.
Uso: python cerrar_tcs_dev_1322587.py <carpeta_ts>            (dry-run)
     python cerrar_tcs_dev_1322587.py <carpeta_ts> --aplicar"""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HT = 1322587
HT_NOMBRE = "(Apigee) HT - Endpoints nuevos consulta facturas infinito y fecha cargue"
OUT = r"C:\Sura\AzureBoards-Workspace\output"
PLAN = {
    1338117: [1337829, 1337830, 1337831],
    1338118: [1337832],
}
NOTA = {
    1338117: ("Los escenarios 1, 2 y 3 del criterio (fechas de cargue, facturas por fecha de cargue y manejo de cursor) "
              "funcionan a través de Apigee. La observación sobre el filtro NitAdquiriente queda en análisis con el equipo "
              "de desarrollo y se le hace seguimiento en el TC 1337830."),
    1338118: ("Los errores de autenticación (401 Authentication-001) y de Business-Line (400 FORMAT-001) responden con el "
              "error estándar, y los parámetros inválidos responden 400. La observación sobre el formato del error en los "
              "parámetros inválidos y el escenario de conectividad (no replicable desde QA) quedan en análisis con el equipo "
              "de desarrollo y se les hace seguimiento en el TC 1337832."),
}
COLOR = {"PASA": "#C6EFCE", "EN ANÁLISIS": "#FFEB9C", "PENDIENTE": "#FFEB9C", "NO REPLICABLE": "#FFEB9C", "FALLA": "#FFC7CE"}


def resumen(ev):
    cuenta = {}
    for f in ev["resultado"]:
        cuenta[f[3]] = cuenta.get(f[3], 0) + 1
    return cuenta


def comentario(tc, evs, adjuntos):
    filas = ""
    for ev in evs:
        c = resumen(ev)
        peor = next((k for k in ("FALLA", "EN ANÁLISIS", "PENDIENTE", "NO REPLICABLE") if k in c), "PASA")
        filas += (f'<tr style="background:{COLOR[peor]}"><td>TC {ev["tc"]} – {html.escape(ev["titulo"])}</td>'
                  f'<td>{", ".join(f"{v} {k}" for k, v in c.items())}</td></tr>')
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (f"<div>HT {HT} – {HT_NOMBRE}</div>"
            f"<div><b>Ejecución QA - TC {tc}</b> → <b>Cerrado</b></div><br>"
            "<div>Este caso cubre el mismo alcance que los TC de QA listados abajo, ejecutados el 2026-11-24 contra "
            "https://api.labsura.com/siifaintegrador/v1/facturas y /facturas/cargue (labsura). Se adjunta su evidencia "
            "(el x-apikey no se registra en la evidencia).</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse">'
            '<tr style="background:#1F4E78;color:#FFFFFF"><th>TC de QA</th><th>Validaciones</th></tr>'
            f"{filas}</table><br>"
            f"<div><b>Notas:</b> {NOTA[tc]}</div>"
            f"<div>Evidencia adjunta: {links}</div>")


def main():
    ts = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    carpeta = os.path.join(OUT, f"HT_{HT}", ts)
    for tc, fuentes in PLAN.items():
        actual = ado.get_wi(tc)["fields"]["System.State"]
        evs = [json.load(open(os.path.join(carpeta, f"TC_{f}.json"), encoding="utf-8")) for f in fuentes]
        for ev in evs:  # el nombre oficial es el de ADO
            ev["titulo"] = ado.get_wi(ev["tc"])["fields"]["System.Title"]
        archivos = [(os.path.join(carpeta, a), n) for f in fuentes for a, n in (
            (f"Evidencia_TC_{f}.xlsx", f"Evidencia_TC_{f}_HT{HT}.xlsx"), (f"TC_{f}.json", f"Llamadas_TC_{f}_HT{HT}.json"))]
        print(f"TC {tc} | {actual} -> Cerrado | adjuntos: {[n for _, n in archivos]}")
        if not aplicar:
            print("   comentario:", comentario(tc, evs, [(n, "<url>") for _, n in archivos]), "\n")
            continue
        adjuntos = []
        for ruta, nombre in archivos:
            url = ado.subir_attachment(ruta, nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(tc, evs, adjuntos)))
        if actual == "New":
            print("   estado intermedio", ado.set_estado(tc, "En progreso"))
        print("   estado", ado.set_estado(tc, "Cerrado"))
    if aplicar:
        for w in ado.get_varios(list(PLAN)):
            print(w["id"], w["fields"]["System.State"],
                  sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
    else:
        print("[DRY-RUN] Nada escrito. Use --aplicar.")


if __name__ == "__main__":
    main()
