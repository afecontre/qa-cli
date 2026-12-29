"""crear_hts_pilar_estrategia.py - Crea HTs faltantes en Pilar Estrategia para 5 módulos.
Los items son de tipo Historia (igual que ARL MOD1) con el mismo patrón de campos.
"""
import requests, base64, os, json, io, sys, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f: C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")

AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITER = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"
ASIG = "hamitavi@suramericana.com.co"

# Campos custom obligatorios en Historia
CAMPO_TIPO   = "Custom.TipodeHistoria"
CAMPO_MIG    = "Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3"
CAMPO_CTRL   = "Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1"
CAMPO_REG    = "Custom.Lahistoriacorrespondeauncumplimientoregulatorio"
CAMPO_APM    = "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14"
CAMPO_AC     = "Microsoft.VSTS.Common.AcceptanceCriteria"

AC_BASE = (
    "<div>Esta actividad del Pilar de Estrategia de Pruebas debe:<br>"
    "<ol><li>Quedar completada y evidenciada antes del cierre del sprint.</li>"
    "<li>Estar vinculada a las Historias de Usuario/Técnicas que impacta.</li>"
    "<li>Contar con artefactos de salida verificables.</li></ol></div>"
)

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def crear_ht(feature_id, titulo, descripcion, tags="SIIFA;pilar-estrategia"):
    patch = [
        {"op": "add", "path": "/fields/System.Title",       "value": titulo},
        {"op": "add", "path": "/fields/System.Description", "value": descripcion},
        {"op": "add", "path": "/fields/System.Tags",        "value": tags},
        {"op": "add", "path": "/fields/System.AreaPath",    "value": AREA},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITER},
        {"op": "add", "path": "/fields/System.AssignedTo",  "value": ASIG},
        {"op": "add", "path": f"/fields/{CAMPO_AC}",        "value": AC_BASE},
        {"op": "add", "path": f"/fields/{CAMPO_TIPO}",      "value": "Historia"},
        {"op": "add", "path": f"/fields/{CAMPO_MIG}",       "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CTRL}",      "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_REG}",       "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_APM}",       "value": 1270},
        {"op": "add", "path": "/relations/-", "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"https://dev.azure.com/{ORG}/_apis/wit/workItems/{feature_id}",
            "attributes": {"isLocked": False},
        }},
    ]
    r = requests.post(
        f"{BASE}/{PROJ}/_apis/wit/workitems/$Historia?api-version=7.1",
        headers=h_patch(), json=patch, timeout=20
    )
    if r.status_code in (200, 201):
        return r.json()["id"]
    print(f"    [ERROR {r.status_code}] {r.text[:200]}")
    return None

