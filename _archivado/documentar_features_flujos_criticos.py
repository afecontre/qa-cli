# -*- coding: utf-8 -*-
"""
documentar_features_flujos_criticos.py — El gate 'Critical Flows' (Validar
DocFlujosCriticos) exige que la Feature contenedora tenga Description real
documentando los flujos criticos, no solo tareas hijas con Tipo='Flujo
critico'. #1234617 ('[CF] Flujos criticos SIIFA') y #1234615 ('Regresion
SIIFA') tienen Description vacia pese a tener 27 y 7 tareas hijas reales
respectivamente. Este script arma un indice (titulo + link) a partir de esas
tareas ya existentes -- no fabrica contenido nuevo, solo lo agrega.

No toca #1235252 ('Riesgos') ni #1124850 ('2. Componente Integrador'):
aparecen como candidatos del gate solo porque una tarea hija tiene el campo
Tipo='Flujo critico' pese a no ser flujos de negocio reales (posible
mal-etiquetado, requiere criterio del equipo antes de tocarlos).

Uso:
    . .\\set_env.ps1
    py documentar_features_flujos_criticos.py            # dry-run
    py documentar_features_flujos_criticos.py --apply    # aplica de verdad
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
    if patch:
        h["Content-Type"] = "application/json-patch+json"
    return h


def get(wid, expand=False):
    q = "$expand=relations&" if expand else ""
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}?{q}api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None


def hijos_ids(wid):
    d = get(wid, expand=True)
    return [rel["url"].split("/")[-1] for rel in d.get("relations", []) if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]


def batch_fields(ids):
    url = f"{BASE}/_apis/wit/workitemsbatch?api-version={API}"
    body = {"ids": [int(i) for i in ids], "fields": ["System.Id", "System.Title", "System.State"]}
    r = requests.post(url, headers={**_h(), "Content-Type": "application/json"}, json=body, timeout=30)
    return {str(x["id"]): x["fields"] for x in r.json().get("value", [])}


ORG_URL = f"https://dev.azure.com/{ORG}/{PROJ}/_workitems/edit"

FEATURES = {
    1234617: {
        "titulo": "[CF] Flujos críticos SIIFA",
        "intro": "Índice de los Flujos críticos de negocio SIIFA cubiertos por esta Feature. Cada tarea contiene los Casos de prueba reales y su trazabilidad hacia el módulo del Pilar de Estrategia de pruebas.",
    },
    1234615: {
        "titulo": "Regresión SIIFA",
        "intro": "Índice de las Regresiones por módulo cubiertas por esta Feature. Cada tarea agrupa los Casos de prueba de regresión relacionados con su Flujo crítico de origen.",
    },
}


def construir_descripcion(feature_id, meta):
    ids = hijos_ids(feature_id)
    fields = batch_fields(ids)
    filas = []
    for i in sorted(ids, key=int):
        f = fields.get(i, {})
        titulo = f.get("System.Title", "?")
        filas.append(f"<li><a href=\"{ORG_URL}/{i}\">#{i}</a> — {titulo}</li>")
    html = f"<div><p>{meta['intro']}</p><ul>" + "".join(filas) + "</ul></div>"
    return html, len(ids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Documentar Features de Flujos Críticos/Regresión\n")

    for fid, meta in FEATURES.items():
        html, n = construir_descripcion(fid, meta)
        print("=" * 70)
        print(f"#{fid} — {meta['titulo']}  ({n} tareas indexadas)")
        print("-" * 70)
        print(html.replace("<li>", "\n  - ").replace("</li>", "").replace("<ul>", "").replace("</ul>", "").replace("<div>", "").replace("</div>", "").replace("<p>", "").replace("</p>", "\n"))
        if dry:
            print("  [dry-run] no se escribe")
            continue
        ops = [
            {"op": "add", "path": "/fields/System.Description", "value": html},
            {"op": "add", "path": "/fields/System.History", "value": f"Se documentó la Feature con el índice real de sus {n} tareas hijas, para cumplir el gate 'Critical Flows' que exige Description no vacía. No se agregó contenido nuevo, solo el listado de lo ya existente."},
        ]
        r = requests.patch(f"{BASE}/_apis/wit/workitems/{fid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
        ok = r.status_code in (200, 201)
        print(f"  {'[OK]' if ok else '[ERROR] ' + r.text[:250]}")


if __name__ == "__main__":
    main()
