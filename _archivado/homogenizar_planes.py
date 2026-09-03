# -*- coding: utf-8 -*-
"""
homogenizar_planes.py - Deja el Pilar Estrategia coherente y ligado a Flujos Criticos.

Acciones:
  1. Agrega vinculos "Related Work" entre cada Feature de Pilar Estrategia y su(s)
     Feature(s) de Flujos Criticos correspondientes.
  2. Crea las Historias faltantes en EPS MOD 2 y EPS MOD 4.
  3. Reporta (sin tocar) la inconsistencia de ARL MOD 1 (Tareas vs Historias).

Uso:
    . .\\set_env.ps1          <- cargar PAT primero
    py homogenizar_planes.py [--dry-run]
"""

import argparse
import os
import sys

from qa_core import ADO, Config

# ---------------------------------------------------------------------------
# Mapeo: Feature de Pilar Estrategia → Features de Flujos Criticos relacionadas
# ---------------------------------------------------------------------------
LINKS_PILAR_FC = {
    1225184: [1233699],           # ARL MOD1 Contratacion  → FC Contratos ARL
    1229893: [1233092],           # ARL MOD2 FEV/RIPS      → FC Descarga FEV/RIPS
    1229904: [1233700],           # EPS MOD1 Contratacion  → FC Contratos EPS
    1229913: [1233092],           # EPS MOD2 FEV/RIPS      → FC Descarga FEV/RIPS
    1229897: [1233091, 1233697],  # EPS MOD3 Seg.Facturas  → FC Cargue/glosas + Radicacion
    1229900: [1233357],           # EPS MOD4 Seg.Pagos     → FC Pagos
}

_ACC = ("<div>Esta actividad del Pilar de Estrategia de Pruebas debe:<br><ol>"
        "<li>Quedar completada y evidenciada antes del cierre del sprint. </li>"
        "<li>Estar vinculada a las Historias de Usuario/Técnicas que impacta. </li>"
        "<li>Contar con artefactos de salida verificables. </li> </ol> </div>")

_AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
_ITER = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"

# ---------------------------------------------------------------------------
# Historias que faltan (padre_id, titulo, descripcion_html)
# EPS MOD2 y EPS MOD4 no tienen Estructuracion Taxonomia ni Gestion Evidencias
# ---------------------------------------------------------------------------
FALTAN = [
    (
        1229913,
        "Estructuración y Ajuste de Taxonomía del Tablero - EPS MOD 2 - FASE 1 (FEV/RIPS)",
        ("<p>Definir y actualizar la taxonomía del tablero de seguimiento QA para el módulo "
         "EPS - MOD 2 (FEV/RIPS). Clasificar los TCs existentes por: Nivel de prueba, "
         "Tipo de ejecución, y Fase del ciclo de vida. </p>"
         "<p><b>Entregable:</b> Todos los TCs clasificados correctamente en ADO. </p>"),
    ),
    (
        1229913,
        "Gestión, Duplicación y Carga de Evidencias de Prueba - EPS MOD 2 - FASE 1 (FEV/RIPS)",
        ("<p>Gestionar las evidencias de ejecución de los Casos de prueba del módulo "
         "EPS - MOD 2 (FEV/RIPS). Incluye: captura de screenshots o logs, carga en el "
         "repositorio de evidencias del proyecto, y vinculación a los TCs en ADO. </p>"
         "<p><b>Scope:</b> Evidencias de la ejecución del sprint actual. </p>"),
    ),
    (
        1229900,
        "Estructuración y Ajuste de Taxonomía del Tablero - EPS MOD 4 - FASE 1 (Seguimiento a Pagos)",
        ("<p>Definir y actualizar la taxonomía del tablero de seguimiento QA para el módulo "
         "EPS - MOD 4 (Seguimiento a Pagos). Clasificar los TCs existentes por: Nivel de prueba, "
         "Tipo de ejecución, y Fase del ciclo de vida. </p>"
         "<p><b>Entregable:</b> Todos los TCs clasificados correctamente en ADO. </p>"),
    ),
    (
        1229900,
        "Gestión, Duplicación y Carga de Evidencias de Prueba - EPS MOD 4 - FASE 1 (Seguimiento a Pagos)",
        ("<p>Gestionar las evidencias de ejecución de los Casos de prueba del módulo "
         "EPS - MOD 4 (Seguimiento a Pagos). Incluye: captura de screenshots o logs, carga en el "
         "repositorio de evidencias del proyecto, y vinculación a los TCs en ADO. </p>"
         "<p><b>Scope:</b> Evidencias de la ejecución del sprint actual. </p>"),
    ),
]

