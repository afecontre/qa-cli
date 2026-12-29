# -*- coding: utf-8 -*-
"""crear_plan_pruebas.py - Crea el work item "Plan de pruebas" en ADO.
Pide confirmacion antes de escribir. Se enlaza TODO el modulo despues con
actualizar_plan_pruebas_completo.py (por eso HUS_A_ENLAZAR va vacio aqui).

Uso: py crear_plan_pruebas.py
"""
import requests, base64, os, sys, json
from getpass import getpass

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()

# ============================================================
# CONFIGURACION DEL MODULO (unico bloque a tocar por modulo)
# ============================================================
FEATURE_PADRE_MOD = 1229904
NOMBRE_MODULO = "EPS - MOD 1 - FASE 1 (Contratación)"
PROYECTO_VIEJO_ID = 934404  # el proyecto original con los TCs/HTs reales (para los comandos sugeridos)
AREA_PATH = "Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA"
ITERATION_PATH = "Gerencia_Tecnologia\\2026 [11 días hábiles]"  # raiz: plan es del modulo completo, no de un sprint
HUS_A_ENLAZAR = []  # se enlaza todo despues con actualizar_plan_pruebas_completo.py

# ============================================================
# Constantes fijas del proceso (no cambian entre modulos)
# ============================================================
TIPO_WORK_ITEM = "Historia"
TITULO = f"Plan de pruebas {NOMBRE_MODULO}"

CAMPO_ID_APM = "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14"
VALOR_ID_APM = 1270
CAMPO_MIGRACION_DATOS = "Custom.78e00118-cbf0-42f1-bee1-269ea2a2dba3"
CAMPO_CONTROL_AUTOMATICO = "Custom.5480ef11-38bf-4233-a94b-3fdd32107eb1"
CAMPO_CUMPLIMIENTO_REGULATORIO = "Custom.Lahistoriacorrespondeauncumplimientoregulatorio"

CRITERIOS_ACEPTACION = """<div>La presente historia debe:</div>
<ol>
<li>Estar asociada a un sprint (iteration) y equipo de trabajo determinado (Area).</li>
<li>Contar con el diligenciamiento de la descripción donde se indica la estrategia y el set de datos asociado al Plan de pruebas.</li>
<li>Tener vinculadas las historias de usuario que serán certificadas en el sprint.</li>
<li>Tener vinculadas los escenarios de prueba transversales que serán ejecutados en el sprint. (En caso que aplique).</li>
<li>Estar aprobada por parte del Product Owner (PO).</li>
</ol>"""

DESCRIPCION_PLACEHOLDER = "<p><strong>ALCANCE</strong>:</p><p>[Se completa automaticamente al correr finalizar_descripcion_modulo.py]</p>"


def h_json():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json"}


def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}


