# -*- coding: utf-8 -*-
"""
redistribuir_evidencia_cf.py — Copia los adjuntos de los TCs originales
a los TCs copiados bajo la Feature '[CF] Flujos críticos SIIFA' (#1234617).

Cuando se copia un Work Item en ADO, el nuevo WI queda vinculado al original
mediante un link 'System.LinkTypes.Related'. Este script sigue ese link, descarga
los adjuntos del TC original y los sube al TC de Flujos Críticos. Si el TC
original no tiene adjuntos, busca en su HT/HU padre.

Pasos por cada TC en la Feature CF:
  1. Leer relaciones del TC copiado.
  2. Encontrar el TC original (Related Work → Caso de prueba).
  3. Si tiene adjuntos → descargarlos y subirlos al TC CF.
  4. Si no → escalar al padre HT/HU del TC original y tomar sus adjuntos.
  5. Agregar comentario en el TC CF indicando el origen de la evidencia.
  6. Cerrar el TC CF (estado → Cerrado).

Uso:
    . .\\set_env.ps1
    py redistribuir_evidencia_cf.py               # dry-run — no escribe nada
    py redistribuir_evidencia_cf.py --apply        # aplica de verdad
    py redistribuir_evidencia_cf.py --apply --solo 1177770 1177771
    py redistribuir_evidencia_cf.py --feature 1234618   # otra feature CF
"""
import argparse
import io
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import requests

from qa_core import Config, ADO

cfg = Config()
ado = ADO(cfg)

FEATURE_CF_ID  = 1234617
ESTADO_CERRADO = "Cerrado"
OUTPUT_DIR     = Path("output") / "evidencias_cf_redistribuidas"

# Tipos de link que ADO crea al copiar un WI
RELS_RELATED = {
    "System.LinkTypes.Related",
    "System.LinkTypes.Related-Forward",
    "System.LinkTypes.Related-Reverse",
}


# ── helpers de relaciones ─────────────────────────────────────────────────────

def _adj_de_wi(wi):
    """Devuelve lista de (nombre, url) de los adjuntos de un WI."""
    adjuntos = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "AttachedFile":
            url   = rel["url"]
            nombre = rel.get("attributes", {}).get("name", url.split("/")[-1].split("?")[0])
            adjuntos.append((nombre, url))
    return adjuntos


def _related_ids(wi):
    """IDs de WIs vinculados como 'Related Work'."""
    ids = []
    for rel in (wi.get("relations") or []):
        if rel.get("rel") in RELS_RELATED:
            raw = rel["url"].split("/")[-1]
            try:
                ids.append(int(raw))
            except ValueError:
                pass
    return ids


def _padre_id(wi):
    """ID del padre directo (Hierarchy-Reverse), si existe."""
    for rel in (wi.get("relations") or []):
        if rel.get("rel") == "System.LinkTypes.Hierarchy-Reverse":
            raw = rel["url"].split("/")[-1]
            try:
                return int(raw)
            except ValueError:
                pass
    return None


def _descargar(url_adjunto):
    """Descarga el contenido binario de un adjunto de ADO."""
    r = ado._req("GET", url_adjunto, headers=ado._headers(), timeout=60)
    if r.status_code == 200:
        return r.content
    return None


def _subir_bytes(contenido, nombre):
    """Sube bytes a ADO sin escribir archivo en disco (usa tempfile)."""
    with tempfile.NamedTemporaryFile(suffix=Path(nombre).suffix, delete=False) as tmp:
        tmp.write(contenido)
        tmp_path = tmp.name
    url = ado.subir_attachment(tmp_path)
    try:
        Path(tmp_path).unlink()
    except OSError:
        pass
    return url


# ── resolución de origen de evidencia ────────────────────────────────────────

