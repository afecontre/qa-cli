# -*- coding: utf-8 -*-
"""finalizar_descripcion_modulo.py - Regenera el HTML completo del Plan de
Pruebas (ALCANCE correcto + tabla real de los 148 TCs, separando los
ejecutados hoy via robot) y actualiza SOLO el campo Description del work
item ya creado (no toca relaciones, titulo, ni otros campos).

Uso: py finalizar_descripcion_modulo.py <ID_plan_pruebas> <ID_proyecto>
"""
import requests, base64, os, sys, json
from getpass import getpass
from plan_pruebas_generador import generar_html_plan

with open("config.json", encoding="utf-8-sig") as f:
    CONFIG = json.load(f)
ORG, PROJ = CONFIG["organization"], CONFIG["project"]
BASE = f"https://dev.azure.com/{ORG}"
PAT = os.environ.get("AZURE_DEVOPS_PAT") or getpass("PAT: ").strip()


def cargar_tcs_robot(proyecto_id):
    """Lee la config de TCs automatizados por el robot para este modulo especifico."""
    with open("robot_tcs_por_modulo.json", encoding="utf-8") as f:
        config = json.load(f)
    entrada = config.get(str(proyecto_id))
    if not entrada:
        return [], "", ""
    return entrada["ids"], entrada["fecha"], entrada["nota"]


def h_patch():
    t = base64.b64encode(f":{PAT}".encode()).decode()
    return {"Authorization": f"Basic {t}", "Content-Type": "application/json-patch+json"}

def construir_filas(filas_originales, tcs_robot, fecha_robot, nota_robot):
    filas_nuevas = []
    for fila in filas_originales:
        ids = [int(x.strip()) for x in fila["id_hus"].split(",")]
        robot_en_esta_fila = [i for i in ids if i in tcs_robot]
        resto = [i for i in ids if i not in tcs_robot]

        if resto:
            f2 = dict(fila)
            f2["id_hus"] = ", ".join(str(i) for i in resto)
            filas_nuevas.append(f2)

        if robot_en_esta_fila:
            f3 = dict(fila)
            f3["id_hus"] = ", ".join(str(i) for i in robot_en_esta_fila)
            f3["tipo_ejecucion"] = "Manual"
            f3["actividades"] = (
                f"Clasificacion oficial en ADO: Manual (Custom.886da9bd). "
                f"NOTA: ejecutados el {fecha_robot} via robot qa-cli. {nota_robot} "
                f"Se sugiere actualizar el campo oficial a 'Automatizada' cuando "
                f"el equipo lo considere pertinente."
            )
            f3["roles"] = "QA Automation"
            filas_nuevas.append(f3)
    return filas_nuevas

def main():
    plan_id = sys.argv[1]
    proyecto_id = sys.argv[2]
    nombre_modulo = sys.argv[3] if len(sys.argv) > 3 else f"modulo #{proyecto_id}"

    with open(f"filas_estrategia_{proyecto_id}.json", encoding="utf-8") as f:
        filas_originales = json.load(f)
    with open(f"inventario_completo_{proyecto_id}.json", encoding="utf-8") as f:
        inv = json.load(f)

    tcs_robot, fecha_robot, nota_robot = cargar_tcs_robot(proyecto_id)
    filas = construir_filas(filas_originales, tcs_robot, fecha_robot, nota_robot)
    total_tcs = sum(len(f["id_hus"].split(",")) for f in filas)
    total_filtrado = len(inv["ids_por_tipo"].get("Historia", [])) + \
                     len(inv["ids_por_tipo"].get("Historia técnica", [])) + \
                     len(inv["ids_por_tipo"].get("Caso de prueba", [])) + \
                     len(inv["ids_por_tipo"].get("Test Case", []))

    alcance = (
        f"El alcance esta dado por las historias de usuario (HU), historias "
        f"tecnicas (HT) y casos de prueba (TC) vinculados a la presente historia. "
        f"Aplica para la totalidad del modulo {nombre_modulo}: {total_filtrado} "
        f"items vinculados en total "
        f"({len(inv['ids_por_tipo'].get('Historia', []))} Historias, "
        f"{len(inv['ids_por_tipo'].get('Historia técnica', []))} Historias tecnicas, "
        f"{total_tcs} Casos de prueba)."
    )
    estrategia = (
        "La clasificacion de la tabla siguiente refleja los valores REALES de "
        "los campos oficiales de ADO (Custom.Niveldeprueba y Custom.886da9bd) "
        "para cada Caso de prueba del modulo, sin inferencias adicionales."
    )

    html = generar_html_plan(alcance=alcance, estrategia_texto=estrategia, filas=filas)

    print(f"[INFO] Filas en la tabla: {len(filas)}")
    print(f"[INFO] TCs cubiertos en la tabla: {total_tcs}")
    print(f"[INFO] Total HU+HT+TC enlazados (segun inventario): {total_filtrado}")
    print(f"[INFO] HTML generado: {len(html)} caracteres")

    with open(f"descripcion_final_{proyecto_id}.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[OK] Preview guardado en descripcion_final_{proyecto_id}.html (revisalo antes de confirmar)")

    if input(f"\nActualizar SOLO el campo Description de #{plan_id}? (si/no): ").strip().lower() not in ("si", "sí", "s"):
        print("[CANCELADO] Nada fue modificado.")
        return

    url = f"{BASE}/{PROJ}/_apis/wit/workitems/{plan_id}?api-version=7.1"
    ops = [{"op": "add", "path": "/fields/System.Description", "value": html}]
    r = requests.patch(url, headers=h_patch(), json=ops, timeout=30)
    if r.status_code in (200, 201):
        print(f"[OK] Description actualizado en #{plan_id}")
        print(f"     https://dev.azure.com/{ORG}/{PROJ}/_workitems/edit/{plan_id}")
    else:
        print(f"[ERROR] {r.status_code}: {r.text[:500]}")

if __name__ == "__main__":
    main()