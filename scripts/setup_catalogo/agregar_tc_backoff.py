# -*- coding: utf-8 -*-
"""actualizar_espera_backoff.py - Actualiza la espera del TC #1218228 a 20 segundos
(confirmado empiricamente por el usuario). Uso: py actualizar_espera_backoff.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

with open(RUTA, encoding="utf-8-sig") as f:
    catalogo = json.load(f)

if "1218228" not in catalogo.get("tcs", {}):
    print("[INFO] TC 1218228 no esta en el catalogo. Corre antes agregar_tc_backoff.py")
else:
    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")

    catalogo["tcs"]["1218228"]["backoff"]["espera_segundos"] = 20
    catalogo["tcs"]["1218228"]["descripcion"] = (
        "Prueba de caja negra: se invoca el endpoint repetidamente hasta obtener "
        "HTTP 429, se espera 20 segundos (confirmado empiricamente como suficiente "
        "para que el limite se libere), y se confirma recuperacion con HTTP 200. "
        "LIMITACION CONOCIDA: no se puede confirmar si el 429 se origina en Apigee "
        "(gateway) o en ARIBA internamente, ni que los 20s coincidan exactamente "
        "con la variable de entorno ARIBA_RATE_LIMIT_DELAY_SECONDS (sin acceso a "
        "logs de Cloud Run). Valida el comportamiento observable desde afuera."
    )

    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)
    print("[OK] espera_segundos actualizada a 20")