def verificar_duplicado_existente():
    """Consulta los hijos de la Feature destino y devuelve los 'Plan de pruebas'
    que ya existan ahi (excluyendo los marcados como [DUPLICADO - IGNORAR])."""
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{FEATURE_PADRE_MOD}?$expand=relations&api-version=7.1"
    r = requests.get(url, headers=h_json(), timeout=15)
    if r.status_code != 200:
        return []
    hijos_ids = [int(rel["url"].rsplit("/", 1)[-1]) for rel in r.json().get("relations", [])
                 if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
    if not hijos_ids:
        return []
    lote = ",".join(str(x) for x in hijos_ids)
    url2 = (f"{BASE}/{PROJ}/_apis/wit/workitems?ids={lote}"
           f"&fields=System.Title,System.State&api-version=7.1")
    r2 = requests.get(url2, headers=h_json(), timeout=15)
    if r2.status_code != 200:
        return []
    existentes = []
    for it in r2.json().get("value", []):
        titulo = it["fields"].get("System.Title", "")
        if titulo.startswith("Plan de pruebas") and "DUPLICADO" not in titulo:
            existentes.append((it["id"], titulo, it["fields"].get("System.State")))
    return existentes


def construir_payload():
    ops = [
        {"op": "add", "path": "/fields/System.Title", "value": TITULO},
        {"op": "add", "path": "/fields/System.AreaPath", "value": AREA_PATH},
        {"op": "add", "path": "/fields/System.IterationPath", "value": ITERATION_PATH},
        {"op": "add", "path": "/fields/System.Description", "value": DESCRIPCION_PLACEHOLDER},
        {"op": "add", "path": "/fields/Microsoft.VSTS.Common.AcceptanceCriteria",
         "value": CRITERIOS_ACEPTACION},
        {"op": "add", "path": "/fields/Custom.TipodeHistoria", "value": "Plan de pruebas"},
        {"op": "add", "path": f"/fields/{CAMPO_MIGRACION_DATOS}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CONTROL_AUTOMATICO}", "value": "No"},
        {"op": "add", "path": f"/fields/{CAMPO_CUMPLIMIENTO_REGULATORIO}", "value": "No"},
    ]
    if CAMPO_ID_APM:
        ops.append({"op": "add", "path": f"/fields/{CAMPO_ID_APM}", "value": VALOR_ID_APM})

    ops.append({
        "op": "add", "path": "/relations/-",
        "value": {
            "rel": "System.LinkTypes.Hierarchy-Reverse",
            "url": f"{BASE}/_apis/wit/workItems/{FEATURE_PADRE_MOD}",
        }
    })

    for hu_id in HUS_A_ENLAZAR:
        ops.append({
            "op": "add", "path": "/relations/-",
            "value": {
                "rel": "System.LinkTypes.Related",
                "url": f"{BASE}/_apis/wit/workItems/{hu_id}",
            }
        })
    return ops


def main():
    print("Verificando si ya existe un Plan de pruebas para este modulo...")
    existentes = verificar_duplicado_existente()
    if existentes:
        print("\n" + "!" * 70)
        print("YA EXISTE UN PLAN DE PRUEBAS PARA ESTA FEATURE:")
        for wid, titulo, estado in existentes:
            print(f"  #{wid} [{estado}] {titulo}")
            print(f"  https://dev.azure.com/{ORG}/{PROJ}/_workitems/edit/{wid}")
        print("!" * 70)
        confirmacion = input(
            "\nSi de verdad quieres crear OTRO (duplicado), escribe exactamente "
            "CREAR OTRO en mayusculas. Cualquier otra cosa cancela: "
        ).strip()
        if confirmacion != "CREAR OTRO":
            print("[CANCELADO] No se creo nada. Usa el ID existente arriba.")
            sys.exit(0)
        print("[ADVERTENCIA] Continuando de todas formas, se creara un duplicado...")

    ops = construir_payload()

    print("=" * 70)
    print("PREVIEW DEL PLAN DE PRUEBAS A CREAR")
    print("=" * 70)
    print(f"Titulo:          {TITULO}")
    print(f"Parent (Feature): #{FEATURE_PADRE_MOD}")
    print(f"Tipo work item:  {TIPO_WORK_ITEM}")
    print(f"Area Path:       {AREA_PATH}")
    print(f"Iteration Path:  {ITERATION_PATH}")
    print(f"HUs a enlazar directo (Related): {len(HUS_A_ENLAZAR)} (el resto se enlaza en el siguiente paso)")
    print(f"Campo APM incluido: {'Si (' + CAMPO_ID_APM + ')' if CAMPO_ID_APM else 'NO'}")
    print()

    respuesta = input("Esto CREARA un work item real y permanente en ADO. Continuar? (si/no): ").strip().lower()
    if respuesta not in ("si", "sí", "s", "yes", "y"):
        print("[CANCELADO] Nada fue creado.")
        sys.exit(0)

    tipo_encoded = TIPO_WORK_ITEM.replace(" ", "%20")
    url = f"{BASE}/{PROJ}/_apis/wit/workitems/${tipo_encoded}?api-version=7.1"
    r = requests.patch(url, headers=h_patch(), json=ops, timeout=30)

    if r.status_code not in (200, 201):
        print(f"[ERROR] {r.status_code}")
        try:
            texto_bonito = json.dumps(r.json(), indent=2, ensure_ascii=False)
        except Exception:
            texto_bonito = r.text
        with open("error_creacion.json", "w", encoding="utf-8") as f:
            f.write(texto_bonito)
        print(texto_bonito)
        print("\n[INFO] Error completo guardado en error_creacion.json (UTF-8)")
        sys.exit(1)

    nuevo_id = r.json()["id"]
    print(f"\n[OK] Creado: #{nuevo_id}")
    print(f"     https://dev.azure.com/{ORG}/{PROJ}/_workitems/edit/{nuevo_id}")
    print(f"\n[SIGUIENTE PASO]")
    print(f"     python scripts\\plan_pruebas\\actualizar_plan_pruebas_completo.py {nuevo_id} {PROYECTO_VIEJO_ID}")
    print(f"     python scripts\\plan_pruebas\\finalizar_descripcion_modulo.py {nuevo_id} {PROYECTO_VIEJO_ID} \"{NOMBRE_MODULO}\"")


if __name__ == "__main__":
    main()