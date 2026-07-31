# -*- coding: utf-8 -*-
"""actualizar_backoff_contratos.py - El TC #1218228 rota entre 6 contratos
reales en vez de repetir siempre el mismo. Uso: py actualizar_backoff_contratos.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

CONTRATOS = ["CW2239461", "CW2239459", "CW2239441", "CW2238383", "CW2239454", "CW2238438"]

with open(RUTA, encoding="utf-8-sig") as f:
    catalogo = json.load(f)

if "1218228" not in catalogo.get("tcs", {}):
    print("[INFO] TC 1218228 no esta en el catalogo. Corre antes agregar_tc_backoff.py")
else:
    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")

    tc = catalogo["tcs"]["1218228"]
    tc["path_template"] = "/api/siifa/v1/ariba/contratos/{contrato_id}"
    tc["contratos"] = CONTRATOS
    tc["descripcion"] = (
        "Prueba de caja negra: invoca el endpoint rotando entre "
        f"{len(CONTRATOS)} contratos reales ({', '.join(CONTRATOS)}) hasta obtener "
        "HTTP 429 (representa mejor el 'consumo secuencial de contratos' del "
        "Gherkin), luego hace polling cada 10s (hasta 120s max) para MEDIR el "
        "tiempo real de recuperacion. LIMITACION CONOCIDA: no se puede confirmar "
        "si el 429 se origina en Apigee o en ARIBA internamente, ni correlacionar "
        "el tiempo medido con la variable ARIBA_RATE_LIMIT_DELAY_SECONDS (sin "
        "acceso a logs de Cloud Run)."
    )

    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)
    print(f"[OK] TC 1218228 actualizado: rota entre {len(CONTRATOS)} contratos")