# ────────────────────────────────────────────────────────────────────────────
# HTs a crear por módulo
# ────────────────────────────────────────────────────────────────────────────
ITEMS = [
    # ── ARL + PÓLIZA MOD 2 (#1229893) — tiene Taxonomía + Plan ──
    {
        "feature": 1229893,
        "titulo": "Documentación de Flujos Críticos de Negocio en Sintaxis Gherkin - ARL MOD 2",
        "desc": (
            "<p>Documentar los flujos críticos del módulo ARL + PÓLIZA MOD 2 (FEV/RIPS) "
            "en sintaxis Gherkin (Feature/Scenario/Given/When/Then), publicarlos como "
            "work items de tipo Historia bajo la épica Flujos Críticos de Negocio SIIFA, "
            "y vincularlos a los Casos de prueba que los validan.</p>"
            "<p><b>Entregables:</b> Flujos críticos documentados y vinculados en ADO.</p>"
        ),
        "tags": "ARL;FEV-RIPS;pilar-estrategia;flujos-criticos",
    },
    {
        "feature": 1229893,
        "titulo": "Regresión ARL + PÓLIZA - MOD 2 - FASE 1 (FEV/RIPS)",
        "desc": (
            "<p>Planificar y ejecutar el ciclo de pruebas de regresión para el módulo "
            "ARL + PÓLIZA MOD 2 (FEV/RIPS). Incluye: selección de Casos de prueba de "
            "mayor criticidad, ejecución sobre el ambiente de QA o staging, y reporte "
            "de hallazgos con evidencia.</p>"
            "<p><b>Cobertura:</b> 116 TCs (120 Integración + 23 E2E según estrategia).</p>"
        ),
        "tags": "ARL;FEV-RIPS;pilar-estrategia;regresion",
    },
    {
        "feature": 1229893,
        "titulo": "Gestión, Duplicación y Carga de Evidencias de Prueba - ARL MOD 2",
        "desc": (
            "<p>Gestionar las evidencias de ejecución de los Casos de prueba del módulo "
            "ARL + PÓLIZA MOD 2. Incluye: captura de screenshots o logs, carga en el "
            "repositorio de evidencias del proyecto, y vinculación a los TCs en ADO.</p>"
            "<p><b>Scope:</b> Evidencias de la ejecución del sprint actual.</p>"
        ),
        "tags": "ARL;FEV-RIPS;pilar-estrategia;evidencias",
    },

    # ── EPS + PRESTACIÓN MOD 3 (#1229897) — solo tiene Plan ──
    {
        "feature": 1229897,
        "titulo": "Estructuración y Ajuste de Taxonomía del Tablero - EPS MOD 3",
        "desc": (
            "<p>Definir y actualizar la taxonomía del tablero de seguimiento QA para el módulo "
            "EPS + PRESTACIÓN MOD 3 (Seguimiento a Facturas). Clasificar los 147 TCs existentes "
            "por: Nivel de prueba (E2E, Integración, Sistema), Tipo de ejecución (Manual/Automatizado), "
            "y Fase del ciclo de vida.</p>"
            "<p><b>Entregable:</b> Todos los TCs clasificados correctamente en ADO.</p>"
        ),
        "tags": "EPS;MOD3;pilar-estrategia;taxonomia",
    },
    {
        "feature": 1229897,
        "titulo": "Documentación de Flujos Críticos de Negocio en Sintaxis Gherkin - EPS MOD 3",
        "desc": (
            "<p>Documentar los flujos críticos del módulo EPS + PRESTACIÓN MOD 3 "
            "(Seguimiento a Facturas) en sintaxis Gherkin. Módulo con 5 flujos críticos "
            "documentados: Ciclo de devolución, Glosas y respuesta, Trazabilidad de cargues, "
            "Parametrización RIPS, y Control de calidad de envíos.</p>"
            "<p><b>IDs flujos documentados:</b> #1233098, #1233776, #1233777, #1233778, #1233779.</p>"
        ),
        "tags": "EPS;MOD3;pilar-estrategia;flujos-criticos",
    },
    {
        "feature": 1229897,
        "titulo": "Regresión EPS + PRESTACIÓN - MOD 3 - FASE 1 (Seguimiento a Facturas)",
        "desc": (
            "<p>Planificar y ejecutar el ciclo de pruebas de regresión para el módulo "
            "EPS + PRESTACIÓN MOD 3 (Seguimiento a Facturas). Con 147 TCs (120 Integración + "
            "23 E2E + 2 Automatizados), priorizar los flujos críticos de devolución, glosas "
            "y trazabilidad.</p>"
            "<p><b>Cobertura mínima de regresión:</b> 80% de TCs críticos.</p>"
        ),
        "tags": "EPS;MOD3;pilar-estrategia;regresion",
    },
    {
        "feature": 1229897,
        "titulo": "Gestión, Duplicación y Carga de Evidencias de Prueba - EPS MOD 3",
        "desc": (
            "<p>Gestionar las evidencias de ejecución de los TCs del módulo EPS + PRESTACIÓN MOD 3. "
            "Con 147 TCs, establecer un proceso eficiente de captura, organización y carga de "
            "evidencias por flujo crítico.</p>"
            "<p><b>Scope:</b> Evidencias de la ejecución del sprint actual ordenadas por flujo.</p>"
        ),
        "tags": "EPS;MOD3;pilar-estrategia;evidencias",
    },

    # ── EPS + PRESTACIÓN MOD 4 (#1229900) — solo tiene Plan ──
    {
        "feature": 1229900,
        "titulo": "Documentación de Flujos Críticos de Negocio en Sintaxis Gherkin - EPS MOD 4",
        "desc": (
            "<p>Documentar los flujos críticos del módulo EPS + PRESTACIÓN MOD 4 "
            "(Seguimiento a Pagos) en sintaxis Gherkin. Módulo con 3 flujos críticos: "
            "Reporte transversal de pagos, Conciliación y reenvío de reportes, y "
            "Notificación y confirmación de pagos.</p>"
            "<p><b>IDs flujos documentados:</b> #1233358, #1233780, #1233781.</p>"
        ),
        "tags": "EPS;MOD4;pilar-estrategia;flujos-criticos",
    },
    {
        "feature": 1229900,
        "titulo": "Regresión EPS + PRESTACIÓN - MOD 4 - FASE 1 (Seguimiento a Pagos)",
        "desc": (
            "<p>Planificar y ejecutar el ciclo de pruebas de regresión para el módulo "
            "EPS + PRESTACIÓN MOD 4 (Seguimiento a Pagos). Cubrir los 49 TCs del módulo "
            "priorizando los flujos de conciliación y confirmación de pagos.</p>"
            "<p><b>Cobertura:</b> 49 TCs (priorizar flujos críticos de mayor impacto financiero).</p>"
        ),
        "tags": "EPS;MOD4;pilar-estrategia;regresion",
    },

    # ── EPS MOD 1 (#1229904) — solo tiene Plan ──
    {
        "feature": 1229904,
        "titulo": "Estructuración y Ajuste de Taxonomía del Tablero - EPS MOD 1",
        "desc": (
            "<p>Definir y actualizar la taxonomía del tablero de seguimiento QA para el módulo "
            "EPS - MOD 1 (Contratación). Clasificar los 84 TCs existentes por: Nivel de prueba, "
            "Tipo de ejecución, y Fase del ciclo de vida.</p>"
            "<p><b>Entregable:</b> Todos los TCs clasificados correctamente en ADO.</p>"
        ),
        "tags": "EPS;MOD1;Contratacion;pilar-estrategia;taxonomia",
    },
    {
        "feature": 1229904,
        "titulo": "Documentación de Flujos Críticos de Negocio en Sintaxis Gherkin - EPS MOD 1",
        "desc": (
            "<p>Documentar los flujos críticos del módulo EPS - MOD 1 (Contratación) en sintaxis Gherkin. "
            "Módulo con 5 flujos críticos documentados: Proceso semanal de integración, Creación y persistencia "
            "de contratos, Gestión de OtroSí y liquidaciones, Reconciliación y re-envío, y Búsqueda vía Apigee.</p>"
            "<p><b>IDs flujos:</b> #1233688, #1233689, #1233690, #1233691, #1233692.</p>"
        ),
        "tags": "EPS;MOD1;Contratacion;pilar-estrategia;flujos-criticos",
    },
    {
        "feature": 1229904,
        "titulo": "Regresión EPS - MOD 1 - FASE 1 (Contratación)",
        "desc": (
            "<p>Planificar y ejecutar el ciclo de pruebas de regresión para el módulo "
            "EPS - MOD 1 (Contratación). Con 84 TCs, priorizar los flujos de creación de contratos, "
            "gestión de OtroSí y reconciliación.</p>"
            "<p><b>Cobertura mínima de regresión:</b> 80% de TCs críticos.</p>"
        ),
        "tags": "EPS;MOD1;Contratacion;pilar-estrategia;regresion",
    },

    # ── EPS MOD 2 (#1229913) — solo tiene Plan ──
    {
        "feature": 1229913,
        "titulo": "Documentación de Flujos Críticos de Negocio en Sintaxis Gherkin - EPS MOD 2",
        "desc": (
            "<p>Documentar los flujos críticos del módulo EPS - MOD 2 (FEV/RIPS) en sintaxis Gherkin. "
            "Módulo con 2 flujos críticos documentados: Procesamiento y radicación de facturas, y "
            "Consulta de estado e idempotencia de radicación.</p>"
            "<p><b>IDs flujos:</b> #1233682, #1233683.</p>"
        ),
        "tags": "EPS;MOD2;FEV-RIPS;pilar-estrategia;flujos-criticos",
    },
    {
        "feature": 1229913,
        "titulo": "Regresión EPS - MOD 2 - FASE 1 (FEV/RIPS)",
        "desc": (
            "<p>Planificar y ejecutar el ciclo de pruebas de regresión para el módulo "
            "EPS - MOD 2 (FEV/RIPS). Con 11 TCs, cubrir los flujos de radicación de facturas "
            "y consulta de estado.</p>"
            "<p><b>Nota:</b> Módulo en fase inicial — priorizar los 2 flujos críticos documentados.</p>"
        ),
        "tags": "EPS;MOD2;FEV-RIPS;pilar-estrategia;regresion",
    },
]

