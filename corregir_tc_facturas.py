# -*- coding: utf-8 -*-
"""corregir_tc_facturas.py - Corrige la etiqueta del TC #1163442:
890903790 es el NIT de ARL/Poliza, NO el de EPS (correccion sobre lo agregado antes).
Uso: py corregir_tc_facturas.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

with open(RUTA, encoding="utf-8-sig") as f:
    catalogo = json.load(f)

if "1163442" not in catalogo.get("tcs", {}):
    print("[INFO] TC 1163442 no esta en el catalogo todavia. Corre antes agregar_tc_facturas.py")
else:
    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")

    tc = catalogo["tcs"]["1163442"]
    tc["escenario"] = "descarga_exitosa_nit_arl_poliza"
    tc["descripcion"] = ("Descarga exitosa de facturas para NIT ARL/Poliza (890903790). "
                         "COBERTURA PARCIAL: falta el NIT de EPS para validar "
                         "la conmutacion completa de credenciales.")

    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)
    print("[OK] Etiqueta corregida: era 'nit_eps', ahora 'nit_arl_poliza'")
