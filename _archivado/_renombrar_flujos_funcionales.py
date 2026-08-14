"""_renombrar_flujos_funcionales.py - Renombra flujos módulo-específicos a nombres funcionales transversales."""
import requests, base64, os, json, io, sys, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

with open("config.json", encoding="utf-8-sig") as f: C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")

def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def patch_wi(wid, ops):
    r = requests.patch(
        f"{BASE}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
        headers=h_patch(), json=ops, timeout=20
    )
    return r.status_code in (200, 201), r.text[:150] if r.status_code not in (200, 201) else ""

# ─────────────────────────────────────────────────────────
# Renombres: de nombre módulo-específico → nombre funcional
# ─────────────────────────────────────────────────────────
RENOMBRES = [
    {
        "id": 1233777,
        "titulo_nuevo": "Flujo crítico - Trazabilidad de cargues y auditoría de operaciones en SIIFA",
        "tags_nuevo":   "SIIFA;transversal;trazabilidad;flujo-critico",
        "razon": "Aplica a devoluciones, glosas, pagos y contratos — no solo a un módulo",
    },
    {
        "id": 1233778,
        "titulo_nuevo": "Flujo crítico - Configuración y parametrización de reglas por prestador en SIIFA",
        "tags_nuevo":   "SIIFA;transversal;configuracion;flujo-critico",
        "razon": "La exención de RIPS es un caso de un patrón más amplio: reglas configurables por prestador",
    },
    {
        "id": 1233779,
        "titulo_nuevo": "Flujo crítico - Control de calidad, idempotencia y corrección de envíos a SIIFA",
        "tags_nuevo":   "SIIFA;transversal;calidad;idempotencia;flujo-critico",
        "razon": "El patrón duplicado-detección + corrección aplica a todos los dominios, no solo a facturas EPS",
    },
]

# ─────────────────────────────────────────────────────────
# Flujos que ya son buenos pero necesitan tag E2E/transversal
# ─────────────────────────────────────────────────────────
TAG_UPDATES = [
    # Único flujo que cubre el ciclo completo origen→integrador→SIIFA→respuesta→reiteración
    {"id": 1233098, "tags": "SIIFA;Seguimiento-Facturas;E2E;flujo-critico"},
    # Trazabilidad de envío ya es transversal por diseño
    {"id": 1233404, "tags": "SIIFA;FEV-RIPS;transversal;trazabilidad;flujo-critico"},
    # Idempotencia en consulta — patrón transversal
    {"id": 1233683, "tags": "SIIFA;EPS-MOD2;transversal;idempotencia;flujo-critico"},
    # Reconciliación — patrón transversal
    {"id": 1233409, "tags": "SIIFA;FEV-RIPS;transversal;reconciliacion;flujo-critico"},
    {"id": 1233685, "tags": "SIIFA;ARL;transversal;reconciliacion;flujo-critico"},
    {"id": 1233691, "tags": "SIIFA;EPS-Contratacion;transversal;reconciliacion;flujo-critico"},
    {"id": 1233780, "tags": "SIIFA;Seguimiento-Pagos;transversal;reconciliacion;flujo-critico"},
    # Reprocesamiento / gestión de errores — patrón transversal
    {"id": 1233686, "tags": "SIIFA;ARL;transversal;gestion-errores;flujo-critico"},
    {"id": 1233100, "tags": "SIIFA;FEV-RIPS;transversal;resiliencia;rate-limit;flujo-critico"},
]

print("=" * 70)
print("RENOMBRANDO FLUJOS A NOMBRES FUNCIONALES TRANSVERSALES")
print("=" * 70)

for item in RENOMBRES:
    wid = item["id"]
    print(f"\n#{wid}:")
    print(f"  Razón : {item['razon']}")
    print(f"  Nuevo : {item['titulo_nuevo']}")
    ok, err = patch_wi(wid, [
        {"op": "replace", "path": "/fields/System.Title", "value": item["titulo_nuevo"]},
        {"op": "replace", "path": "/fields/System.Tags",  "value": item["tags_nuevo"]},
    ])
    print(f"  {'✓ OK' if ok else f'ERROR: {err}'}")
    time.sleep(0.3)

print("\n" + "=" * 70)
print("ACTUALIZANDO TAGS E2E / TRANSVERSAL EN FLUJOS EXISTENTES")
print("=" * 70)

for item in TAG_UPDATES:
    wid = item["id"]
    ok, err = patch_wi(wid, [
        {"op": "replace", "path": "/fields/System.Tags", "value": item["tags"]},
    ])
    print(f"  #{wid}: {'✓' if ok else f'ERROR {err}'}")
    time.sleep(0.2)

print("\nListo.")
print("\nResumen de taxonomía funcional de los 27 flujos:")
print("  E2E (ciclo completo)  : #1233098")
print("  Transversal (patrón)  : #1233777→renombrado, #1233778→renombrado, #1233779→renombrado")
print("                          #1233404, #1233683, #1233409, #1233685, #1233691, #1233780")
print("                          #1233686, #1233100")
print("  Dominio-específico    : resto (comportamiento diferente por módulo)")
