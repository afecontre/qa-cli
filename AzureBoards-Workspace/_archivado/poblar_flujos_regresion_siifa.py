# -*- coding: utf-8 -*-
"""
poblar_flujos_regresion_siifa.py — Puebla las Features 'Flujos criticos' [1234617]
y 'Regresion SIIFA' [1234615] siguiendo el patron de referencia (Feature -> Tarea
-> Caso de prueba/Related) que el usuario compartio como ejemplo, SIN duplicar
contenido: las Tareas nuevas se enlazan (Related) al trabajo real que ya existe,
no lo copian.

  - [1234617] "Flujos criticos": se reactiva (estaba Cerrada) y se crea la Tarea
    "Flujo Crítico E2E SIIFA", Related al flujo que el equipo ya etiqueto como E2E
    (#1233098 + su Caso de prueba #1233754).
  - [1234615] "Regresion SIIFA": se crea la Tarea "[Regresión Sprint 2 Q3 2026]
    Regresión transversal SIIFA", Related a las 6 Historias de regresion por
    modulo que ya existen + al Plan de sprint [1234570].

Uso:
    . .\\set_env.ps1
    py poblar_flujos_regresion_siifa.py            # dry-run
    py poblar_flujos_regresion_siifa.py --apply    # aplica de verdad
"""
import argparse, os, base64, requests, json, io, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"
AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITER = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 2 Q3 2026"
pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()


def _h(patch=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {tok}"}
    h["Content-Type"] = "application/json-patch+json" if patch else "application/json"
    return h


def get_wi(wid, expand=True):
    q = "?%24expand=relations&" if expand else "?"
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}{q}api-version={API}", headers=_h(), timeout=15)
    return r.json() if r.status_code == 200 else None


def patch_wi(wid, ops, dry):
    if dry:
        print(f"    [dry-run] PATCH #{wid}: {json.dumps(ops, ensure_ascii=False)[:200]}")
        return True, ""
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    ok = r.status_code in (200, 201)
    return ok, ("" if ok else r.text[:300])


