# -*- coding: utf-8 -*-
"""agregar_tc_ariba.py - Agrega el TC #1218229 (HT 1195801, ARIBA sin pausa)
a tcs_catalog.json. Uso: py agregar_tc_ariba.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

NUEVO = {
    "1218229": {
        "tipo": "endpoint_http",
        "escenario": "ariba_sin_pausa_http_200",
        "descripcion": ("Integrador procesa contrato ARIBA sin demora artificial "
                        "cuando responde 200. COBERTURA PARCIAL: valida que UNA "
                        "peticion responda rapido y sin backoff; no mide el "
                        "intervalo entre peticiones consecutivas (arquitectura "
                        "actual ejecuta 1 request por TC, no una secuencia)."),
        "method": "GET",
        "path_template": "/api/siifa/v1/ariba/contratos/CW2239461",
        "apikey_tipo": "valida",
        "validaciones": {
            "status_esperado": [200],
            "body_es_json": True,
            "tiempo_max_ms": 5000
        }
    }
}

with open(RUTA, encoding="utf-8-sig") as f:
    catalogo = json.load(f)

backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy(RUTA, backup)
print(f"[BACKUP] {backup}")

catalogo.setdefault("tcs", {})
for k, v in NUEVO.items():
    accion = "actualizado" if k in catalogo["tcs"] else "agregado"
    catalogo["tcs"][k] = v
    print(f"[OK] TC {k} {accion}")

with open(RUTA, "w", encoding="utf-8") as f:
    json.dump(catalogo, f, ensure_ascii=False, indent=2)
print(f"[OK] Total TCs en catalogo: {len(catalogo['tcs'])}")