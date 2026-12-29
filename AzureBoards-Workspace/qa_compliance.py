# -*- coding: utf-8 -*-
"""
qa_compliance.py — Tareas QA del lineamiento de Excelencia Técnica.

PASO 1: Crea 6 items de Regresión bajo Feature 'Regresiones' [1234569].
        Cada uno es copia del FC más crítico de su dominio.
        (Estado New — el equipo QA agrega evidencia y cierra manualmente)

PASO 2: Vincula todas las Historias del Sprint 1 Q3 2026 al Plan [1234570]
        vía Related Work.

PASO 3: Audita tiempos verbales Gherkin y presencia de tags en las FC Historias.

Uso:
    . .\\set_env.ps1
    py qa_compliance.py [--dry-run]
    py qa_compliance.py --solo-auditoria    # solo imprime el reporte Gherkin
"""
import argparse, os, re, requests, base64, sys

# Consolas Windows con codepage heredado (cp1252) revientan al imprimir
# tildes/simbolos Unicode. Forzamos UTF-8 en stdout/stderr.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

BASE   = "https://dev.azure.com/SuraColombia/Gerencia_Tecnologia"
API    = "7.1"
AREA   = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
SPRINT = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"
APM    = 1270.0

FEAT_REGRESIONES = 1234569  # Feature 'Regresiones' (creada en compliance_estructura)
PLAN_ID          = 1234570  # Historia 'Sprint 1 - Q3 - 2026'

# FC más crítico por dominio → (fc_feature_id, tc_id_a_copiar, nombre_corto_regresion)
FUENTES_REGRESION = [
    (1233091, 1233098, "Ciclo de devolución de factura"),
    (1233092, 1233099, "Descarga de facturas por NIT"),
    (1233357, 1233358, "Reporte transversal de pagos"),
    (1233697, 1233682, "Procesamiento y radicación de facturas"),
    (1233699, 1233684, "Envío y persistencia de contratos ARL"),
    (1233700, 1233689, "Creación y persistencia de contratos EPS"),
]


# ── helpers ─────────────────────────────────────────────────────────

def _h(pat, patch=False):
    tok = base64.b64encode(f":{pat}".encode()).decode()
    return {"Authorization": f"Basic {tok}",
            "Content-Type": "application/json-patch+json" if patch else "application/json"}

def get_wi(pat, wid, expand=False):
    q = "?%24expand=relations&" if expand else "?"
    r = requests.get(f"{BASE}/_apis/wit/workitems/{wid}{q}api-version={API}",
                     headers=_h(pat), timeout=15)
    return r.json() if r.status_code == 200 else None

def get_varios(pat, ids):
    if not ids: return []
    result = []
    for i in range(0, len(ids), 200):
        lote = ",".join(str(x) for x in ids[i:i+200])
        r = requests.get(f"{BASE}/_apis/wit/workitems?ids={lote}&api-version={API}",
                         headers=_h(pat), timeout=20)
        if r.status_code == 200:
            result.extend(r.json().get("value", []))
    return result

def patch_wi(pat, wid, ops):
    r = requests.patch(f"{BASE}/_apis/wit/workitems/{wid}?api-version={API}",
                       headers=_h(pat, True), json=ops, timeout=20)
    return r.status_code in (200, 201), r.text[:250]

def create_wi(pat, tipo, ops):
    from urllib.parse import quote
    r = requests.post(f"{BASE}/_apis/wit/workitems/${quote(tipo)}?api-version={API}",
                      headers=_h(pat, True), json=ops, timeout=20)
    if r.status_code in (200, 201): return r.json().get("id"), ""
    return None, r.text[:350]

def wiql(pat, query):
    r = requests.post(f"{BASE}/_apis/wit/wiql?api-version={API}",
                      headers=_h(pat), json={"query": query}, timeout=20)
    return r.json() if r.status_code == 200 else {}

def ya_related(wi, target_id):
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Related":
            if str(target_id) in rel.get("url", ""):
                return True
    return False

def _rel_padre(padre_id):
    return {"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"{BASE}/_apis/wit/workItems/{padre_id}",
    }}

def _rel_related(target_id):
    return {"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Related",
        "url": f"{BASE}/_apis/wit/workItems/{target_id}",
    }}


# ── PASO 1: Regresiones ─────────────────────────────────────────────