# ARL MOD 1 tiene estas actividades como Tarea (deberian ser Historia).
# No las duplicamos — solo se reporta para decision manual.
ARL_MOD1_INCONSISTENCIAS = [
    (1230318, "Tarea", "Documentación de Flujos Críticos de Negocio en Sintaxis Gherkin"),
    (1230611, "Tarea", "Desarrollo de Pruebas Automatizadas en Repositorios"),
    (1230547, "Tarea", "Gestión, Duplicación y Carga de Evidencias de Historias"),
    (1228529, "Tarea", "Estructuración y Ajuste de Taxonomía del Tablero"),
    (1230443, "Tarea", "Generación, Trazabilidad y Diligenciamiento de Planes de Prueba"),
    (1230603, "Tarea", "Adecuación del Arquetipo de Código Screenplay"),
    (1096609, "Riesgo", "Demoras en ejecución interna del plan de trabajo"),
]

API = "7.1"


def ya_tiene_related(ado: ADO, origen_id: int, destino_id: int) -> bool:
    wi = ado.get_wi(origen_id, relations=True)
    if not wi:
        return False
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Related":
            if str(destino_id) in rel.get("url", ""):
                return True
    return False


def agregar_related(ado: ADO, origen_id: int, destino_id: int, dry_run: bool) -> bool:
    if ya_tiene_related(ado, origen_id, destino_id):
        print(f"    ya vinculado — omitido")
        return True

    if dry_run:
        print(f"    [dry-run] vincularía {origen_id} ↔ {destino_id}")
        return True

    ops = [{"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Related",
        "url": f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workItems/{destino_id}",
    }}]
    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workitems/{origen_id}?api-version={API}"
    import requests as req
    r = req.patch(url, headers=ado._headers(patch=True), json=ops, timeout=20)
    return r.status_code in (200, 201)


