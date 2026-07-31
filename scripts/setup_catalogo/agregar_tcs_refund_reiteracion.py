# -*- coding: utf-8 -*-
"""agregar_tcs_refund_reiteracion.py - Agrega los TCs #1171857 (refund, HT 1083437)
y #1171867 (reiteration, HT 1083439) a tcs_catalog.json, usando los mismos payloads
que ya se confirmaron PROCESSED en el robot E2E. Uso: py agregar_tcs_refund_reiteracion.py
"""
import json, shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

NUEVOS = {
    "1171857": {
        "tipo": "e2e_devolucion",
        "escenario": "e2e_refund_happy_path",
        "descripcion": "Publicacion exitosa del resultado de registro de devolucion (E2E: cola -> integrador -> BD)",
        "e2e": {
            "process": "refund",
            "payload": {
                "billingNumber": "281322571",
                "nitContractor": "800088702",
                "internalId": "1",
                "nitContracting": "800225057",
                "formulationDate": "auto-30",
                "refundValue": 915809686,
                "observation": "DEVOLUCION 03/07/2026",
                "refundCode": "DE4402"
            },
            "esperado": {"resultado": "exito", "bd_status": "PROCESSED"}
        }
    },
    "1171867": {
        "tipo": "e2e_devolucion",
        "escenario": "e2e_reiteration_happy_path",
        "descripcion": "Publicacion exitosa de la confirmacion de reiteracion (E2E: cola -> integrador -> BD)",
        "e2e": {
            "process": "reiteration",
            "payload": {
                "billingNumber": "281322571",
                "nitContractor": "800088702",
                "internalId": "3",
                "nitContracting": "800225057",
                "formulationDate": "auto-10",
                "refundValue": 915809686,
                "observation": "REITERACION 03/07/2026",
                "refundCode": "RE9601"
            },
            "esperado": {"resultado": "exito", "bd_status": "PROCESSED"}
        }
    }
}

with open(RUTA, encoding="utf-8-sig") as f:
    catalogo = json.load(f)

backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
shutil.copy(RUTA, backup)
print(f"[BACKUP] {backup}")

catalogo.setdefault("tcs", {})
for k, v in NUEVOS.items():
    accion = "actualizado" if k in catalogo["tcs"] else "agregado"
    catalogo["tcs"][k] = v
    print(f"[OK] TC {k} {accion}")

with open(RUTA, "w", encoding="utf-8") as f:
    json.dump(catalogo, f, ensure_ascii=False, indent=2)
print(f"[OK] Total TCs en catalogo: {len(catalogo['tcs'])}")