def crear_regresiones(pat, dry):
    print("=" * 65)
    print("PASO 1 — Crear Regresiones bajo Feature [1234569]")
    print("=" * 65)

    # Verificar hijos ya existentes en Feature Regresiones
    wi_feat = get_wi(pat, FEAT_REGRESIONES, expand=True)
    hijos_actuales = set()
    if wi_feat:
        for rel in (wi_feat.get("relations") or []):
            if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
                hijos_actuales.add(int(rel["url"].split("/")[-1]))

    if hijos_actuales:
        wis = get_varios(pat, list(hijos_actuales))
        hijos_titulos = {w["fields"].get("System.Title","") for w in wis}
    else:
        hijos_titulos = set()

    ok = 0
    for fc_feat_id, tc_id, nombre_corto in FUENTES_REGRESION:
        titulo_reg = f"Regresión - {nombre_corto} - Sprint 1 Q3 2026"

        if titulo_reg in hijos_titulos:
            print(f"\n  '{nombre_corto[:45]}' — ya existe, omitido")
            ok += 1; continue

        print(f"\n  Copiando [{tc_id}] → '{nombre_corto[:45]}'")

        # Leer fuente
        src = get_wi(pat, tc_id)
        if not src:
            print(f"    [ERROR] no se pudo leer [{tc_id}]"); continue

        desc  = src["fields"].get("System.Description", "") or ""
        acc   = src["fields"].get("Microsoft.VSTS.Common.AcceptanceCriteria", "") or ""
        desc_reg = (f"<p><strong>REGRESIÓN</strong> — Copia del flujo crítico "
                    f"[#{tc_id}] para validación de regresión en Sprint 1 Q3 2026.</p>"
                    f"{desc}")

        if dry:
            print(f"    [dry-run] crearía Historia '{titulo_reg[:60]}'")
            ok += 1; continue

        ops = [
            {"op": "add", "path": "/fields/System.Title",         "value": titulo_reg},
            {"op": "add", "path": "/fields/System.AreaPath",      "value": AREA},
            {"op": "add", "path": "/fields/System.IterationPath", "value": SPRINT},
            {"op": "add", "path": "/fields/System.Description",   "value": desc_reg},
            {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria",
             "value": acc or "<div>Criterio: La regresión debe ejecutarse sin errores y con evidencia adjunta.</div>"},
            {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Historia"},
            {"op": "add", "path": "/fields/Custom.Lahistoriacorrespondeauncumplimientoregulatorio", "value": "No"},
            {"op": "add", "path": "/fields/Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3", "value": "No"},
            {"op": "add", "path": "/fields/Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1", "value": "No"},
            {"op": "add", "path": "/fields/Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "value": APM},
            _rel_padre(FEAT_REGRESIONES),
            # Vincular al flujo crítico fuente
            {"op": "add", "path": "/relations/-", "value": {
                "rel": "System.LinkTypes.Related",
                "url": f"{BASE}/_apis/wit/workItems/{tc_id}",
            }},
        ]
        new_id, err = create_wi(pat, "Historia", ops)
        if new_id:
            print(f"    [OK] #{new_id} — {titulo_reg[:52]}")
            ok += 1
        else:
            print(f"    [ERROR] {err[:120]}")

    print(f"\n  Regresiones: {ok}/{len(FUENTES_REGRESION)}")
    return ok


# ── PASO 2: Vincular Historias al Plan ──────────────────────────────

def vincular_historias_plan(pat, dry):
    print()
    print("=" * 65)
    print(f"PASO 2 — Vincular Historias del Sprint 1 Q3 2026 → Plan [1234570]")
    print("=" * 65)

    q = f"""SELECT [System.Id] FROM WorkItems
    WHERE [System.TeamProject] = 'Gerencia_Tecnologia'
    AND [System.WorkItemType] = 'Historia'
    AND [System.AreaPath] UNDER '{AREA}'
    AND [System.IterationPath] = '{SPRINT}'
    AND [System.State] <> 'Cerrado'
    AND [Custom.TipodeHistoria] <> 'Plan de pruebas'
    ORDER BY [System.Id]"""

    res = wiql(pat, q)
    ids = [x["id"] for x in res.get("workItems", [])]
    print(f"  Historias encontradas en Sprint 1 Q3 2026: {len(ids)}")
    if not ids:
        print("  (ninguna encontrada)"); return 0

    plan_wi = get_wi(pat, PLAN_ID, expand=True)
    ok = 0
    ya_vinculadas = 0
    errores = 0

    for wid in ids:
        if plan_wi and ya_related(plan_wi, wid):
            ya_vinculadas += 1
            continue
        if dry:
            ok += 1; continue
        success, err = patch_wi(pat, PLAN_ID, [_rel_related(wid)])
        if success:
            ok += 1
            # refrescar para el check ya_related en siguientes iteraciones
        else:
            errores += 1
            if errores <= 3:
                print(f"    [WARN] #{wid}: {err[:80]}")

    if dry:
        print(f"  [dry-run] vincularía {ok} Historias al Plan (ya vinculadas: {ya_vinculadas})")
    else:
        print(f"  Vinculadas: {ok} | Ya existían: {ya_vinculadas} | Errores: {errores}")
    return ok


# ── PASO 3: Auditoría Gherkin ────────────────────────────────────────

def _limpiar_html(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html).replace("&nbsp;", " ").strip()

def auditar_gherkin(pat):
    print()
    print("=" * 65)
    print("PASO 3 — Auditoría Gherkin (tiempos verbales + tags)")
    print("=" * 65)

    todos_fc_ids = []
    for fc_feat_id, _, _ in FUENTES_REGRESION:
        wi_f = get_wi(pat, fc_feat_id, expand=True)
        if wi_f:
            for rel in (wi_f.get("relations") or []):
                if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward":
                    todos_fc_ids.append(int(rel["url"].split("/")[-1]))

    wis = get_varios(pat, todos_fc_ids)
    problemas = []

    for wi in wis:
        f   = wi["fields"]
        wid = wi["id"]
        titulo = f.get("System.Title", "")
        desc   = _limpiar_html(f.get("System.Description", "") or "")

        tiene_tag = bool(re.search(r"@(front|back|microservicios|salud|api|service|integracion)",
                                   desc, re.IGNORECASE))
        # Buscar steps Gherkin
        dado_ok = cuando_ok = entonces_ok = True
        for linea in desc.splitlines():
            l = linea.strip()
            if re.match(r"^(Dado|Given)\b", l, re.I):
                # Pasado: verbos terminados en ó, ado, ido, aron, ieron, aba, era
                if not re.search(r"\b\w+(ó|ado|ido|aron|ieron|aba|era|iera|había|fue|estaba)\b", l, re.I):
                    dado_ok = False
            elif re.match(r"^(Cuando|When)\b", l, re.I):
                # Presente: verbos sin terminación de pasado ni futuro
                if re.search(r"\b\w+(ará|erá|irá|arán|erán|irán)\b", l, re.I):
                    cuando_ok = False
            elif re.match(r"^(Entonces|Then)\b", l, re.I):
                # Futuro: verbos terminados en ará, erá, irá
                if not re.search(r"\b\w+(ará|erá|irá|arán|erán|irán|rá|rán)\b", l, re.I):
                    entonces_ok = False

        issues = []
        if not tiene_tag:     issues.append("sin @tag")
        if not dado_ok:       issues.append("Dado: no pasado")
        if not cuando_ok:     issues.append("Cuando: tiene futuro")
        if not entonces_ok:   issues.append("Entonces: no futuro")

        if issues:
            problemas.append((wid, titulo[:50], issues))

    if not problemas:
        print(f"  ✅ {len(wis)} FCs auditados — ningún problema de tiempos/tags")
    else:
        print(f"  {len(wis)} FCs auditados — {len(problemas)} con advertencias:\n")
        for wid, t, iss in problemas:
            print(f"  [{wid}] {t}")
            for i in iss:
                print(f"    ⚠ {i}")
    return problemas


# ── MAIN ─────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run",       action="store_true")
    ap.add_argument("--solo-auditoria", action="store_true", help="Solo imprime reporte Gherkin")
    args = ap.parse_args()

    pat = os.environ.get("AZURE_DEVOPS_PAT", "").strip()
    if not pat:
        raise SystemExit("ERROR: . .\\set_env.ps1 primero")

    modo = "[DRY-RUN] " if args.dry_run else ""
    print(f"\n{modo}QA Compliance — Regresiones + Plan + Gherkin\n")

    if args.solo_auditoria:
        auditar_gherkin(pat)
        return

    n1 = crear_regresiones(pat, args.dry_run)
    n2 = vincular_historias_plan(pat, args.dry_run)
    prob = auditar_gherkin(pat)

    print()
    print("=" * 65)
    print("RESUMEN")
    print("=" * 65)
    print(f"  Regresiones creadas          : {n1}/6")
    print(f"  Historias vinculadas al Plan  : {n2}")
    print(f"  FCs con alertas Gherkin       : {len(prob)}")
    print()
    if prob:
        print("  ACCIÓN MANUAL — Gherkin:")
        print("  Revisar y corregir tiempos verbales en los FCs listados arriba")
        print("  + Agregar tags @front/@back/@microservicios en la Description")
    print()
    print("  ACCIÓN MANUAL — Regresiones (después de ejecutar las pruebas):")
    print("  Por cada Regresión creada:")
    print("    1. Ejecutar el escenario (manual/automatizado)")
    print("    2. Adjuntar evidencia (screenshot/video)")
    print("    3. Cambiar estado a 'Cerrado'")
    print("    4. Vincular al Plan de Pruebas via Related Work")


if __name__ == "__main__":
    main()