def create_tarea(titulo, descripcion, criterios, padre_id, relacionados, dry):
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITER},
        {"op": "add", "path": "/fields/System.Description", "value": descripcion},
        {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": criterios},
        {"op": "add", "path": "/fields/Custom.Tipodetarea", "value": "Tarea"},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/_apis/wit/workItems/{padre_id}",
        }},
    ]
    for rid in relacionados:
        ops.append({"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Related",
            "url": f"{BASE}/_apis/wit/workItems/{rid}",
        }})
    if dry:
        print(f"    [dry-run] CREATE Tarea '{titulo}' hijo de [{padre_id}], Related -> {relacionados}")
        return -1
    from urllib.parse import quote
    r = requests.post(f"{BASE}/_apis/wit/workitems/${quote('Tarea')}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        return r.json().get("id")
    print(f"    [ERROR] {r.text[:350]}")
    return None


def ya_existe_titulo(padre_id, titulo):
    wi = get_wi(padre_id)
    if not wi:
        return False
    hijos_ids = [int(r["url"].split("/")[-1]) for r in (wi.get("relations") or [])
                 if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    if not hijos_ids:
        return False
    r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in hijos_ids)}&api-version={API}", headers=_h(), timeout=15)
    return any(w["fields"].get("System.Title") == titulo for w in r.json().get("value", []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Poblar Flujos criticos + Regresion SIIFA\n")

    print("=" * 70)
    print("PASO 1 — Reactivar Feature 'Flujos criticos' [1234617]")
    print("=" * 70)
    wi = get_wi(1234617, expand=False)
    if wi and wi["fields"].get("System.State") == "Cerrado":
        ops = [
            {"op": "add", "path": "/fields/System.State", "value": "New"},
            {"op": "add", "path": "/fields/System.History", "value": (
                "Reabierta: se va a poblar siguiendo el patrón de referencia "
                "(Feature -> Tarea -> Related al flujo real), no como cascarón vacío.")},
        ]
        ok, err = patch_wi(1234617, ops, dry)
        print(f"    {'[OK]' if ok else '[ERROR] ' + err}")
    else:
        print("    ya está activa u omitida")

    print()
    print("=" * 70)
    print("PASO 2 — Tarea 'Flujo Crítico E2E SIIFA' en [1234617]")
    print("=" * 70)
    titulo1 = "Flujo Crítico E2E SIIFA"
    if ya_existe_titulo(1234617, titulo1):
        print(f"    '{titulo1}' ya existe — omitido")
    else:
        desc1 = ("<div><li><strong>Como:</strong> equipo de QA del proyecto SIIFA, </li>"
                  "<li><strong>Quiero:</strong> contar con un punto único de referencia al flujo crítico "
                  "end-to-end ya identificado y etiquetado como E2E (Historia #1233098 - Ciclo de "
                  "devolución de factura), </li>"
                  "<li><strong>Para:</strong> tener visibilidad transversal del flujo E2E de SIIFA desde "
                  "el Pilar de Estrategia de Pruebas, sin duplicar el escenario ni el Caso de prueba "
                  "ya existente en la Épica 'Flujos Críticos de Negocio SIIFA'.</li></div>")
        acc1 = ("<div><h4><strong>Escenario 1: Trazabilidad al flujo E2E real</strong></h4><ul>"
                 "<li><strong>Dado</strong> que existe el flujo crítico E2E #1233098 con su Caso de "
                 "prueba #1233754 ya definido bajo la Épica Flujos Críticos de Negocio SIIFA,</li>"
                 "<li><strong>Cuando</strong> se consulta esta Tarea desde el Pilar Estrategia de Pruebas,</li>"
                 "<li><strong>Entonces</strong> debe permitir navegar directamente al flujo E2E real mediante "
                 "el enlace Related, sin necesidad de recrear el escenario.</li></ul></div>")
        new_id = create_tarea(titulo1, desc1, acc1, 1234617, [1233098, 1233754], dry)
        print(f"    {'[dry-run OK]' if dry else f'[OK] ID #{new_id}' if new_id else '[ERROR]'}")

    print()
    print("=" * 70)
    print("PASO 3 — Tarea '[Regresión Sprint 2 Q3 2026] Regresión transversal SIIFA' en [1234615]")
    print("=" * 70)
    titulo2 = "[Regresión Sprint 2 Q3 2026] Regresión transversal SIIFA"
    if ya_existe_titulo(1234615, titulo2):
        print(f"    '{titulo2}' ya existe — omitido")
    else:
        modulos = [
            (1150491, "ARL MOD1"), (1233802, "ARL MOD2"), (1233812, "EPS MOD1"),
            (1233814, "EPS MOD2"), (1233806, "EPS MOD3"), (1233809, "EPS MOD4"),
        ]
        lista_html = "".join(f"<li>#{wid} — {nombre}</li>" for wid, nombre in modulos)
        desc2 = ("<div><li><strong>Como:</strong> equipo de QA del proyecto SIIFA, </li>"
                  "<li><strong>Quiero:</strong> consolidar en un solo punto de seguimiento las regresiones "
                  "por módulo ya planificadas para el Sprint 2 Q3 2026, </li>"
                  "<li><strong>Para:</strong> tener trazabilidad transversal del avance de regresión sin "
                  f"duplicar las Historias de regresión que ya existen por módulo: <ul>{lista_html}</ul></li></div>")
        acc2 = ("<div><h4><strong>Escenario 1: Consolidación sin duplicar</strong></h4><ul>"
                 f"<li><strong>Dado</strong> que existen las Historias de regresión por módulo listadas arriba,</li>"
                 "<li><strong>Cuando</strong> se revisa esta Tarea desde el Pilar Estrategia de Pruebas,</li>"
                 "<li><strong>Entonces</strong> debe mostrar el enlace Related a cada Historia como fuente "
                 "de verdad del estado real de la regresión del sprint.</li></ul></div>")
        relacionados = [wid for wid, _ in modulos] + [1234570]
        new_id = create_tarea(titulo2, desc2, acc2, 1234615, relacionados, dry)
        print(f"    {'[dry-run OK]' if dry else f'[OK] ID #{new_id}' if new_id else '[ERROR]'}")


if __name__ == "__main__":
    main()
