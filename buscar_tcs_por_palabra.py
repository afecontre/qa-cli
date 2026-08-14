# -*- coding: utf-8 -*-
"""
buscar_tcs_por_palabra.py - Busca Test Cases en ADO por texto en el titulo.

Uso:
    py buscar_tcs_por_palabra.py <texto>
    py buscar_tcs_por_palabra.py "factura devolucion"
    py buscar_tcs_por_palabra.py radicacion --limite 30

Muestra: ID, titulo, estado y asignado de cada TC encontrado.
"""

import argparse
import sys

from qa_core import ADO, Config

API_WIQL = "7.1"
LIMITE_DEFAULT = 50


def buscar_tcs(ado: ADO, texto: str, limite: int) -> list:
    query = f"""
        SELECT [System.Id], [System.Title], [System.State], [System.AssignedTo]
        FROM WorkItems
        WHERE [System.WorkItemType] = 'Caso de prueba'
          AND [System.Title] CONTAINS '{texto.replace("'", "''")}'
        ORDER BY [System.ChangedDate] DESC
    """
    url = ado._wit(f"wiql?api-version={API_WIQL}&$top={limite}")
    r = ado._session_get(url, json={"query": query})
    if r is None or r.status_code != 200:
        print(f"[ERROR] No se pudo ejecutar la busqueda (HTTP {getattr(r, 'status_code', '?')})")
        return []
    ids = [item["id"] for item in r.json().get("workItems", [])]
    if not ids:
        return []
    return ado.get_varios(ids, relations=False)


def main():
    ap = argparse.ArgumentParser(
        description="Busca Test Cases en ADO por texto en el titulo",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='Ejemplo: py buscar_tcs_por_palabra.py "factura devolucion"',
    )
    ap.add_argument("texto", help="Texto a buscar en el titulo del TC")
    ap.add_argument("--limite", type=int, default=LIMITE_DEFAULT,
                    help=f"Maximo de resultados (default: {LIMITE_DEFAULT})")
    args = ap.parse_args()

    cfg = Config()
    ado = ADO(cfg)

    print(f'\nBuscando TCs con "{args.texto}" en ADO...')
    items = buscar_tcs(ado, args.texto, args.limite)

    if not items:
        print(f'  Sin resultados para "{args.texto}"')
        return

    print(f"\n  {len(items)} resultado(s):\n")
    print(f"  {'ID':>10}  {'Estado':<20}  {'Titulo'}")
    print(f"  {'-'*10}  {'-'*20}  {'-'*55}")
    for wi in items:
        f = wi.get("fields", {})
        wid    = wi.get("id", "")
        titulo = f.get("System.Title", "")[:55]
        estado = f.get("System.State", "")[:20]
        asig   = f.get("System.AssignedTo", {})
        nombre = asig.get("displayName", "") if isinstance(asig, dict) else str(asig)
        print(f"  {wid:>10}  {estado:<20}  {titulo}")
        if nombre:
            print(f"  {'':>10}  {'':20}  → {nombre}")
    print()


# ---------------------------------------------------------------------------
# Soporte para llamadas directas a _session_get en ADO si no existe aun
# ---------------------------------------------------------------------------
import requests as _req

def _patch_ado():
    """Agrega _session_get a ADO si qa_core todavia no lo tiene."""
    if not hasattr(ADO, "_session_get"):
        def _session_get(self, url, **kwargs):
            method = "post" if kwargs else "get"
            fn = getattr(_req, method)
            return fn(url, headers=self._headers(), timeout=30, **kwargs)
        ADO._session_get = _session_get

_patch_ado()

if __name__ == "__main__":
    main()