def crear_historia_hija(ado: ADO, padre_id: int, titulo: str, descripcion: str, dry_run: bool):
    if dry_run:
        print(f"    [dry-run] crearía Historia: '{titulo[:60]}'")
        return -1

    ops = [
        {"op": "add", "path": "/fields/System.Title",         "value": titulo},
        {"op": "add", "path": "/fields/System.AreaPath",      "value": _AREA},
        {"op": "add", "path": "/fields/System.IterationPath", "value": _ITER},
        {"op": "add", "path": "/fields/System.Description",   "value": descripcion},
        {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": _ACC},
        {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Historia"},
        {"op": "add", "path": "/fields/Custom.Lahistoriacorrespondeauncumplimientoregulatorio", "value": "No"},
        {"op": "add", "path": "/fields/Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3", "value": "No"},
        {"op": "add", "path": "/fields/Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1", "value": "No"},
        {"op": "add", "path": "/fields/Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "value": 1270.0},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workItems/{padre_id}",
        }},
    ]
    import requests as req
    url = f"{ado.cfg.base}/{ado.cfg.project}/_apis/wit/workitems/$Historia?api-version={API}"
    r = req.post(url, headers=ado._headers(patch=True), json=ops, timeout=20)
    if r.status_code in (200, 201):
        return r.json().get("id")
    print(f"  ERROR {r.status_code}: {r.text[:300]}")
    return None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Homogeniza y liga el Pilar Estrategia con Flujos Criticos")
    ap.add_argument("--dry-run", action="store_true", help="Solo muestra lo que haria, sin crear ni modificar")
    args = ap.parse_args()
    dry = args.dry_run

    cfg = Config()
    ado = ADO(cfg)

    modo = "[DRY-RUN] " if dry else ""
    print(f"\n{modo}Homogenizando Pilar Estrategia de Pruebas ↔ Flujos Criticos\n")

    # ------------------------------------------------------------------
    # PASO 1: Vinculos Related entre las dos epicas
    # ------------------------------------------------------------------
    print("=" * 65)
    print("PASO 1 — Vinculos Related (Pilar Estrategia ↔ Flujos Criticos)")
    print("=" * 65)

    nombres = {
        1225184: "ARL MOD1 - Contratacion",
        1229893: "ARL MOD2 - FEV/RIPS",
        1229904: "EPS MOD1 - Contratacion",
        1229913: "EPS MOD2 - FEV/RIPS",
        1229897: "EPS MOD3 - Seg. Facturas",
        1229900: "EPS MOD4 - Seg. Pagos",
        1233091: "FC - Cargue/devoluciones/glosas",
        1233092: "FC - Descarga FEV/RIPS",
        1233357: "FC - Pagos y conciliacion",
        1233697: "FC - Radicacion y consulta",
        1233699: "FC - Contratos ARL",
        1233700: "FC - Contratos EPS",
    }

    ok_links = 0
    for pilar_id, fc_ids in LINKS_PILAR_FC.items():
        for fc_id in fc_ids:
            desc = f"[{pilar_id}] {nombres.get(pilar_id,'?')}  ↔  [{fc_id}] {nombres.get(fc_id,'?')}"
            print(f"\n  {desc}")
            ok = agregar_related(ado, pilar_id, fc_id, dry)
            if ok:
                print(f"    {'[OK]' if not dry else '[dry-run OK]'}")
                ok_links += 1
            else:
                print(f"    [ERROR]")

    # ------------------------------------------------------------------
    # PASO 2: Historias faltantes en EPS MOD2 y EPS MOD4
    # ------------------------------------------------------------------
    print()
    print("=" * 65)
    print("PASO 2 — Historias faltantes (EPS MOD 2 y EPS MOD 4)")
    print("=" * 65)

    creadas = []
    for padre_id, titulo, descripcion in FALTAN:
        mod = nombres.get(padre_id, str(padre_id))
        print(f"\n  [{padre_id}] {mod}")
        print(f"  + {titulo[:62]}")
        wid = crear_historia_hija(ado, padre_id, titulo, descripcion, dry)
        if wid:
            creadas.append((padre_id, wid, titulo))
            print(f"    {'[OK] ID #' + str(wid) if wid != -1 else '[dry-run OK]'}")
        else:
            print(f"    [ERROR]")

    # ------------------------------------------------------------------
    # PASO 3: Reporte informativo de ARL MOD 1
    # ------------------------------------------------------------------
    print()
    print("=" * 65)
    print("PASO 3 — ARL MOD 1: inconsistencias (solo reporte, sin cambios)")
    print("=" * 65)
    print("\n  Los siguientes items estan como 'Tarea' pero deberian ser 'Historia'")
    print("  (no se modifican automaticamente para no perder contenido existente):\n")
    for wid, tipo, titulo in ARL_MOD1_INCONSISTENCIAS:
        print(f"  [{wid}] {tipo:<8}  {titulo[:58]}")
    print()
    print("  Opciones:")
    print("  a) Cambiar manualmente el tipo en ADO (Edit → Change Type)")
    print("  b) Crear Historias nuevas con el mismo titulo y mover el contenido")
    print("  c) Dejar como Tareas si el equipo ya las trabaja asi")

    # ------------------------------------------------------------------
    # Resumen
    # ------------------------------------------------------------------
    print()
    print("=" * 65)
    print("RESUMEN")
    print("=" * 65)
    n_links = sum(len(v) for v in LINKS_PILAR_FC.values())
    print(f"  Vinculos Related agregados : {ok_links}/{n_links}")
    print(f"  Historias creadas          : {len(creadas)}/{len(FALTAN)}")
    print(f"  ARL MOD 1 inconsistencias  : {len(ARL_MOD1_INCONSISTENCIAS)} items (reportados, no modificados)")
    if not dry:
        print()
        print("  Ver en ADO:")
        print("  https://dev.azure.com/SuraColombia/Gerencia_Tecnologia/_workitems?id=1225183")
    print()


if __name__ == "__main__":
    main()
