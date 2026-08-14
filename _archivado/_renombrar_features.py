"""_renombrar_features.py - Renombra Features de Flujos Críticos a nombres funcionales."""
import requests, base64, os, json, io, sys, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
with open("config.json", encoding="utf-8-sig") as f: C = json.load(f)
ORG, PROJ = C["organization"], C["project"]
PAT = os.environ.get("AZURE_DEVOPS_PAT", "")
t = base64.b64encode(f":{PAT}".encode()).decode()
h = {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

RENOMBRES = [
    # (id, titulo_nuevo)
    # Describe QUÉ se prueba, no a qué módulo pertenece
    (1233091, "FC - Cargue, devoluciones y glosas de facturas en SIIFA"),
    (1233092, "FC - Descarga FEV/RIPS, envío y configuración de integración"),
    (1233357, "FC - Pagos, conciliación y confirmaciones en SIIFA"),
    (1233697, "FC - Radicación y consulta de facturas EPS vía SIIFA"),
    (1233699, "FC - Contratos ARL: envío, reconciliación y gestión de población"),
    (1233700, "FC - Contratos EPS: ciclo completo, OtroSí y búsqueda vía Apigee"),
]

print("Renombrando Features a nombres funcionales:")
for wid, titulo in RENOMBRES:
    r = requests.patch(
        f"https://dev.azure.com/{ORG}/{PROJ}/_apis/wit/workitems/{wid}?api-version=7.1",
        headers=h,
        json=[{"op": "replace", "path": "/fields/System.Title", "value": titulo}],
        timeout=15
    )
    estado = "OK" if r.status_code in (200, 201) else f"ERROR {r.status_code}"
    print(f"  #{wid} [{estado}]: {titulo}")
    time.sleep(0.2)

print("\nArbol de Features resultante:")
print("  Epica: Flujos Criticos de Negocio SIIFA")
for wid, titulo in RENOMBRES:
    print(f"    Feature #{wid}: {titulo}")
