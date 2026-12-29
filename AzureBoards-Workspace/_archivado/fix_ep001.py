"""
fix_ep001.py — Corrige el fallo EP-001 (Plan de Pruebas) en el pipeline CI-CD.

Acciones:
  1. Mueve los 6 Plan de Pruebas Historias a Sprint 1 Q3 2026 (iteracion activa).
  2. Agrega vinculos Related Work de cada Proyecto → Plan de Pruebas correspondiente.
  3. Reporta el problema de 1214886 (no existe en ADO) como acción manual requerida.

Uso:
    . .\\set_env.ps1
    py fix_ep001.py [--dry-run]
"""
import argparse
import os
import requests
import base64

BASE = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"
API  = "7.1"

# Sprint activo que el validador usa como referencia
SPRINT_ACTIVO = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"

# Mapeo Proyecto → Plan de Pruebas Historia (del Pilar Estrategia)
VINCULACIONES = [
    # (id_proyecto,  id_plan_pruebas, modulo)
    (934404,  1232994, "EPS MOD 1 - Contratación"),
    (1019571, 1233020, "EPS MOD 2 - FEV/RIPS"),
    (1031484, 1232927, "ARL MOD 1 - Contratación"),
    (1078349, 1231276, "EPS MOD 3 - Seguimiento a Facturas"),
    (1124826, 1231671, "ARL MOD 2 - FEV/RIPS"),
    (1162135, 1233036, "EPS MOD 4 - Seguimiento a Pagos"),
]

# 1214886 no existe en ADO — requiere acción manual
ID_INEXISTENTE = 1214886


def _headers(pat: str, patch: bool = False) -> dict:
    token = base64.b64encode(f":{pat}".encode()).decode()
    h = {"Authorization": f"Basic {token}"}
    h["Content-Type"] = "application/json-patch+json" if patch else "application/json"
    return h


def get_wi(pat: str, wid: int):
    r = requests.get(
        f"{BASE}/_apis/wit/workitems/{wid}?%24expand=relations&api-version={API}",
        headers=_headers(pat), timeout=15)
    return r.json() if r.status_code == 200 else None


def ya_tiene_related(wi: dict, target_id: int) -> bool:
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Related":
            if str(target_id) in rel.get("url", ""):
                return True
    return False


def patch_wi(pat: str, wid: int, ops: list) -> tuple[bool, str]:
    r = requests.patch(
        f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}",
        headers=_headers(pat, patch=True),
        json=ops,
        timeout=20)
    return r.status_code in (200, 201), r.text[:200] if r.status_code not in (200, 201) else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Solo muestra cambios sin aplicar")
    args = ap.parse_args()
    dry = args.dry_run

    pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
    if not pat:
        raise SystemExit("ERROR: AZURE_DEVOPS_PAT no esta en el entorno. Ejecuta: . .\\set_env.ps1")

    modo = "[DRY-RUN] " if dry else ""
    print(f"\n{modo}Corrección EP-001 — Plan de Pruebas\n")

    # ------------------------------------------------------------------
    # PASO 1: Actualizar IterationPath de los Plan de Pruebas
    # ------------------------------------------------------------------
    print("=" * 68)
    print(f"PASO 1 — Mover Plans de Prueba a: Sprint 1 Q3 2026")
    print("=" * 68)

    ok_iter = 0
    for pid, plan_id, modulo in VINCULACIONES:
        wi = get_wi(pat, plan_id)
        if not wi:
            print(f"\n  [{plan_id}] {modulo} — ERROR al leer")
            continue
        iter_actual = wi["fields"].get("System.IterationPath", "")
        titulo = wi["fields"].get("System.Title", "")[:55]
        print(f"\n  [{plan_id}] {titulo}")
        print(f"    Iter actual : {iter_actual}")

        if iter_actual == SPRINT_ACTIVO:
            print(f"    ya en Sprint 1 Q3 2026 — omitido")
            ok_iter += 1
            continue

        if dry:
            print(f"    [dry-run] cambiaría iter a Sprint 1 Q3 2026")
            ok_iter += 1
            continue

        ops = [{"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT_ACTIVO}]
        ok, err = patch_wi(pat, plan_id, ops)
        if ok:
            print(f"    [OK] → Sprint 1 Q3 2026")
            ok_iter += 1
        else:
            print(f"    [ERROR] {err}")

    # ------------------------------------------------------------------
    # PASO 2: Agregar Related Work: Proyecto ↔ Plan de Pruebas
    # ------------------------------------------------------------------
    print()
    print("=" * 68)
    print("PASO 2 — Vincular Proyectos ↔ Plan de Pruebas (Related Work)")
    print("=" * 68)

    ok_links = 0
    for pid, plan_id, modulo in VINCULACIONES:
        print(f"\n  [{pid}] {modulo}")
        print(f"    Proyecto [{pid}] ↔ Plan de Pruebas [{plan_id}]")
        wi_proy = get_wi(pat, pid)
        if not wi_proy:
            print(f"    [ERROR] no se pudo leer el Proyecto")
            continue

        if ya_tiene_related(wi_proy, plan_id):
            print(f"    ya vinculado — omitido")
            ok_links += 1
            continue

        if dry:
            print(f"    [dry-run] agregaría Related link")
            ok_links += 1
            continue

        ops = [{"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Related",
            "url": f"{BASE}/_apis/wit/workItems/{plan_id}",
        }}]
        ok, err = patch_wi(pat, pid, ops)
        if ok:
            print(f"    [OK]")
            ok_links += 1
        else:
            print(f"    [ERROR] {err}")

    # ------------------------------------------------------------------
    # PASO 3: Reporte de 1214886 (no existe)
    # ------------------------------------------------------------------
    print()
    print("=" * 68)
    print(f"PASO 3 — Proyecto [{ID_INEXISTENTE}] — ACCIÓN MANUAL REQUERIDA")
    print("=" * 68)
    print(f"""
  El ID {ID_INEXISTENTE} aparece en los parámetros del pipeline pero devuelve HTTP 404.
  El validador EP-001 puede fallar al intentar procesarlo.

  OPCIONES:
    a) Eliminar {ID_INEXISTENTE} de los parámetros del pipeline (si fue eliminado)
    b) Crear un nuevo item Proyecto en ADO para el 7mo módulo y actualizar
       el parámetro en el pipeline YAML/configuración
    c) Si el módulo fue fusionado con otro, usar el ID del módulo fusionado

  DÓNDE ACTUALIZAR:
    Pipeline CI/CD → Variables/Parámetros → ID con valor que incluye '{ID_INEXISTENTE}'
""")

    # ------------------------------------------------------------------
    # Resumen
    # ------------------------------------------------------------------
    print("=" * 68)
    print("RESUMEN")
    print("=" * 68)
    total = len(VINCULACIONES)
    print(f"  Iteraciones actualizadas : {ok_iter}/{total}")
    print(f"  Related links agregados  : {ok_links}/{total}")
    print(f"  IDs inválidos en pipeline: 1 (#{ID_INEXISTENTE}) — acción manual")
    if not dry:
        print()
        print("  PRÓXIMOS PASOS:")
        print(f"  1. Resolver #{ID_INEXISTENTE} en el pipeline (ver PASO 3)")
        print("  2. Re-disparar el pipeline EP-001")
    print()


if __name__ == "__main__":
    main()
