# -*- coding: utf-8 -*-
"""aplicar_patch_content_type.py - No enviar Content-Type en requests sin body
(GET sin payload), igual que hace Postman. Posible causa del error Formato-002.
Uso: py aplicar_patch_content_type.py
"""
import shutil
from datetime import datetime

RUTA = "ejecutar_tcs.py"

VIEJO = '''    headers = {"Content-Type": "application/json"}
    if apikey:
        headers["x-apikey"] = apikey
    headers.update(headers_extra)'''

NUEVO = '''    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if apikey:
        headers["x-apikey"] = apikey
    headers.update(headers_extra)'''

with open(RUTA, encoding="utf-8") as f:
    contenido = f.read()

if NUEVO in contenido:
    print("[OK] El patch ya estaba aplicado.")
elif VIEJO not in contenido:
    print("[ERROR] No se encontro el bloque esperado. Pega las lineas alrededor")
    print("        de 'headers = {\"Content-Type\"' en ejecutar_endpoint() para revisar.")
else:
    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")
    with open(RUTA, "w", encoding="utf-8") as f:
        f.write(contenido.replace(VIEJO, NUEVO))
    print("[OK] Patch aplicado: Content-Type solo se envia si hay body")
