# -*- coding: utf-8 -*-
"""agregar_tcs_e2e_catalogo.py - Fusiona TCs de tipo e2e_devolucion en tcs_catalog.json
sin tocar las entradas existentes. Hace backup antes de escribir.

Uso: py agregar_tcs_e2e_catalogo.py
"""
import json
import shutil
from datetime import datetime

RUTA = "tcs_catalog.json"

NUEVOS = {
    "1171859": {
        "tipo": "e2e_devolucion",
        "escenario": "e2e_response_happy_path",
        "descripcion": "Publicacion exitosa del resultado de la respuesta de devolucion (E2E: cola -> integrador -> BD)",
        "e2e": {
            "process": "response",
            "payload": {
                "billingNumber": "281322571",
                "nitContractor": "800088702",
                "internalId": "2",
                "nitContracting": "800225057",
                "formulationDate": "auto-20",
                "refundValue": 915809686,
                "observation": "RESPUESTA 03/07/2026",
                "refundCode": "DRE003"
            },
            "esperado": {"resultado": "exito", "bd_status": "PROCESSED"}
        }
    },
    "1171861": {
        "tipo": "e2e_devolucion",
        "escenario": "e2e_response_integridad_payload",
        "descripcion": "Integridad del payload publicado en RabbitMQ para el resultado de respuesta de devolucion",
        "e2e": {
            "process": "response",
            "payload": {
                "billingNumber": "281322571",
                "nitContractor": "800088702",
                "internalId": "2",
                "nitContracting": "800225057",
                "formulationDate": "auto-20",
                "refundValue": 915809686,
                "observation": "RESPUESTA integridad payload 03/07/2026",
                "refundCode": "DRE003"
            },
            "esperado": {"resultado": "exito", "bd_status": "PROCESSED"},
            "campos_requeridos": [
                "billingNumber",
                "internalId",
                "response.idSeguimientoFacturaGlosa",
                "request.observacion"
            ]
        }
    }
}


def main():
    with open(RUTA, encoding="utf-8-sig") as f:
        catalogo = json.load(f)

    backup = f"{RUTA}.bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy(RUTA, backup)
    print(f"[BACKUP] {backup}")

    catalogo.setdefault("tcs", {})
    agregados, actualizados = [], []
    for tc_id, config in NUEVOS.items():
        if tc_id in catalogo["tcs"]:
            actualizados.append(tc_id)
        else:
            agregados.append(tc_id)
        catalogo["tcs"][tc_id] = config

    with open(RUTA, "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=2)

    print(f"[OK] Agregados: {agregados}")
    print(f"[OK] Actualizados (ya existian): {actualizados}")
    print(f"[OK] Total TCs en catalogo: {len(catalogo['tcs'])}")


if __name__ == "__main__":
    main()
