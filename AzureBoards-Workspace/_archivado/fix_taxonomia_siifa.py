# -*- coding: utf-8 -*-
"""
fix_taxonomia_siifa.py — Corrige la duplicidad detectada entre el arbol viejo
"Entregables transversales" [1096652] y el arbol vigente "Pilar Estrategia de
pruebas" [1225183], y homogeniza ARL MOD 1.

Diagnostico que motiva este script (ver conversacion / _archivado/_diag_*.py):

  - Existian DOS intentos paralelos de la capa transversal del lineamiento:
      viejo:  Epica [1096652] "Entregables transversales"
              -> Feature [1234568] "Planes de Prueba" -> Historia [1234570] "Sprint 1 - Q3 - 2026"
              -> Feature [1234569] "Regresiones" -> 6 Historias "Regresion - <FC> - Sprint 1 Q3 2026"
              -> Epica hija [1096655] "Flujos Criticos de Negocio" (vacia)
      vigente: Epica [1225183] "Pilar Estrategia de pruebas" (misma que agrupa ARL/EPS MOD1-4)
              -> Feature [1234616] "Plan de pruebas SIIFA" (vacia)
              -> Feature [1234615] "Regresion SIIFA" (solo tenia 1 item mal ubicado)
              -> Feature [1234617] "Flujos criticos" (vacia)
    Las 6 Historias de "Regresiones" [1234569] duplican 1:1 (por dominio FC) las
    Historias "Regresion <MODULO>" que ya existen dentro de cada Feature de modulo
    en el arbol vigente (evidencia: mismos FC de origen, ver mapeo FUENTES_REGRESION
    de qa_compliance.py vs LINKS_PILAR_FC de homogenizar_planes.py).

  - "Flujos Criticos de Negocio" existe 3 veces: la real con contenido es la Epica
    [1233090] "Flujos Criticos de Negocio SIIFA" (7 Features, ~90 Casos de prueba).
    [1096655] y [1234617] son cascarones vacios con nombre casi igual.

  - ARL MOD 1 [1225184] sigue con inconsistencias ya detectadas antes (ver
    _archivado/homogenizar_planes.py) y nunca corregidas: tipos Tarea en vez de
    Historia, un item mal ubicado, naming distinto al resto de modulos, y un
    Riesgo duplicado con sufijo "- Copy".

  - EPS MOD 1 [1229904] es el unico modulo al que le falta la Historia de
    "Gestion de Evidencias".

Todo lo que hace este script es ADITIVO/REVERSIBLE: re-parenta, renombra,
cierra (Cerrado, nunca elimina) y crea 1 Historia faltante. No borra nada.
Los cambios de WorkItemType (Tarea -> Historia) NO se pueden hacer por API
(Azure DevOps los bloquea) — se listan al final para hacerlos manualmente
en la UI con "Edit -> Change Type".

Uso:
    . .\\set_env.ps1
    py fix_taxonomia_siifa.py               # dry-run (no escribe nada)
    py fix_taxonomia_siifa.py --apply       # ejecuta los cambios de verdad
"""
import argparse, os, base64, requests, json, io, sys, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f:
    C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}/{PROJ}"
API = "7.1"

AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITER = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"
APM_FIELD = "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14"
APM_VAL = 1270.0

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
    return ok, ("" if ok else r.text[:250])


