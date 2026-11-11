"""
Pruebas complementarias de los proxies Apigee de RDA Medicamentos.

1. HT 1242690 (token Entra ID, sin servicio expuesto): prueba indirecta. Se envía un Authorization Bearer falso
   al proxy; si el proxy responde 200 con datos del Ministerio, Apigee ignora la credencial del cliente y aplica
   el token OAuth2 que obtiene internamente de Entra ID.
2. Contrato de errores del swagger (405, 415) en los proxies del Ministerio.

Requiere $env:RDA_APIKEY_MINSALUD. El apikey NUNCA se guarda en la evidencia.
"""
import json
import os
import time
from datetime import datetime

import requests

BASE = "https://api.labsura.com/interoperability/v1"
COMPOSITION = "283d9755-736e-4a43-b235-e594a5ae009c"
BEARER_FALSO = "Bearer QA.token-falso.no-emitido-por-entra-id"


def llamar(nombre, metodo, ruta, extra_headers=None, body=None, content_type="application/json"):
    h = {"x-apikey": os.environ["RDA_APIKEY_MINSALUD"], "Accept": "application/json"}
    if body is not None:
        h["Content-Type"] = content_type
    h.update(extra_headers or {})
    t = datetime.now()
    r = requests.request(metodo, BASE + ruta, headers=h, data=body, timeout=120)
    try:
        cuerpo = r.json()
    except ValueError:
        cuerpo = r.text
    tipo = cuerpo.get("resourceType") if isinstance(cuerpo, dict) else None
    print(f"{nombre} -> HTTP {r.status_code} · {tipo or ' '.join(str(cuerpo).split())[:160]}")
    return {"caso": nombre, "hora_cot": t.strftime("%Y-%m-%d %H:%M:%S"), "metodo": metodo, "url": BASE + ruta,
            "headers_enviados": {k: ("***" if k == "x-apikey" else v) for k, v in h.items()},
            "status": r.status_code, "ms": int(r.elapsed.total_seconds() * 1000),
            "response_headers": {k: v for k, v in r.headers.items() if k.lower() in ("content-type", "x-request-id", "x-correlation-id")},
            "response": cuerpo if tipo != "Bundle" else {"resourceType": "Bundle", "type": cuerpo.get("type"),
                                                          "entries": len(cuerpo.get("entry", []))}}


def main():
    parametros = json.dumps({"resourceType": "Parameters", "parameter": [
        {"name": "eapb", "valueString": "EPS010"},
        {"name": "authoredOn", "part": [{"name": "start", "valueString": "2026-01-01"}, {"name": "end", "valueString": "2026-03-31"}]},
        {"name": "identifier", "part": [{"name": "type", "valueString": "CC"}, {"name": "value", "valueString": ""}]},
        {"name": "reason", "valueString": "Consulta de prescripciones RDA por EAPB"}]})
    token = [
        llamar("Token 1. $document sin Authorization (Apigee obtiene el token)", "GET", f"/composition/{COMPOSITION}/document"),
        llamar("Token 2. $document con Authorization Bearer FALSO", "GET", f"/composition/{COMPOSITION}/document",
               {"Authorization": BEARER_FALSO}),
        llamar("Token 3. $consultar-rda con Authorization Bearer FALSO", "POST", "/composition/prescripcion",
               {"Authorization": BEARER_FALSO}, parametros),
    ]
    contrato = [
        llamar("Contrato 405. DELETE sobre $document", "DELETE", f"/composition/{COMPOSITION}/document"),
        llamar("Contrato 405. GET sobre $consultar-rda (solo POST)", "GET", "/composition/prescripcion"),
        llamar("Contrato 415. $consultar-rda con Content-Type text/plain", "POST", "/composition/prescripcion",
               body=parametros, content_type="text/plain"),
        llamar("Contrato 415. $enviar-direccionamiento con Content-Type text/plain", "POST", "/medication/addressing",
               body="{}", content_type="text/plain"),
    ]
    out = os.path.join("output", "HT_1242690", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    json.dump({"token_indirecto": token, "contrato_errores": contrato}, open(os.path.join(out, "pruebas_token_contrato.json"),
              "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Evidencia:", out)


if __name__ == "__main__":
    main()
