# -*- coding: utf-8 -*-
"""mejorar_validacion_facturas.py - Agrega validacion real de nitAdquiriente
al TC #1163442 (en vez de solo status+json). Uso: py mejorar_validacion_facturas.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

with open(RUTA, encoding="utf-8-sig") as f:
    catalogo = json.load(f)

if "1163442" not in catalogo.get("tcs", {}):
    print("[INFO] TC 1163442 no esta en el catalogo. Corre antes agregar_tc_facturas.py")
else:
    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")

    tc = catalogo["tcs"]["1163442"]
    tc["validaciones"]["body_contiene"] = ["nitAdquiriente", "890903790"]
    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)
    print("[OK] Validacion body_contiene agregada: confirma que el NIT enviado")
    print("     aparece en el campo nitAdquiriente de la respuesta.")