def create_wi(tipo, ops, dry):
    if dry:
        print(f"    [dry-run] CREATE {tipo}: {json.dumps(ops, ensure_ascii=False)[:200]}")
        return -1, ""
    from urllib.parse import quote
    r = requests.post(f"{BASE}/_apis/wit/workitems/${quote(tipo)}?api-version={API}", headers=_h(True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        return r.json().get("id"), ""
    return None, r.text[:300]


def rel_index(wi, rel_type, target_id):
    for i, r in enumerate(wi.get("relations") or []):
        if r.get("rel") == rel_type and str(target_id) == r["url"].split("/")[-1]:
            return i
    return None


def reparent(wid, nuevo_padre_id, dry, label=""):
    """Quita el padre actual (Hierarchy-Reverse) y agrega nuevo_padre_id."""
    wi = get_wi(wid)
    if not wi:
        print(f"    [ERROR] #{wid} no encontrado"); return False
    idx = None
    for i, r in enumerate(wi.get("relations") or []):
        if r.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            idx = i
            padre_actual = r["url"].split("/")[-1]
            break
    if idx is not None and padre_actual == str(nuevo_padre_id):
        print(f"    #{wid} {label} — ya es hijo de [{nuevo_padre_id}], omitido")
        return True

    print(f"    #{wid} {label} — mover de padre a [{nuevo_padre_id}]")
    if dry:
        print(f"      [dry-run] remove relations/{idx} + add hijo de {nuevo_padre_id}")
        return True

    if idx is not None:
        ok1, err1 = patch_wi(wid, [{"op": "remove", "path": f"/relations/{idx}"}], dry)
        if not ok1:
            print(f"      [ERROR quitando padre] {err1}"); return False
    ok2, err2 = patch_wi(wid, [{"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"{BASE}/_apis/wit/workItems/{nuevo_padre_id}",
    }}], dry)
    if not ok2:
        print(f"      [ERROR agregando padre] {err2}"); return False
    print(f"      [OK]")
    return True


def cerrar(wid, nota, dry, label=""):
    wi = get_wi(wid, expand=False)
    if not wi:
        print(f"    [ERROR] #{wid} no encontrado"); return False
    if wi["fields"].get("System.State") == "Cerrado":
        print(f"    #{wid} {label} — ya Cerrado, omitido")
        return True
    print(f"    #{wid} {label} — cerrar + nota")
    ops = [
        {"op": "add", "path": "/fields/System.State", "value": "Cerrado"},
        {"op": "add", "path": "/fields/System.History", "value": nota},
    ]
    ok, err = patch_wi(wid, ops, dry)
    print(f"      {'[OK]' if ok else '[ERROR] ' + err}")
    return ok


def marcar_duplicado(wid, nota, dry, label=""):
    """El tipo 'Historia' en este proceso no tiene ninguna transicion de estado
    utilizable (0 Historias en todo el proyecto salen de 'New' — el flujo
    'Cerrado' exige un campo 'Estado Resolucion' cuyos valores permitidos no
    estan expuestos por la API y el workflow bloquea cualquier transicion
    directa). En vez de forzar el estado, se marca visualmente como duplicado:
    prefijo en el titulo + tag 'duplicado' + comentario."""
    wi = get_wi(wid, expand=False)
    if not wi:
        print(f"    [ERROR] #{wid} no encontrado"); return False
    titulo_actual = wi["fields"].get("System.Title", "")
    if titulo_actual.startswith("[DUPLICADO]"):
        print(f"    #{wid} {label} — ya marcado como duplicado, omitido")
        return True
    tags_actuales = wi["fields"].get("System.Tags", "") or ""
    nuevos_tags = (tags_actuales + "; duplicado").strip("; ")
    print(f"    #{wid} {label} — marcar como duplicado (no se puede cerrar: Historia no tiene transición de estado usable)")
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": f"[DUPLICADO] {titulo_actual}"},
        {"op": "add", "path": "/fields/System.Tags", "value": nuevos_tags},
        {"op": "add", "path": "/fields/System.History", "value": nota},
    ]
    ok, err = patch_wi(wid, ops, dry)
    print(f"      {'[OK]' if ok else '[ERROR] ' + err}")
    return ok


def renombrar(wid, nuevo_titulo, nuevos_tags, dry, label=""):
    wi = get_wi(wid, expand=False)
    if not wi:
        print(f"    [ERROR] #{wid} no encontrado"); return False
    actual = wi["fields"].get("System.Title", "")
    if actual == nuevo_titulo:
        print(f"    #{wid} {label} — titulo ya correcto, omitido")
        return True
    print(f"    #{wid} {label} — renombrar:\n      de: {actual}\n      a : {nuevo_titulo}")
    ops = [
        {"op": "replace", "path": "/fields/System.Title", "value": nuevo_titulo},
        {"op": "replace", "path": "/fields/System.Tags", "value": nuevos_tags},
    ]
    ok, err = patch_wi(wid, ops, dry)
    print(f"      {'[OK]' if ok else '[ERROR] ' + err}")
    return ok


