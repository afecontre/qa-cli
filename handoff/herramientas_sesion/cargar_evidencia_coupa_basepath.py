"""Re-ejecución de los TC de los proxies COUPA (Feature 1312396 APIGEE, HT 1312671/72/73) con el basePath nuevo
/coupa/v1/contratos, informado el 2026-12-17 por el cambio al estándar de Apigee (el anterior /siifaintegrador/v1/contratos da 404).
Adjunta Excel + JSON de la corrida y deja un comentario HTML por TC. No cambia estados.
El TC 1326915 queda fuera por defecto: sin checkpoint, la ruta nueva responde 200 desde COUPA (antes 400 de Apigee); lo analiza Andrés.
Uso: python cargar_evidencia_coupa_basepath.py <carpeta_ts>                    (dry-run)
     python cargar_evidencia_coupa_basepath.py <carpeta_ts> --aplicar [--incluir-1326915]"""
import html
import json
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
sys.stdout.reconfigure(encoding="utf-8")
from qa_core import ADO, Config  # noqa: E402

OUT = r"C:\Sura\AzureBoards-Workspace\output"
COLOR = {"PASA": "#C6EFCE", "FALLA": "#FFC7CE", "PENDIENTE": "#FFEB9C", "NO REPLICABLE": "#FFEB9C", "INFO": "#FFFFFF"}
NUEVO, VIEJO = "https://api.labsura.com/coupa/v1/contratos", "https://api.labsura.com/siifaintegrador/v1/contratos"
FIRMA = "<div>— Andrés Contreras, QA</div>"
IGUAL = "Mismo resultado que la ejecución del 2026-11-23 con el basePath anterior."
# tc: (ht, nota)
PLAN = {
    1326914: (1312672, IGUAL),
    1326915: (1312672, "PENDIENTE DE ANÁLISIS QA"),
    1326916: (1312672, IGUAL + " Los escenarios en amarillo siguen pendientes de la traza de Apigee o de la simulación del equipo de desarrollo."),
    1326917: (1312673, "Cambio frente al 2026-11-23: sin ningún parámetro el detalle ahora responde 200 (antes 401), como pide el criterio. "
                       "Con parámetros adicionales sigue respondiendo 400 por la validación del Swagger del proxy, como se acordó en el cierre anterior."),
    1326918: (1312673, IGUAL + " Sin contract_id sigue respondiendo 404, por la validación del Swagger del proxy, como se acordó en el cierre anterior."),
    1326919: (1312673, IGUAL + " Los escenarios en amarillo siguen pendientes de la traza de Apigee o de la simulación del equipo de desarrollo."),
    1326920: (1312671, IGUAL + " Los escenarios en amarillo siguen pendientes de la traza de Apigee o de la simulación del equipo de desarrollo."),
    1326921: (1312671, IGUAL + " Sin llamadas: el escenario no se puede provocar desde el consumidor."),
    1326922: (1312671, IGUAL + " Sin llamadas: el escenario no se puede provocar desde el consumidor."),
}


def comentario(ev, nota, adjuntos):
    filas = "".join(
        f'<tr style="background:{COLOR.get(f[3], "#FFFFFF")}"><td>{html.escape(str(f[0]))}</td><td>{html.escape(str(f[1]))}</td>'
        f'<td>{html.escape(str(f[2])[:260])}</td><td><b>{f[3]}</b></td></tr>' for f in ev["resultado"])
    llamadas = "<br>".join(f"{html.escape(x['hora_cot'])} · {x['metodo']} {html.escape(x['url'])} · x-apikey {html.escape(x['x_apikey'])} "
                           f"→ <b>HTTP {x['status']}</b> ({x['ms']} ms)" for x in ev["llamadas"]) or "Sin llamadas: escenario no ejecutable desde el consumidor."
    links = " · ".join(f'<a href="{u}">{n}</a>' for n, u in adjuntos)
    return (f"<div><b>Re-ejecución QA por cambio de basePath – TC {ev['tc']}</b>: {html.escape(ev['titulo'])}</div>"
            f"<div>Por el ajuste de los proxies al estándar de Apigee, el basePath de COUPA cambió de <code>{VIEJO}</code> "
            f"a <code>{NUEVO}</code>. La ruta anterior ya responde 404. Se repite la ejecución con la ruta nueva (labsura, 2026-12-17).</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse">'
            '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido</th><th>Resultado</th></tr>'
            f"{filas}</table><br>"
            f'<div><b>Llamadas:</b><br><span style="font-family:Consolas,monospace;font-size:11px">{llamadas}</span></div><br>'
            f"<div><b>Notas:</b> {nota}</div>"
            "<div>El x-apikey no se registra en la evidencia; los datos personales del contract-owner van enmascarados.</div>"
            f"<div>Evidencia adjunta: {links}</div><br>{FIRMA}")


def main():
    ts = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    tcs = [t for t in PLAN if t != 1326915 or "--incluir-1326915" in sys.argv]
    ado = ADO(Config())
    print("MODO:", "APLICAR" if aplicar else "DRY-RUN", "| TC:", tcs, "\n")
    for tc in tcs:
        ht, nota = PLAN[tc]
        base = os.path.join(OUT, f"HT_{ht}", ts)
        ev = json.load(open(os.path.join(base, f"TC_{tc}.json"), encoding="utf-8"))
        assert all(NUEVO in c["url"] for c in ev["llamadas"]), f"TC {tc}: hay llamadas fuera del basePath nuevo"
        estado = ado.get_wi(tc)["fields"]["System.State"]
        print(f"HT {ht} · TC {tc} {ev['titulo'][:70]} [{estado}, sin cambio] | {[f[3] for f in ev['resultado']]}")
        print(f"   notas: {nota[:140]}")
        if not aplicar:
            continue
        adjuntos = []
        for archivo, nombre in ((f"Evidencia_TC_{tc}.xlsx", f"Evidencia_TC_{tc}_HT{ht}_basePath_coupa_20261217.xlsx"),
                                (f"TC_{tc}.json", f"Llamadas_TC_{tc}_HT{ht}_basePath_coupa_20261217.json")):
            url = ado.subir_attachment(os.path.join(base, archivo), nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            adjuntos.append((nombre, url))
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
        print("   comentario", "OK" if ado.comentar(tc, comentario(ev, nota, adjuntos)) else "ERROR")
    if aplicar:
        print("\nVERIFICACIÓN")
        for w in ado.get_varios(tcs, relations=True):
            n = [r["attributes"].get("name") for r in w.get("relations", []) if r["rel"] == "AttachedFile"]
            print(f"   TC {w['id']}: {w['fields']['System.State']} | {len(n)} adjuntos | basePath nuevo={sum('basePath_coupa' in x for x in n)}")


if __name__ == "__main__":
    main()
