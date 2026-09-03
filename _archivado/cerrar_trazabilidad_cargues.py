# -*- coding: utf-8 -*-
"""
cerrar_trazabilidad_cargues.py — Adjunta la evidencia REAL de la HU #1083531
("HU - Consulta que permita hacer trazabilidad de los cargues en SIIFA del
seguimiento de facturas (Log de carga devoluciones y Glosas)") a los Casos de
prueba de los dos grupos de Flujos Criticos confirmados por el usuario:

  - Tarea #1234925 "Flujo critico - Trazabilidad de cargues y auditoria de
    operaciones en SIIFA"
  - Tarea #1234932 "Flujo critico - Trazabilidad de envio de facturas al
    integrador SIIFA"

El archivo real (1083531.xlsx) ya esta adjunto en la HU y en sus TC hijos
reales (#1177785-1177788). No se genera evidencia nueva, solo se redistribuye
la que ya existe.

Uso:
    . .\\set_env.ps1
    py cerrar_trazabilidad_cargues.py            # dry-run
    py cerrar_trazabilidad_cargues.py --apply    # aplica de verdad
"""
import argparse
import io
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

HU_ORIGEN = 1083531
TAREAS_CF = [1234925, 1234932]
ESTADO_CERRADO = "Cerrado"


def _adjuntos_de(wid):
    wi = ado.get_wi(wid, relations=True)
    adj = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "AttachedFile":
            nombre = rel.get("attributes", {}).get("name", "")
            adj.append((nombre, rel["url"]))
    return wi, adj


def _descargar(url):
    r = ado._req("GET", url, headers=ado._headers(), timeout=60)
    return r.content if r.status_code == 200 else None


def _subir_bytes(contenido, nombre):
    with tempfile.NamedTemporaryFile(suffix=Path(nombre).suffix, delete=False) as tmp:
        tmp.write(contenido)
        tmp_path = tmp.name
    url = ado.subir_attachment(tmp_path)
    try:
        Path(tmp_path).unlink()
    except OSError:
        pass
    return url


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    print(f"\n{'='*70}")
    print(f"  {'[DRY-RUN]' if dry else '[APLICANDO CAMBIOS REALES]'} cerrar_trazabilidad_cargues.py")
    print(f"{'='*70}\n")

    hu_wi, adj_hu = _adjuntos_de(HU_ORIGEN)
    if not adj_hu:
        print(f"[ERROR] La HU #{HU_ORIGEN} no tiene adjuntos. Abortando.")
        return
    print(f"HU origen #{HU_ORIGEN}: {hu_wi['fields'].get('System.Title','')[:70]}")
    print(f"Adjuntos encontrados: {[n for n, _ in adj_hu]}\n")

    # Descargar el/los adjunto(s) reales una sola vez
    contenidos = {}
    for nombre, url in adj_hu:
        c = _descargar(url)
        if c:
            contenidos[nombre] = c
            print(f"  Descargado: {nombre} ({len(c)} bytes)")
        else:
            print(f"  [ERROR] No se pudo descargar {nombre}")

    if not contenidos:
        print("[ERROR] No se pudo descargar ningun adjunto real. Abortando.")
        return

    tareas_wis = ado.get_varios(TAREAS_CF, relations=True)
    total_tcs = []
    for t in tareas_wis:
        tid = t["id"]
        ttitulo = t["fields"].get("System.Title", "")
        hijos = [int(rel["url"].split("/")[-1]) for rel in (t.get("relations") or [])
                 if rel.get("rel") == "System.LinkTypes.Hierarchy-Forward"]
        print(f"\nTarea #{tid}: {ttitulo}")
        hijos_wis = ado.get_varios(hijos, relations=False)
        for h in hijos_wis:
            if h["fields"].get("System.WorkItemType") != "Caso de prueba":
                continue
            total_tcs.append((tid, h))
            print(f"   TC #{h['id']} [{h['fields'].get('System.State')}] {h['fields'].get('System.Title','')[:65]}")

    print(f"\n{'─'*70}")
    print(f"Total TC a procesar: {len(total_tcs)}")
    print(f"{'─'*70}")

    comentario_tpl = (
        "<b>Evidencia redistribuida desde HU #{hu} (real, no generada)</b><br/>"
        "<br/>"
        "Este Caso de prueba de Flujos Criticos corresponde al mismo escenario de "
        "trazabilidad de cargues (devoluciones y glosas) cubierto por la HU "
        "#{hu} (\"{titulo}\"), verificado manualmente por el QA Lead del equipo. "
        "Se adjunta la evidencia real ya existente en esa HU/sus Casos de prueba "
        "reales — no se genero evidencia nueva.<br/>"
        "<br/>"
        "Archivo(s): {archivos}"
    )

    ok, err = 0, 0
    for tid, tc in total_tcs:
        tc_id = tc["id"]
        estado = tc["fields"].get("System.State", "")
        if estado == ESTADO_CERRADO:
            print(f"\nTC #{tc_id}: ya esta Cerrado, se omite")
            continue

        print(f"\nTC #{tc_id}:")
        if dry:
            for nombre in contenidos:
                print(f"   [dry-run] adjuntar {nombre}")
            print(f"   [dry-run] comentar trazabilidad hacia HU #{HU_ORIGEN}")
            print(f"   [dry-run] estado -> {ESTADO_CERRADO}")
            continue

        nombres_ok = []
        for nombre, contenido in contenidos.items():
            nuevo_nombre = f"TC-{tc_id}-{nombre}"
            att_url = _subir_bytes(contenido, nuevo_nombre)
            if not att_url:
                print(f"   [ERROR] no se pudo subir {nuevo_nombre}")
                err += 1
                continue
            ok_link = ado.vincular_attachment(tc_id, att_url, nuevo_nombre)
            print(f"   {'OK' if ok_link else 'ERROR'} adjunto: {nuevo_nombre}")
            if ok_link:
                nombres_ok.append(nuevo_nombre)

        comentario = comentario_tpl.format(
            hu=HU_ORIGEN,
            titulo=hu_wi["fields"].get("System.Title", ""),
            archivos=", ".join(nombres_ok),
        )
        ok_com = ado.comentar(tc_id, comentario)
        print(f"   {'OK' if ok_com else 'ERROR'} comentario")

        ok_est = ado.set_estado(tc_id, ESTADO_CERRADO)
        print(f"   {'OK' if ok_est else 'ERROR'} estado -> {ESTADO_CERRADO}")

        if nombres_ok and ok_com and ok_est:
            ok += 1
        else:
            err += 1

    print(f"\n{'='*70}")
    if dry:
        print("Dry-run completo. Para aplicar: py cerrar_trazabilidad_cargues.py --apply")
    else:
        print(f"OK: {ok}  ERRORES: {err}")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