# ── Mapeo de las 6 Historias duplicadas de "Regresiones" -> equivalente por modulo ──
DUPLICADOS_REGRESION = [
    (1234609, "Ciclo de devolución de factura",              1233806, "Regresión EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a facturas)"),
    (1234610, "Descarga de facturas por NIT",                1150491, "Regresión ARL - MOD 1 - FASE 1 (Contratación)"),
    (1234611, "Reporte transversal de pagos",                1233809, "Regresión EPS + PRESTACIÓN - MOD 4 - FASE 1 (Seguimiento a Pagos)"),
    (1234612, "Procesamiento y radicación de facturas",      1233806, "Regresión EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a facturas)"),
    (1234613, "Envío y persistencia de contratos ARL",       1150491, "Regresión ARL - MOD 1 - FASE 1 (Contratación)"),
    (1234614, "Creación y persistencia de contratos EPS",    1233812, "Regresión EPS - MOD 1 - FASE 1 (Contratación)"),
]

_ACC_EVIDENCIAS = ("<div>Esta actividad del Pilar de Estrategia de Pruebas debe:<br><ol>"
                    "<li>Quedar completada y evidenciada antes del cierre del sprint. </li>"
                    "<li>Estar vinculada a las Historias de Usuario/Técnicas que impacta. </li>"
                    "<li>Contar con artefactos de salida verificables. </li></ol></div>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="Ejecuta los cambios de verdad (por defecto es dry-run)")
    args = ap.parse_args()
    dry = not args.apply

    if not pat:
        raise SystemExit("ERROR: ejecuta primero . .\\set_env.ps1")

    print(f"\n{'[DRY-RUN] ' if dry else '[APLICANDO CAMBIOS REALES] '}Fix taxonomía SIIFA - Excelencia técnica\n")

    print("=" * 70)
    print("PASO 1 — Mover el Plan de pruebas del sprint al arbol vigente")
    print("=" * 70)
    reparent(1234570, 1234616, dry, "Historia 'Sprint 1 - Q3 - 2026'")

    print()
    print("=" * 70)
    print("PASO 2 — Reubicar la Documentación Gherkin de ARL MOD1 en su Feature")
    print("=" * 70)
    reparent(1230318, 1225184, dry, "Tarea 'Documentación... Gherkin...'")

    print()
    print("=" * 70)
    print("PASO 3 — Marcar como duplicadas las 6 Historias de 'Regresiones' por módulo")
    print("=" * 70)
    for wid, nombre_corto, equiv_id, equiv_titulo in DUPLICADOS_REGRESION:
        nota = (f"Marcado como duplicado: esta obligación de regresión ya está cubierta por "
                f"la Historia #{equiv_id} '{equiv_titulo}' en el árbol vigente "
                f"'Pilar Estrategia de pruebas' [1225183]. No se elimina ni se fuerza el estado "
                f"(el tipo 'Historia' no tiene una transición de estado usable en este proceso).")
        marcar_duplicado(wid, nota, dry, f"Regresión - {nombre_corto[:40]}")

    print()
    print("=" * 70)
    print("PASO 4 — Cerrar contenedores del árbol viejo ya vacíos")
    print("=" * 70)
    cerrar(1234569, "Feature superada — contenido migrado/cerrado. Sucesora: Feature 'Regresión SIIFA' [1234615].", dry, "Feature 'Regresiones' (vieja)")
    cerrar(1234568, "Feature superada — su Historia hija se movió a 'Plan de pruebas SIIFA' [1234616].", dry, "Feature 'Planes de Prueba' (vieja)")
    cerrar(1096655, "Épica duplicada y vacía. El trabajo real de flujos críticos vive en la Épica 'Flujos Críticos de Negocio SIIFA' [1233090].", dry, "Épica 'Flujos Críticos de Negocio' (vieja, sin SIIFA)")
    cerrar(1234617, "Feature duplicada y vacía. El trabajo real de flujos críticos vive en la Épica 'Flujos Críticos de Negocio SIIFA' [1233090].", dry, "Feature 'Flujos criticos'")
    cerrar(1096652, "Épica superada por 'Pilar Estrategia de pruebas' [1225183], que es el árbol vigente donde vive el trabajo activo de ARL/EPS y la capa transversal (Plan/Regresión/Flujos críticos).", dry, "Épica 'Entregables transversales' (vieja)")

    print()
    print("=" * 70)
    print("PASO 5 — Cerrar Riesgo duplicado ('- Copy') en ARL MOD1")
    print("=" * 70)
    cerrar(1096609, "Duplicado del Riesgo #1096606 (ya cerrado). Se cierra este también para eliminar la duplicidad visible en el tablero.", dry, "Riesgo '... - Copy'")

    print()
    print("=" * 70)
    print("PASO 6 — Renombrar la regresión genérica de ARL MOD1 al patrón estándar")
    print("=" * 70)
    renombrar(1150491, "Regresión ARL - MOD 1 - FASE 1 (Contratación)",
               "ARL; Contratacion; MOD1; pilar-estrategia; Regresion", dry, "Historia 'Regresion'")

    print()
    print("=" * 70)
    print("PASO 7 — Crear Historia faltante: Evidencias EPS MOD1")
    print("=" * 70)
    titulo = "Gestión, Duplicación y Carga de Evidencias de Prueba - EPS - MOD 1 - FASE 1 (Contratación)"
    # Verificar que no exista ya (idempotencia)
    ya_existe = False
    wi_padre = get_wi(1229904)
    if wi_padre:
        hijos_ids = [int(r["url"].split("/")[-1]) for r in (wi_padre.get("relations") or [])
                     if r.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
        if hijos_ids:
            r = requests.get(f"{BASE}/_apis/wit/workitems?ids={','.join(str(i) for i in hijos_ids)}&api-version={API}", headers=_h(), timeout=15)
            for w in r.json().get("value", []):
                if w["fields"].get("System.Title") == titulo:
                    ya_existe = True
    if ya_existe:
        print(f"    '{titulo[:60]}' ya existe — omitido")
    else:
        desc = ("<p>Gestionar las evidencias de ejecución de los Casos de prueba del módulo "
                "EPS - MOD 1 (Contratación). Incluye: captura de screenshots o logs, carga en el "
                "repositorio de evidencias del proyecto, y vinculación a los TCs en ADO. </p>"
                "<p><b>Scope:</b> Evidencias de la ejecución del sprint actual. </p>")
        ops = [
            {"op": "add", "path": "/fields/System.Title", "value": titulo},
            {"op": "add", "path": "/fields/System.AreaPath", "value": AREA},
            {"op": "add", "path": "/fields/System.IterationPath", "value": ITER},
            {"op": "add", "path": "/fields/System.Description", "value": desc},
            {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": _ACC_EVIDENCIAS},
            {"op": "add", "path": "/fields/System.Tags", "value": "EPS; evidencias; Contratacion; MOD1; pilar-estrategia"},
            {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Historia"},
            {"op": "add", "path": "/fields/Custom.Lahistoriacorrespondeauncumplimientoregulatorio", "value": "No"},
            {"op": "add", "path": "/fields/Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3", "value": "No"},
            {"op": "add", "path": "/fields/Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1", "value": "No"},
            {"op": "add", "path": f"/fields/{APM_FIELD}", "value": APM_VAL},
            {"op": "add", "path": "/relations/-", "value": {
                "rel": "System.LinkTypes.Hierarchy-Reverse",
                "url": f"{BASE}/_apis/wit/workItems/1229904",
            }},
        ]
        new_id, err = create_wi("Historia", ops, dry)
        if new_id:
            print(f"    {'[dry-run OK]' if dry else f'[OK] ID #{new_id}'}")
        else:
            print(f"    [ERROR] {err}")

    print()
    print("=" * 70)
    print("PENDIENTE — Requiere acción manual en la UI de Azure DevOps")
    print("(cambio de WorkItemType, la API de ADO no lo permite)")
    print("=" * 70)
    print("""
  Cambiar de Tarea a Historia (Edit -> Change Type) para igualar el patrón
  del resto de módulos:
    [1228529] Estructuración y Ajuste de Taxonomía del Tablero (ARL MOD1)
    [1230547] Gestión, Duplicación y Carga de Evidencias... (ARL MOD1)
    [1229892] Estructuración y Ajuste de Taxonomía del Tablero (ARL MOD2)

  Revisar si conviene replicar a los demás módulos (o dejarlas específicas
  de ARL MOD1, decisión de negocio, no de nomenclatura):
    [1230603] Adecuación del Arquetipo de Código Screenplay...
    [1230611] Desarrollo de Pruebas Automatizadas en Repositorios _PA...
""")


if __name__ == "__main__":
    main()