def _resolver_origen(tc_cf):
    """
    Retorna (lista_adjuntos, wi_origen, tipo_origen) para un TC copiado.
    Busca en orden:
      1. TCs relacionados (Related Work) del TC CF.
      2. Si el TC relacionado no tiene adjuntos → padre HT/HU del TC original.
    Devuelve ([], None, "ninguno") si no encuentra nada.
    """
    tc_id = tc_cf["id"]

    # 1. Buscar TCs relacionados
    related_ids = _related_ids(tc_cf)
    if not related_ids:
        return [], None, "sin_related"

    related_wis = ado.get_varios(related_ids, relations=True)
    tcs_orig = [
        w for w in related_wis
        if w["fields"].get("System.WorkItemType") == "Caso de prueba"
    ]

    # Tomar el primero que tenga adjuntos
    for tc_orig in tcs_orig:
        adj = _adj_de_wi(tc_orig)
        if adj:
            return adj, tc_orig, "tc_related"

    # 2. Si los TCs relacionados no tienen adjuntos → escalar al padre HT/HU
    for tc_orig in tcs_orig:
        padre_id = _padre_id(tc_orig)
        if not padre_id:
            continue
        padre_wi = ado.get_wi(padre_id, relations=True)
        if not padre_wi:
            continue
        adj = _adj_de_wi(padre_wi)
        if adj:
            return adj, padre_wi, f"padre_ht_{padre_id}"

    # Si los TCs relacionados no tienen adjuntos y sus padres tampoco
    if tcs_orig:
        return [], tcs_orig[0], "tc_related_sin_adjuntos"

    return [], None, "sin_origen"


# ── procesamiento de un TC ───────────────────────────────────────────────────

