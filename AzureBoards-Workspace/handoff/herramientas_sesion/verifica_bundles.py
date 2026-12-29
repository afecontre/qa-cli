# -*- coding: utf-8 -*-
"""
verifica_bundles.py - SOLO LECTURA. Descarga el detalle (GET /composition/{id}/document, via Apigee) de las Compositions indicadas
y guarda su estructura (que recursos trae, roles de las Organizations, campos faltantes) para documentar la PRECONDICION de un TC.
No imprime ni guarda nombres de personas ni la apikey.

Uso:  py handoff/herramientas_sesion/verifica_bundles.py <id> [<id> ...]      (requiere $env:RDA_APIKEY_MINSALUD)
Salida: output/bundles_verificados/<fecha_hora>.json
"""
import json
import os
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
import requests  # noqa: E402
from explorar_rdas import BASE, analizar_bundle, datos_mensaje  # noqa: E402


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith("--")]
    key = os.environ.get("RDA_APIKEY_MINSALUD", "").strip()
    if not ids or not key:
        raise SystemExit("Uso: py verifica_bundles.py <compositionId> [...]  (con $env:RDA_APIKEY_MINSALUD cargada)")
    out = {}
    for cid in ids:
        r = requests.get(f"{BASE}/composition/{cid}/document", headers={"Accept": "application/json", "x-apikey": key}, timeout=90)
        try:
            b = r.json()
        except ValueError:
            b = None
        a = analizar_bundle(b, cid, r.status_code)
        a["mensaje"] = datos_mensaje(a) if "DETALLE_ERROR" not in a["etiquetas"] else None
        a["consultado_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        out[cid] = a
        roles = [o["rol"] for o in a.get("organizaciones", [])]
        print(f"{cid}: HTTP {r.status_code} · tipos={a.get('tipos')} · orgs={roles} · etiquetas={a['etiquetas']} · mensaje={a['mensaje']}")
        time.sleep(0.3)
    d = os.path.join("output", "bundles_verificados")
    os.makedirs(d, exist_ok=True)
    ruta = os.path.join(d, time.strftime("%Y%m%d_%H%M%S") + ".json")
    json.dump(out, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Guardado en", os.path.abspath(ruta))


if __name__ == "__main__":
    main()
