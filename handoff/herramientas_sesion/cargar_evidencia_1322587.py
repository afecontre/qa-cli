"""Adjunta evidencia + comentario a los TC de la HT 1322587 (Apigee – endpoints de Infinito) y ajusta su estado.
Uso: python cargar_evidencia_1322587.py <carpeta_ts>            (dry-run)
     python cargar_evidencia_1322587.py <carpeta_ts> --aplicar"""
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace\handoff\herramientas_sesion")
import cargar_evidencia_coupa as base  # noqa: E402  (reusa el armado del comentario HTML)
from qa_core import ADO, Config  # noqa: E402

HT = 1322587
AMB = ("<div>Ambiente: https://api.labsura.com/siifaintegrador/v1/facturas (labsura), header Business-Line 800088702, "
       "con credencial de consumo (el x-apikey no se registra en la evidencia).</div>")
PEND_5XX = ("El error de conectividad con Infinito (5xx/timeout) no se puede provocar desde el consumidor; "
            "se solicitará al equipo de desarrollo la traza de Apigee o la simulación del escenario.")
# tc: (estado destino, veredicto, nota)
PLAN = {
    1337829: ("Cerrado", "EXITOSO", "El endpoint /facturas/cargue retorna las fechas de cargue con su total de facturas, "
              "en orden descendente."),
    1337830: ("En progreso", "PARCIAL", "La consulta por fecha de cargue retorna las facturas con sus metadatos de paginación, "
              "respeta RegistrosPorPagina y el filtro TieneRadicado cambia el resultado. "
              "<b>Observación en análisis:</b> con NitAdquiriente=999 (inexistente) se siguen obteniendo facturas del adquiriente "
              "800088702; queda pendiente validar con el equipo de desarrollo el comportamiento esperado de este filtro."),
    1337831: ("Cerrado", "EXITOSO", "El cursor se propaga al backend: tres páginas encadenadas con proximoCursor, sin facturas "
              "repetidas y en orden descendente; con un cursor al final del rango retorna listado vacío y tieneProxima=false."),
    1337832: ("En progreso", "PARCIAL", "Autenticación (401 Authentication-001) y Business-Line (400 FORMAT-001) responden con el "
              "error estándar en ambos endpoints. Los parámetros inválidos responden 400. "
              "<b>Observación en análisis:</b> en los parámetros inválidos el error se clasifica como Tecnicos-001 "
              "'Hubo un error interno' con el detalle del validador, y con fechaCargue inválida llega en formato ProblemDetails "
              "(.NET) sin la estructura errors[]; queda pendiente validar con el equipo de desarrollo el formato esperado. " + PEND_5XX),
}


base.COLOR["EN ANÁLISIS"] = "#FFEB9C"
HT_NOMBRE = "(Apigee) HT - Endpoints nuevos consulta facturas infinito y fecha cargue"


CIERRE = {  # 2026-11-25: respuesta del equipo de desarrollo y re-prueba
    1337830: ("Cerrado", "EXITOSO", "La consulta por fecha de cargue retorna las facturas con sus metadatos de paginación, "
              "respeta RegistrosPorPagina y propaga los filtros al backend. Sobre NitAdquiriente: el equipo de desarrollo "
              "verificó que el resultado con un NIT inexistente es un comportamiento propio del servicio de Gobierno y que "
              "Apigee no valida el NIT; la evidencia del equipo de desarrollo está en el comentario anterior de este TC."),
    1337832: ("Cerrado", "EXITOSO", "Re-prueba del 2026-11-25 tras el ajuste del equipo de desarrollo en la estructura del "
              "error: los parámetros inválidos responden 400 con la estructura estándar errors[] y un mensaje de validación "
              "controlado, sin detalle interno. Autenticación (401 Authentication-001) y Business-Line (400 FORMAT-001) "
              "responden con el error estándar. El escenario de conectividad con Infinito (5xx/timeout) no es replicable "
              "desde el consumidor sin apoyo del equipo de desarrollo."),
}
if "--cierre" in sys.argv:
    PLAN = CIERRE


def comentario(ev, veredicto, nota, adjuntos):
    c = base.comentario(ev, veredicto, nota, adjuntos)
    viejo = c[c.index("<div>Ambiente:"):c.index("<div>Evidencia adjunta:")]
    return f"<div>HT {HT} – {HT_NOMBRE}</div>" + c.replace(viejo, AMB)


def main():
    ts = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    est = ado.get_wi(HT)["fields"]["System.State"]
    destino_ht = "En pruebas" if est == "Disponible pruebas" else est
    print(f"HT {HT} | {est} -> {destino_ht}" + ("" if destino_ht != est else " (sin cambio: QA solo mueve Disponible pruebas -> En pruebas)"))
    if aplicar and destino_ht != est:
        print("   estado", ado.set_estado(HT, destino_ht))
    carpeta = os.path.join(base.OUT, f"HT_{HT}", ts)
    for tc, (destino, veredicto, nota) in PLAN.items():
        ev = json.load(open(os.path.join(carpeta, f"TC_{tc}.json"), encoding="utf-8"))
        actual = ado.get_wi(tc)["fields"]["System.State"]
        print(f"TC {tc} | {actual} -> {destino} | {veredicto} | {[f[3] for f in ev['resultado']]}")
        if not aplicar:
            continue
        adjuntos = []
        for archivo, nombre in ((f"Evidencia_TC_{tc}.xlsx", f"Evidencia_TC_{tc}_HT{HT}.xlsx"),
                                (f"TC_{tc}.json", f"Llamadas_TC_{tc}_HT{HT}.json")):
            url = ado.subir_attachment(os.path.join(carpeta, archivo), nombre)
            ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
        print("   comentario", ado.comentar(tc, comentario(ev, veredicto, nota, adjuntos)))
        if actual == "New" and destino == "Cerrado":
            print("   estado intermedio", ado.set_estado(tc, "En progreso"))
        if actual != destino:
            print("   estado", ado.set_estado(tc, destino))
    if aplicar:
        for w in ado.get_varios([HT] + list(PLAN)):
            print(w["id"], w["fields"]["System.State"],
                  sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
    else:
        tc = 1337830
        ev = json.load(open(os.path.join(carpeta, f"TC_{tc}.json"), encoding="utf-8"))
        html_c = comentario(ev, PLAN[tc][1], PLAN[tc][2], [(f"Evidencia_TC_{tc}.xlsx", "<url>")])
        os.makedirs(os.path.join(carpeta, "_dryrun"), exist_ok=True)
        for t in PLAN:
            e = json.load(open(os.path.join(carpeta, f"TC_{t}.json"), encoding="utf-8"))
            with open(os.path.join(carpeta, "_dryrun", f"comentario_TC_{t}.html"), "w", encoding="utf-8") as f:
                f.write(comentario(e, PLAN[t][1], PLAN[t][2], [("adjuntos", "<url>")]))
        print(f"\n--- comentario ejemplo TC {tc} (largo {len(html_c)}) ---\n", html_c[:600], "...", html_c[-700:])
        print("\n[DRY-RUN] Nada escrito. Comentarios en", os.path.join(carpeta, "_dryrun"))


if __name__ == "__main__":
    main()