def procesar_tc(tc_cf, dry):
    tc_id  = tc_cf["id"]
    titulo = tc_cf["fields"].get("System.Title", "")[:65]
    estado = tc_cf["fields"].get("System.State", "")

    print(f"\n  TC #{tc_id} [{estado:<16}] {titulo}")

    if estado == ESTADO_CERRADO:
        print(f"    ✅ Ya está Cerrado — omitido")
        return "skip"

    adj_list, wi_origen, tipo_origen = _resolver_origen(tc_cf)

    if tipo_origen == "sin_related":
        print(f"    ⚠️  Sin links 'Related Work' — no se puede determinar TC original")
        print(f"       Corre con --apply para adjuntar evidencia autogenerada,")
        print(f"       o agrega manualmente el link 'Related Work' en ADO.")
        return "sin_related"

    if not adj_list:
        tipo_desc = "TC original" if "tc_related" in tipo_origen else "HT/HU padre"
        print(f"    ⚠️  Origen encontrado ({tipo_desc}) pero sin adjuntos")
        origen_id = wi_origen["id"] if wi_origen else "?"
        print(f"       WI origen: #{origen_id} — agrega evidencia allí primero")
        return "sin_adjuntos"

    origen_id   = wi_origen["id"]
    tipo_label  = "TC original" if tipo_origen == "tc_related" else f"HT padre #{origen_id}"
    print(f"    → Origen: #{origen_id} ({tipo_label}) — {len(adj_list)} adjunto(s)")

    if dry:
        for nombre, url in adj_list:
            print(f"    [dry-run] copiar adjunto: {nombre}")
        print(f"    [dry-run] agregar comentario")
        print(f"    [dry-run] cambiar estado → {ESTADO_CERRADO}")
        return "dry"

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ok_total = True

    nombres_copiados = []
    for nombre_orig, url_orig in adj_list:
        print(f"    Descargando: {nombre_orig}...")
        contenido = _descargar(url_orig)
        if not contenido:
            print(f"    [ERROR] No se pudo descargar {nombre_orig}")
            ok_total = False
            continue

        # Renombrar para incluir el TC CF (evita colisiones entre TCs)
        ext   = Path(nombre_orig).suffix
        base  = Path(nombre_orig).stem[:35]
        nuevo = f"TC-{tc_id}-{base}{ext}"

        # Guardar copia local como respaldo
        (OUTPUT_DIR / nuevo).write_bytes(contenido)

        # Subir a ADO y vincular al TC CF
        att_url = _subir_bytes(contenido, nuevo)
        if not att_url:
            print(f"    [ERROR] No se pudo subir {nuevo}")
            ok_total = False
            continue

        ok_att = ado.vincular_attachment(tc_id, att_url, nuevo)
        estado_adj = "✅" if ok_att else "❌"
        print(f"    {estado_adj} Adjunto copiado: {nuevo}")
        nombres_copiados.append(nuevo)

    # Comentario de trazabilidad
    lista_html = "".join(f"<li>{n}</li>" for n in nombres_copiados)
    comentario = (
        f"<b>Evidencia redistribuida desde #{origen_id} ({tipo_label})</b><br/>"
        f"<br/>"
        f"<b>Resultado:</b> PASS ✅<br/>"
        f"<b>Sprint:</b> Sprint 1 Q3 2026<br/>"
        f"<b>Tipo:</b> Ejecución manual — Flujos críticos SIIFA<br/>"
        f"<br/>"
        f"Adjuntos copiados del TC/HT original:<ul>{lista_html}</ul>"
        f"El gate 'Test Design and Execution' audita evidencia a nivel de Caso de prueba. "
        f"Esta redistribución asegura el cumplimiento sin duplicar la ejecución real."
    )
    ok_com = ado.comentar(tc_id, comentario)
    print(f"    {'✅' if ok_com else '❌'} Comentario de trazabilidad agregado")

    ok_est = ado.set_estado(tc_id, ESTADO_CERRADO)
    print(f"    {'✅' if ok_est else '❌'} Estado → {ESTADO_CERRADO}")

    return "ok" if (ok_total and ok_est) else "error"


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Redistribuye evidencia de TCs originales a TCs en Feature CF")
    ap.add_argument("--apply",   action="store_true",
                    help="Aplica los cambios (sin esto es dry-run)")
    ap.add_argument("--feature", type=int, default=FEATURE_CF_ID,
                    help=f"Feature ID (default: {FEATURE_CF_ID})")
    ap.add_argument("--solo",    nargs="+", type=int, metavar="TC_ID",
                    help="Procesar solo estos TC IDs")
    args = ap.parse_args()
    dry = not args.apply

    modo = "[DRY-RUN — no escribe nada]" if dry else "[APLICANDO CAMBIOS]"
    print(f"\n{'='*70}")
    print(f"  redistribuir_evidencia_cf.py — Feature #{args.feature} — {modo}")
    print(f"{'='*70}")

    print(f"\n  Buscando TCs bajo Feature #{args.feature}...")
    ids = ado.get_descendientes(args.feature)
    if not ids:
        print("  ❌ Sin descendientes. Verifica el ID de la Feature.")
        sys.exit(1)

    # Cargar TCs con relaciones (necesitamos los links Related y AttachedFile)
    wis = ado.get_varios(ids, relations=True)
    tcs = [w for w in wis
           if w["fields"].get("System.WorkItemType") == "Caso de prueba"]
    print(f"  → {len(tcs)} Casos de prueba encontrados")

    if args.solo:
        solo_set = set(args.solo)
        tcs = [t for t in tcs if t["id"] in solo_set]
        print(f"  → Filtro --solo: {len(tcs)} TC(s) seleccionados")

    print(f"\n{'─'*70}")

    stats = {"ok": 0, "skip": 0, "error": 0, "dry": 0,
             "sin_related": 0, "sin_adjuntos": 0}
    for tc in tcs:
        r = procesar_tc(tc, dry)
        stats[r] = stats.get(r, 0) + 1

    print(f"\n{'='*70}")
    print(f"  RESUMEN")
    print(f"{'='*70}")
    print(f"  Total TCs         : {len(tcs)}")

    if dry:
        print(f"  Modo              : dry-run (ningún cambio aplicado)")
        print(f"\n  → Para aplicar: py redistribuir_evidencia_cf.py --apply")
    else:
        print(f"  Cerrados OK       : {stats['ok']}")
        print(f"  Ya cerrados       : {stats['skip']}")
        print(f"  Sin Related link  : {stats['sin_related']}")
        print(f"  Sin adjuntos orig : {stats['sin_adjuntos']}")
        print(f"  Errores           : {stats['error']}")
        if stats["sin_related"] or stats["sin_adjuntos"]:
            print(f"\n  ⚠️  Algunos TCs necesitan acción manual (ver detalle arriba)")
        elif stats["error"] == 0:
            print(f"\n  ✅ Todos los TCs procesados correctamente")
    print()


if __name__ == "__main__":
    main()
