"""Prueba la hipótesis del 400 TECH-001: body igual al del micro vs body con lastUpdated y humanuser.
El apikey se lee del pod en memoria; no se imprime ni se guarda."""
import json
import os
import subprocess
import time

import requests

URL = "https://api.labsura.com/interoperability/v1/composition/prescripcion"
KUBE = ["kubectl", "exec", "deployment/rda-medications-ms", "-n", "interoperabilidad", "-c",
        "relevant-microservices", "--", "cat", "/var/secrets/medications_apikey"]

apikey = subprocess.run(KUBE, capture_output=True, text=True, check=True).stdout.strip()
print("apikey leído del pod:", "sí" if apikey else "NO", f"({len(apikey)} caracteres)")
H = {"x-apikey": apikey, "Accept": "application/json", "Content-Type": "application/json"}


def body(last_start, last_end, humanuser=None, start="2026-07-22", end="2026-09-29"):
    p = [
        {"name": "eapb", "valueString": "EPS010"},
        {"name": "authoredOn", "part": [{"name": "start", "valueString": start}, {"name": "end", "valueString": end}]},
        {"name": "identifier", "part": [{"name": "type", "valueString": "CC"}, {"name": "value", "valueString": "1037600201"}]},
        {"name": "lastUpdated", "part": [{"name": "start", "valueString": last_start}, {"name": "end", "valueString": last_end}]},
        {"name": "reason", "valueString": "Consulta de prescripciones RDA por EAPB"},
    ]
    if humanuser:
        p.append({"name": "humanuser", "valueString": humanuser})
    return {"resourceType": "Parameters", "parameter": p}


CASOS = [
    ("1. Igual al micro: lastUpdated vacío, sin humanuser", body("", "")),
    ("2. lastUpdated con fechas, sin humanuser", body("2024-01-01", "2026-12-31")),
    ("3. lastUpdated con fechas + humanuser", body("2024-01-01", "2026-12-31", "QA-afcontreras")),
]

out = os.path.join(r"C:\Sura\AzureBoards-Workspace\output", "RDA_composition_hipotesis", time.strftime("%Y%m%d_%H%M%S"))
os.makedirs(out, exist_ok=True)
resumen = []
for nombre, b in CASOS:
    r = requests.post(URL, headers=H, json=b, timeout=60)
    texto = r.text
    print(f"\n{nombre}\n   HTTP {r.status_code} · {len(texto)} bytes · {texto[:300]}")
    resumen.append({"caso": nombre, "request_body": b, "status": r.status_code, "response": texto[:5000]})
json.dump(resumen, open(os.path.join(out, "resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\nEvidencia (sin apikey):", out)
