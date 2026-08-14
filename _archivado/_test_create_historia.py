"""_test_create_historia.py - Prueba minimal de creación de Historia."""
import requests, base64, os, json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
with open("config.json", encoding="utf-8-sig") as f: C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
PAT = os.environ.get("AZURE_DEVOPS_PAT","")
t = base64.b64encode(f":{PAT}".encode()).decode()
hdr_patch = {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

AREA = r"Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITER = r"Gerencia_Tecnologia\2026 [11 días hábiles]\Sprint 1 Q3 2026"
AC   = "<div>Test AC</div>"

# Test 1: Historia mínima (igual a la que funciona en crear_flujos_pendientes)
print("\n=== Test 1: Historia mínima igual al patrón conocido ===")
patch = [
    {"op": "add", "path": "/fields/System.Title",                   "value": "TEST BORRAR - Historia minima"},
    {"op": "add", "path": "/fields/System.AreaPath",                 "value": AREA},
    {"op": "add", "path": "/fields/System.IterationPath",            "value": ITER},
    {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria", "value": AC},
    {"op": "add", "path": "/fields/Custom.TipodeHistoria",           "value": "Historia"},
    {"op": "add", "path": "/fields/Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3", "value": "No"},
    {"op": "add", "path": "/fields/Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1", "value": "No"},
    {"op": "add", "path": "/fields/Custom.Lahistoriacorrespondeauncumplimientoregulatorio", "value": "No"},
    {"op": "add", "path": "/fields/Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14", "value": 1270},
    {"op": "add", "path": "/relations/-", "value": {
        "rel": "System.LinkTypes.Hierarchy-Reverse",
        "url": f"https://dev.azure.com/{ORG}/_apis/wit/workItems/1233091",
        "attributes": {"isLocked": False},
    }},
]
r = requests.post(
    f"https://dev.azure.com/{ORG}/{PROJ}/_apis/wit/workitems/$Historia?api-version=7.1",
    headers=hdr_patch, json=patch, timeout=20
)
print(f"Status: {r.status_code}")
if r.status_code in (200, 201):
    wid = r.json()["id"]
    print(f"Creado: #{wid}")
    # Inmediatamente borramos el test item (lo marcamos como descartado)
    del_patch = [{"op": "add", "path": "/fields/System.Title", "value": f"[DESCARTADO] TEST BORRAR #{wid}"}]
    requests.patch(f"https://dev.azure.com/{ORG}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
                   headers=hdr_patch, json=del_patch, timeout=10)
    print(f"Título actualizado como DESCARTADO")
else:
    print(f"ERROR: {r.text[:400]}")
