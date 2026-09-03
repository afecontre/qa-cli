# -*- coding: utf-8 -*-
"""
corregir_nombres_adjuntos.py — Corrige retroactivamente el atributo
'name' de los adjuntos (AttachedFile) subidos por cerrar_trazabilidad_cargues.py
y cerrar_flujos_criticos_masivo.py ANTES del fix en qa_core.subir_attachment.

Bug: subir_attachment() usaba el nombre del archivo temporal en disco
(ej. tmpfk8r2vc3.xlsx) como fileName, en vez del nombre descriptivo. El
nombre correcto SI quedo guardado en 'comment' (vincular_attachment lo
ponia ahi). Este script solo PARCHEA el atributo 'name' de cada relacion
AttachedFile para que coincida con 'comment' -- no vuelve a descargar ni
a subir contenido, el archivo real ya es el correcto.

Uso:
    . .\\set_env.ps1
    py corregir_nombres_adjuntos.py            # dry-run
    py corregir_nombres_adjuntos.py --apply    # aplica de verdad
"""
import argparse
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

# TCs de cerrar_trazabilidad_cargues.py
TCS_TRAZABILIDAD = [1233786, 1233785, 1233787, 1233765, 1233763, 1233764]

# TCs de cerrar_flujos_criticos_masivo.py (todos los grupos con fuente)
CF_TCS = {
    1234926: [1233788, 1233789, 1233790],
    1234928: [1233755],
    1234929: [1233756],
    1234930: [1233758, 1233759, 1233757],
    1234931: [1233762, 1233761, 1233760],
    1234933: [1233766, 1233767, 1233768],
    1234935: [1233770, 1233769],
    1234936: [1233773, 1233772, 1233771],
    1234940: [1233707, 1233728, 1233729, 1233706],
    1234941: [1233732, 1233730, 1233708, 1233709, 1233731],
    1234942: [1233711, 1233733, 1233710, 1233734],
    1234943: [1233712, 1233713, 1233736, 1233735],
    1234944: [1233737, 1233738, 1233739, 1233715, 1233714],
    1234946: [1233716, 1233741, 1233717, 1233740],
    1234949: [1233745, 1233744, 1233720, 1233721],
    1234950: [1233722, 1233748, 1233746, 1233723, 1233747],
    1234951: [1233751, 1233750, 1233725, 1233724, 1233749],
    1234952: [1233753, 1233752, 1233726, 1233727],
}

TODOS = TCS_TRAZABILIDAD + [tc for tcs in CF_TCS.values() for tc in tcs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    print(f"\n{'='*70}")
    print(f"  {'[DRY-RUN]' if dry else '[APLICANDO]'} corregir_nombres_adjuntos.py")
    print(f"  TCs a revisar: {len(TODOS)}")
    print(f"{'='*70}\n")

    total_corregidos = 0
    total_ok_ya = 0
    total_sin_adjuntos = 0

    for tc_id in TODOS:
        wi = ado.get_wi(tc_id, relations=True)
        if not wi:
            print(f"TC #{tc_id}: NO ENCONTRADO")
            continue
        rels = wi.get("relations") or []
        corregidos_aqui = 0
        for idx, r in enumerate(rels):
            if r.get("rel") != "AttachedFile":
                continue
            attrs = r.get("attributes", {})
            nombre_actual = attrs.get("name", "")
            nombre_correcto = attrs.get("comment", "")
            if not nombre_correcto or nombre_actual == nombre_correcto:
                continue
            print(f"  TC #{tc_id} rel[{idx}]: '{nombre_actual}' -> '{nombre_correcto}'")
            if not dry:
                url = ado._wit(f"workitems/{tc_id}?api-version=7.1")
                ops = [{"op": "replace", "path": f"/relations/{idx}/attributes/name",
                        "value": nombre_correcto}]
                resp = ado._req("PATCH", url, headers=ado._headers(patch=True), json=ops, timeout=15)
                if resp.status_code not in (200, 201):
                    print(f"     [ERROR] {resp.status_code}: {resp.text[:200]}")
                    continue
            corregidos_aqui += 1

        if corregidos_aqui:
            total_corregidos += corregidos_aqui
        elif not rels or not any(r.get("rel") == "AttachedFile" for r in rels):
            total_sin_adjuntos += 1
        else:
            total_ok_ya += 1

    print(f"\n{'='*70}")
    print(f"RESUMEN")
    print(f"{'='*70}")
    print(f"  Adjuntos corregidos     : {total_corregidos}")
    print(f"  TCs ya estaban bien     : {total_ok_ya}")
    print(f"  TCs sin adjuntos        : {total_sin_adjuntos}")
    if dry:
        print(f"\n  Para aplicar: py corregir_nombres_adjuntos.py --apply")
    print()


if __name__ == "__main__":
    main()
