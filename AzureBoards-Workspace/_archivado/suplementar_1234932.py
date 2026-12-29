# -*- coding: utf-8 -*-
"""
suplementar_1234932.py — Agrega la evidencia REAL correcta (HT #1129613:
TFDA_RFA_TRAZASIIFAARL.sql, FEV RIPS.xlsx) a los 3 TC de Flujos Criticos del
grupo #1234932 (Trazabilidad de envio de facturas), que ya estaban Cerrados
con la evidencia de HU #1083531 (confirmada por el usuario). No se quita lo
existente, solo se complementa con la fuente que realmente se referencio al
crear este flujo (TCs #1163476/77/78 -> padre real HT #1129613).

Uso:
    . .\\set_env.ps1
    py suplementar_1234932.py            # dry-run
    py suplementar_1234932.py --apply    # aplica de verdad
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

HT_ORIGEN = 1129613
CF_TCS = [1233763, 1233764, 1233765]


def _descargar(url):
    r = ado._req("GET", url, headers=ado._headers(), timeout=60)
    return r.content if r.status_code == 200 else None


def _subir_bytes(contenido, nombre):
    with tempfile.NamedTemporaryFile(suffix=Path(nombre).suffix or ".bin", delete=False) as tmp:
        tmp.write(contenido)
        tmp_path = tmp.name
    url = ado.subir_attachment(tmp_path, nombre=nombre)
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
    print(f"  {'[DRY-RUN]' if dry else '[APLICANDO]'} suplementar_1234932.py")
    print(f"{'='*70}\n")

    wi = ado.get_wi(HT_ORIGEN, relations=True)
    adj = [(r.get("attributes", {}).get("name", ""), r["url"])
           for r in (wi.get("relations") or []) if r.get("rel") == "AttachedFile"]
    print(f"HT origen #{HT_ORIGEN}: {wi['fields'].get('System.Title','')[:70]}")
    print(f"Adjuntos: {[n for n, _ in adj]}\n")

    comentario = (
        f"<b>Evidencia adicional — fuente real referenciada al crear este flujo</b><br/><br/>"
        f"Al construir este Flujo Critico se referencio como validacion (Related) a los "
        f"Casos de prueba reales #1163476, #1163477, #1163478, cuyo padre real es la "
        f"Historia tecnica #{HT_ORIGEN}. Se agrega su evidencia real (no se genero nada "
        f"nuevo) como complemento a la ya adjuntada anteriormente."
    )

    for tc_id in CF_TCS:
        print(f"TC #{tc_id}:")
        if dry:
            for nombre, _ in adj:
                print(f"   [dry-run] adjuntar {nombre}")
            print(f"   [dry-run] comentar (sin cambiar estado, ya esta Cerrado)")
            continue

        for nombre, url in adj:
            c = _descargar(url)
            if not c:
                print(f"   [ERROR] no se pudo descargar {nombre}")
                continue
            nuevo_nombre = f"TC-{tc_id}-{nombre}"
            att_url = _subir_bytes(c, nuevo_nombre)
            if not att_url:
                print(f"   [ERROR] no se pudo subir {nuevo_nombre}")
                continue
            ok = ado.vincular_attachment(tc_id, att_url, nuevo_nombre)
            print(f"   {'OK' if ok else 'ERROR'} adjunto: {nuevo_nombre}")

        ok_com = ado.comentar(tc_id, comentario)
        print(f"   {'OK' if ok_com else 'ERROR'} comentario")

    print(f"\n{'='*70}")
    if dry:
        print("Dry-run completo. Para aplicar: py suplementar_1234932.py --apply")
    print()


if __name__ == "__main__":
    main()
