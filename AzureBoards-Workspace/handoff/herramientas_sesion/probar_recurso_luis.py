"""Publica en Pub/Sub el MedicationRequestAddressing que pasó Luis (con id/versionId nuevos) y captura el log del ms."""
import json
import os
import subprocess
import sys
import time
import uuid

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))  # raíz del workspace
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
import e2e_pubsub_rda as ps  # noqa: E402

KUBECTL = ["kubectl", "logs", "-f", "deployment/rda-medications-ms", "-n", "interoperabilidad",
           "-c", "relevant-microservices", "--timestamps", "--since=1m"]
ESPERA = int(sys.argv[1]) if len(sys.argv) > 1 else 60

recurso = json.load(open(os.path.join(os.path.dirname(__file__), "recurso_luis.json"), encoding="utf-8"))
recurso["id"] = str(uuid.uuid4())
recurso["meta"]["versionId"] = f"QA-{int(time.time())}"

out = os.path.join("output", "RDA_composition_datos_luis", time.strftime("%Y%m%d_%H%M%S"))
os.makedirs(out, exist_ok=True)
json.dump(recurso, open(os.path.join(out, "recurso_enviado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
ruta_log = os.path.join(out, f"log_rda_medications_{time.strftime('%Y%m%d')}.txt")
flog = open(ruta_log, "w", encoding="utf-8")
kube = subprocess.Popen(KUBECTL, stdout=flog, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
time.sleep(5)
try:
    attrs = ps.atributos("MedicationRequest", recurso["meta"]["versionId"]) | {"origen": "QA-prueba datos Luis Composition"}
    pub = ps.publicar(json.dumps(recurso, ensure_ascii=False).encode("utf-8"), attrs)
    print(f"publicado messageId={pub['messageId']} id={recurso['id']} {pub['publicado_cot']} COT; esperando {ESPERA}s", flush=True)
    time.sleep(ESPERA)
finally:
    kube.terminate()
    flog.close()

print("carpeta:", out)
for l in open(ruta_log, encoding="utf-8"):
    if "[MEDICATIONS]" in l or "TECH-" in l or "errors" in l:
        print(l.rstrip()[:400])
