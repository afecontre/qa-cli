# -*- coding: utf-8 -*-
"""
01_flujo_completo.py - Publica UN mensaje de referencia en Pub/Sub y captura el log de rda-medications-ms.

Un solo mensaje recorre el flujo completo, asi que este log sirve de evidencia para estas HT:
  HT 1242639  Resolver Referencias a Recursos del Gobierno: Composition
  HT 1242640  Resolver Referencias Patient desde el Bundle del RDA
  HT 1242643  Resolver Referencias Practitioner desde el Bundle del RDA
  HT 1282949  Resolver Referencia al Encounter desde el Bundle del RDA
  HT 1242646  Construir y Enviar MedicationRequestAddresing desacoplado
(La HT 1242641 Organization se ejecuta con 02_organizacion_1242641.py.)

Requiere: $env:GCP_TOKEN (lo deja listo 00_preparar.ps1) y kubectl con acceso al namespace interoperabilidad.
Uso:   py 01_flujo_completo.py [--espera 90]
Salida: output/01_flujo_completo/<fecha_hora>/
  recurso_enviado.json   lo que se publico (id y versionId nuevos)
  publicacion.json       messageId y hora de publicacion
  log_completo.txt       todo lo que salio de kubectl logs durante la corrida
  log_del_mensaje.txt    solo las lineas desde la publicacion (esto es lo que hay que enviar)
  resumen.txt            que pasos del flujo aparecen en el log (no decide PASA/FALLA)
No imprime ni guarda el token. No escribe nada fuera de la carpeta output/.
"""
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.abspath(__file__))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
import e2e_pubsub_rda as ps  # noqa: E402

KUBECTL = ["kubectl", "logs", "-f", "deployment/rda-medications-ms", "-n", "interoperabilidad",
           "-c", "relevant-microservices", "--timestamps", "--since=1m"]
ESPERA = int(sys.argv[sys.argv.index("--espera") + 1]) if "--espera" in sys.argv else 90


def _ts(linea):
    try:
        return datetime.strptime(linea[:26], "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def main():
    if not os.environ.get("GCP_TOKEN"):
        raise SystemExit("[ERROR] Falta GCP_TOKEN. Ejecuta primero:  . .\\00_preparar.ps1   (con el punto inicial). No se publico nada.")
    recurso = json.load(open(os.path.join("handoff", "herramientas_sesion", "recurso_luis.json"), encoding="utf-8"))
    recurso["id"] = str(uuid.uuid4())  # el ms deduplica por resourceId + versionId
    recurso["meta"]["versionId"] = f"QA-{int(time.time())}"

    out = os.path.join("output", "01_flujo_completo", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    json.dump(recurso, open(os.path.join(out, "recurso_enviado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    ruta_log = os.path.join(out, "log_completo.txt")
    flog = open(ruta_log, "w", encoding="utf-8")
    kube = subprocess.Popen(KUBECTL, stdout=flog, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    time.sleep(5)
    if kube.poll() is not None:
        flog.close()
        raise SystemExit(f"[ERROR] kubectl logs termino de inmediato (revisa acceso/VPN/credenciales): {open(ruta_log, encoding='utf-8').read()[:300]}")
    try:
        attrs = ps.atributos("MedicationRequest", recurso["meta"]["versionId"]) | {"origen": "QA-flujo completo RDA"}
        pub = ps.publicar(json.dumps(recurso, ensure_ascii=False).encode("utf-8"), attrs)
        pub.pop("data", None)  # el body ya esta en recurso_enviado.json
        json.dump(pub, open(os.path.join(out, "publicacion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"Publicado messageId={pub['messageId']} a las {pub['publicado_cot']} COT. Esperando {ESPERA}s el procesamiento...", flush=True)
        time.sleep(ESPERA)
    finally:
        kube.terminate()
        flog.close()

    desde = datetime.strptime(pub["publicado_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - timedelta(seconds=2)
    todas = open(ruta_log, encoding="utf-8").read().splitlines()
    del_mensaje = [l for l in todas if _ts(l) >= desde]
    open(os.path.join(out, "log_del_mensaje.txt"), "w", encoding="utf-8").write("\n".join(del_mensaje) + "\n")

    r = subprocess.run([sys.executable, "analizar_log_rda.py", os.path.join(out, "log_del_mensaje.txt"), "--mensaje", pub["messageId"]],
                       capture_output=True, text=True, encoding="utf-8")
    resumen = r.stdout or r.stderr
    open(os.path.join(out, "resumen.txt"), "w", encoding="utf-8").write(resumen)
    print(resumen)
    print(f"Lineas de log del mensaje: {len(del_mensaje)}")
    if not del_mensaje:
        print("[AVISO] Sin lineas en la ventana: si el deployment tiene mas de 1 pod, el mensaje pudo procesarlo otro (ver LEEME, seccion 'Varios pods').")
    print(f"\nEnviar la carpeta: {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
