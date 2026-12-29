# -*- coding: utf-8 -*-
"""
fix_redaccion_gherkin.py — Reformatea 4 Casos de Prueba que la herramienta ALM
marco como 'no_cumple Redaccion'. El contenido (Precondiciones/Pasos/Resultado
Esperado) ya existia y es real; este script solo lo traduce al formato Gherkin
exigido por el estandar de Sura (Feature/Scenario/Given/When/Then), sin agregar
ni quitar ningun hecho. No toca los 2 items con Description vacio/placeholder
(1033242, 1042843) ni el campo de Evidencia — esos requieren contenido real
del equipo, no se pueden fabricar.

Uso:
    . .\\set_env.ps1
    py fix_redaccion_gherkin.py            # dry-run
    py fix_redaccion_gherkin.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()


def _h(patch=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {tok}"}
    h["Content-Type"] = "application/json-patch+json" if patch else "application/json"
    return h


def gherkin_html(feature, scenario, given, when, then):
    """Arma el bloque Gherkin en HTML simple (<pre>) para que Azure DevOps lo
    muestre con la indentacion exacta que exige el estandar."""
    lineas = [f"Feature: {feature}", "", f"Scenario: {scenario}"]
    for i, g in enumerate(given):
        kw = "Given" if i == 0 else "And"
        lineas.append(f"    {kw} {g}")
    for i, w in enumerate(when):
        kw = "When" if i == 0 else "And"
        lineas.append(f"    {kw} {w}")
    for i, t in enumerate(then):
        kw = "Then" if i == 0 else "And"
        lineas.append(f"    {kw} {t}")
    texto = "\n".join(lineas)
    return f"<pre>{texto}</pre>"


ITEMS = [
    dict(
        wid=1113370,
        feature="Armonización y envío del payload SIIFA para contratos modificados",
        scenario="Envío correcto de información armonizada a SIIFA",
        given=[
            "que existe un contrato modificado detectado en OHI",
            "la consulta a ARIBA devuelve datos válidos y consistentes",
            "SIIFA se encuentra disponible para la recepción del payload",
            "las reglas de armonización están configuradas correctamente",
        ],
        when=[
            "se desencola el evento de contrato modificado proveniente de OHI",
            "se ejecuta la consulta a ARIBA",
            "se genera el payload SIIFA con la información armonizada",
            "se envía el payload a SIIFA",
        ],
        then=[
            "el payload SIIFA contiene información consistente entre OHI y ARIBA",
            "los datos reflejan correctamente el contrato modificado",
            "SIIFA recibe y procesa el payload exitosamente, sin errores de validación ni rechazos",
            "se registra confirmación exitosa en los logs de integración",
        ],
    ),
    dict(
        wid=1113366,
        feature="Armonización del payload SIIFA para contratos modificados en OHI",
        scenario="Armonización del payload SIIFA al detectar contrato modificado en OHI",
        given=[
            "que existe un contrato previamente sincronizado entre ARIBA y OHI",
            "el contrato ha sido modificado en OHI",
            "la cola de eventos de OHI está disponible",
            "ARIBA está disponible para consulta",
            "el proceso de integración SIIFA está activo",
        ],
        when=[
            "se genera una modificación válida sobre el contrato en OHI",
            "se publica el evento de modificación en la cola para su desencolado",
            "se ejecuta el proceso de integración SIIFA",
        ],
        then=[
            "el sistema detecta correctamente que el contrato fue modificado en OHI",
            "se realiza la consulta a ARIBA para recuperar los datos actualizados del contrato",
            "el payload SIIFA se armoniza con la información obtenida desde ARIBA",
            "el payload se envía correctamente, sin inconsistencias ni errores",
        ],
    ),
    dict(
        wid=1113358,
        feature="Mapeo del par de información OHI en el payload de integración",
        scenario="Armonización correcta del par de información OHI en el payload",
        given=[
            "que existe un contrato modificado en ARIBA identificado correctamente",
            "se conoce el par de información requerido por OHI (tipo de contrato, estado, versión)",
            "el servicio de OHI está disponible para recibir el payload",
        ],
        when=[
            "se toma el contrato modificado en ARIBA",
            "se ejecuta el proceso de integración hacia OHI",
            "se inspecciona el payload generado antes de ser enviado",
        ],
        then=[
            "el payload contiene el par de información de OHI correctamente armonizado",
            "los valores enviados corresponden al contrato modificado y no a uno nuevo",
            "OHI procesa el payload sin errores de validación",
            "se registra confirmación exitosa del proceso en los logs",
        ],
    ),
    dict(
        wid=1033249,
        feature="Identificación de contratos modificados en ARIBA",
        scenario="Identificación correcta de contrato modificado en ARIBA",
        given=[
            "que existe un contrato previamente creado en ARIBA con una versión anterior registrada",
            "el sistema de integración está activo y disponible",
        ],
        when=[
            "se realiza una modificación válida al contrato existente en ARIBA (condiciones, fechas o valores)",
            "se guarda y confirma la modificación del contrato",
            "se ejecuta el proceso de integración hacia OHI",
        ],
        then=[
            "el sistema detecta correctamente que el contrato fue modificado",
            "en el payload enviado se identifica explícitamente que el contrato corresponde a una modificación",
            "no se genera un nuevo contrato, sino que se mantiene la referencia al contrato original",
            "el proceso finaliza sin errores",
        ],
    ),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Reformatear Redacción a Gherkin\n")

    for item in ITEMS:
        wid = item["wid"]
        nuevo_desc = gherkin_html(item["feature"], item["scenario"], item["given"], item["when"], item["then"])
        print("=" * 70)
        print(f"#{wid} — {item['scenario']}")
        print("-" * 70)
        print(nuevo_desc.replace("<pre>", "").replace("</pre>", ""))
        nota = ("Redacción normalizada a formato Gherkin (Feature/Scenario/Given/When/Then) "
                "según el estándar de Sura. Contenido preservado 1:1 desde Precondiciones/"
                "Pasos/Resultado Esperado — no se agregó ni quitó ningún hecho, solo se "
                "reestructuró el formato.")
        ops = [
            {"op": "replace", "path": "/fields/System.Description", "value": nuevo_desc},
            {"op": "add", "path": "/fields/System.History", "value": nota},
        ]
        if dry:
            print("  [dry-run] no se escribe")
            continue
        r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
        ok = r.status_code in (200, 201)
        print(f"  {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")


if __name__ == "__main__":
    main()
