# -*- coding: utf-8 -*-
"""agregar_tc_facturas.py - Agrega el TC #1163442 (descarga exitosa, HT 1129599)
a tcs_catalog.json sin tocar el resto. Hace backup antes de escribir.
Uso: py agregar_tc_facturas.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

NUEVO = {
    "1163442": {
        "tipo": "endpoint_http",
        "escenario": "descarga_exitosa_nit_eps",
        "descripcion": ("Descarga exitosa de facturas para NIT EPS (890903790). "
                        "COBERTURA PARCIAL: falta el NIT de ARL/Poliza para "
                        "validar la conmutacion completa de credenciales."),
        "method": "GET",
        "path_template": "/siifaintegrador/v1/facturas",
        "headers_extra": {"Business-Line": "890903790"},
        "apikey_tipo": "valida",
        "validaciones": {
            "status_esperado": [200],
            "body_es_json": True,
            "body_min_items": 1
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