# ────────────────────────────────────────────────────────────────────────────
# EJECUCIÓN
# ────────────────────────────────────────────────────────────────────────────
print("=" * 70)
print("CREANDO HTs PILAR ESTRATEGIA — 5 módulos (13 ítems)")
print("=" * 70)

modulo_actual = None
creados = []
for item in ITEMS:
    feat = item["feature"]
    if feat != modulo_actual:
        modulo_actual = feat
        labels = {
            1229893: "ARL + PÓLIZA MOD 2 (#1229893)",
            1229897: "EPS + PRESTACIÓN MOD 3 (#1229897)",
            1229900: "EPS + PRESTACIÓN MOD 4 (#1229900)",
            1229904: "EPS MOD 1 Contratación (#1229904)",
            1229913: "EPS MOD 2 FEV/RIPS (#1229913)",
        }
        print(f"\n--- {labels.get(feat, feat)} ---")

    wid = crear_ht(feat, item["titulo"], item["desc"], item.get("tags", "SIIFA;pilar-estrategia"))
    if wid:
        creados.append(wid)
        print(f"  ✓ #{wid}: {item['titulo'][:60]}")
    time.sleep(0.4)

print(f"\n{'='*70}")
print(f"RESUMEN: {len(creados)} HTs creadas")
if creados:
    print(f"IDs: {creados}")
