# -*- coding: utf-8 -*-
"""
04_casos_bundle.py - Casos de prueba que salen de elegir bien los datos del mensaje (no hace falta crear RDA nuevos).

  sin_practitioner  TC 1258891 (HT 1242643): paciente CC 1037594346, cuyo RDA en QA no trae Practitioner en el Bundle.
                    Esperado en el log: aviso de que el Bundle no trae Practitioner, referencia desacoplada "#CC-71391945"
                    y el flujo continua.
  ips_encontrada    TC 1258886, ejemplo 1 (HT 1242641): paciente 1037600201 con la IPS 9100100196, que SI esta en su Bundle;
                    el gestor 860007336 NO esta. Esperado: EAPB e IPS COUPLED, gestor DECOUPLED.
  sin_referencias   Paciente 1037600201 como en la corrida anterior pero SIN las referencias gubernamentales en el mensaje
                    (subject, encounter, Composition, Practitioner). Esperado: el ms las resuelve y las rellena.

Cada caso publica 1 mensaje en Pub/Sub (QA) y guarda el log de rda-medications-ms de su ventana.
Por defecto solo muestra el plan; con --ejecutar publica.

Uso (en la carpeta del paquete, despues de  . .\\00_preparar.ps1 ):
  py 04_casos_bundle.py                       # plan, no publica nada
  py 04_casos_bundle.py --ejecutar            # los 3 casos (~3 min)
  py 04_casos_bundle.py --ejecutar --caso sin_practitioner [--espera 40]
Salida: output/04_casos_bundle/<fecha_hora>/<caso>/  (publicacion.json, recurso_enviado.json, log_del_mensaje.txt,
        lineas_clave.txt, resumen.txt)  y log_completo.txt. Luego:  .\\03_empaquetar.ps1
No imprime ni guarda el token.
"""
import copy
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import date, datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.abspath(__file__))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)

KUBECTL = ["kubectl", "logs", "-f", "deployment/rda-medications-ms", "-n", "interoperabilidad",
           "-c", "relevant-microservices", "--timestamps", "--since=1m"]
ESPERA = int(sys.argv[sys.argv.index("--espera") + 1]) if "--espera" in sys.argv else 40
SOLO = sys.argv[sys.argv.index("--caso") + 1] if "--caso" in sys.argv else None
CLAVES = ("Practitioner", "Encounter", "Patient", "Organization", "built", "government", "Notifying", "Failed message",
          "Composition", "invalid reference", "normaliz")


# Fechas de fin ya usadas contra el Ministerio (409 si se repite medicamento+paciente+farmacia+EAPB+fechas): 2026-09-29 (corrida del 2026-11-25)
USADAS = {(date(2026, 9, 26), 3), (date(2026, 9, 26), 15)}  # 09-29 y 10-11 (sin_referencias del 2026-11-26)


def base():
    return json.load(open(os.path.join("handoff", "herramientas_sesion", "recurso_luis.json"), encoding="utf-8"))


def unico(r, sufijo, fin_base, dias):
    """id/versionId nuevos (dedup del ms) y validityPeriod.end distinto en cada corrida (dedup del Ministerio)."""
    r["id"] = str(uuid.uuid4())
    r["meta"]["versionId"] = f"QA-{int(time.time())}"
    r["identifier"] = [{"system": "https://saludweb.com", "value": f"QA-{sufijo}-{time.strftime('%Y%m%d%H%M%S')}"}]
    n = int(time.time()) % dias
    while (fin_base, n) in USADAS:  # nunca repetir la fecha de fin dentro de una corrida
        n = (n + 1) % dias
    USADAS.add((fin_base, n))
    fin_d = fin_base + timedelta(days=n)
    # El Ministerio rechaza (400 err-000) si authoredOn..fin supera 90 dias: no dejar que pase
    ini_d = date.fromisoformat(r["authoredOn"])
    assert (fin_d - ini_d).days <= 90, f"ventana de {(fin_d - ini_d).days} dias (> 90): {ini_d}..{fin_d}"
    fin = fin_d.isoformat()
    r["dispenseRequest"]["validityPeriod"]["end"] = fin
    return fin


def quitar_refs_gubernamentales(r):
    r["subject"].pop("reference", None)
    r.pop("encounter", None)
    r["supportingInformation"] = [s for s in r["supportingInformation"] if s.get("id") != "ReferenceRDA"]
    for s in r["supportingInformation"]:
        if s.get("id") == "PrescriberPractitioner":
            s.pop("reference", None)


def caso_sin_practitioner():
    r = base()
    quitar_refs_gubernamentales(r)
    r["subject"]["identifier"]["value"] = "1037594346"
    r["subject"]["display"] = "PACIENTE DE PRUEBA QA"
    r["authoredOn"] = "2026-01-02"  # los RDA de este paciente son del 2026-01-04 y 2026-01-23
    fin = unico(r, "SIN-PRACTITIONER", date(2026, 2, 1), 58)
    ips = next(s for s in r["supportingInformation"] if s["id"] == "CareDeliveryOrganization")
    ips["reference"] = "#0500111628"  # IPS que trae el Bundle de este paciente
    ips["identifier"]["value"] = "0500111628"
    return r, f"paciente CC 1037594346; authoredOn 2026-01-02 a {fin}; IPS 0500111628; prescriptor CC 71391945 sin referencia; sin referencias gubernamentales"


def caso_ips_encontrada():
    r = base()
    fin = unico(r, "IPS-ENCONTRADA", date(2026, 9, 26), 24)
    ips = next(s for s in r["supportingInformation"] if s["id"] == "CareDeliveryOrganization")
    ips["reference"] = "#9100100196"  # IPS que SI esta en el Bundle del paciente 1037600201
    ips["identifier"]["value"] = "9100100196"
    return r, f"paciente 1037600201; IPS 9100100196 (esta en el Bundle); gestor NIT 860007336 (no esta); validityPeriod.end {fin}"


def caso_sin_referencias():
    r = base()
    quitar_refs_gubernamentales(r)
    fin = unico(r, "SIN-REFS", date(2026, 9, 26), 24)
    return r, f"paciente 1037600201; sin subject.reference, encounter, Composition ni Practitioner.reference; validityPeriod.end {fin}"


def caso_cedula_mala():
    """Paciente cuyo documento no existe en el Healthcare: el Composition no devuelve nada y todo sale desacoplado."""
    r = base()
    quitar_refs_gubernamentales(r)
    fin = unico(r, "CEDULA-MALA", date(2026, 9, 26), 24)
    r["subject"]["identifier"]["value"] = "9999000111"
    r["subject"]["display"] = "PACIENTE INEXISTENTE QA"
    return r, f"paciente CC 9999000111 (no existe en el store); sin referencias gubernamentales; validityPeriod.end {fin}"


CASOS = [("cedula_mala", "Cedula inexistente: sin Bundle, todo desacoplado (TC 1303660, 1337761/62, 1324031, 1258882/85, 1258892, 1303659, 1258900)",
          caso_cedula_mala),
         ("sin_practitioner", "TC 1258891 - Bundle sin Practitioner", caso_sin_practitioner),
         ("ips_encontrada", "TC 1258886 ejemplo 1 - EAPB e IPS encontradas, gestor faltante", caso_ips_encontrada),
         ("sin_referencias", "Mensaje sin referencias gubernamentales (TC 1258881, 1258890, 1303658)", caso_sin_referencias)]


def _ts(l):
    try:
        return datetime.strptime(l[:26], "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def plan():
    print("[PLAN - no se publica nada]\n")
    for nombre, titulo, fn in CASOS:
        if SOLO and nombre != SOLO:
            continue
        r, desc = fn()
        print(f"{nombre}: {titulo}\n   {desc}\n   id={r['id']} versionId={r['meta']['versionId']}\n")
    print("Para ejecutar:  py 04_casos_bundle.py --ejecutar   (requiere GCP_TOKEN: . .\\00_preparar.ps1)")


def main():
    if "--ejecutar" not in sys.argv:
        return plan()
    if not os.environ.get("GCP_TOKEN"):
        raise SystemExit("[ERROR] Falta GCP_TOKEN. Ejecuta primero:  . .\\00_preparar.ps1   (con el punto inicial). No se publico nada.")
    import e2e_pubsub_rda as ps
    out = os.path.join("output", "04_casos_bundle", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ruta_log = os.path.join(out, "log_completo.txt")
    flog = open(ruta_log, "w", encoding="utf-8")
    kube = subprocess.Popen(KUBECTL, stdout=flog, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    time.sleep(5)
    if kube.poll() is not None:
        flog.close()
        raise SystemExit(f"[ERROR] kubectl logs termino de inmediato (revisa acceso/VPN/credenciales): {open(ruta_log, encoding='utf-8').read()[:300]}")
    corridas = []
    try:
        for nombre, titulo, fn in CASOS:
            if SOLO and nombre != SOLO:
                continue
            r, desc = fn()
            attrs = ps.atributos("MedicationRequest", r["meta"]["versionId"]) | {"origen": f"QA-casos bundle {nombre}"}
            pub = ps.publicar(json.dumps(r, ensure_ascii=False).encode("utf-8"), attrs)
            pub.pop("data", None)
            carpeta = os.path.join(out, nombre)
            os.makedirs(carpeta, exist_ok=True)
            json.dump(r, open(os.path.join(carpeta, "recurso_enviado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            json.dump({**pub, "caso": nombre, "titulo": titulo, "datos": desc}, open(os.path.join(carpeta, "publicacion.json"), "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
            desde = datetime.strptime(pub["publicado_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - timedelta(seconds=2)
            print(f"[{nombre}] publicado messageId={pub['messageId']} a las {pub['publicado_cot']} COT. Esperando {ESPERA}s...", flush=True)
            time.sleep(ESPERA)
            corridas.append((nombre, pub, carpeta, desde, datetime.now(timezone.utc)))
    finally:
        time.sleep(3)
        kube.terminate()
        flog.close()

    todas = open(ruta_log, encoding="utf-8").read().splitlines()
    for nombre, pub, carpeta, desde, hasta in corridas:
        ls = [l for l in todas if desde <= _ts(l) <= hasta]
        open(os.path.join(carpeta, "log_del_mensaje.txt"), "w", encoding="utf-8").write("\n".join(ls) + "\n")
        clave = [l.split("[MEDICATIONS] ", 1)[-1][:300] for l in ls
                 if any(k in l for k in CLAVES) and "resource={" not in l and "payload: mode" not in l]
        open(os.path.join(carpeta, "lineas_clave.txt"), "w", encoding="utf-8").write("\n".join(clave) + "\n")
        r = subprocess.run([sys.executable, "analizar_log_rda.py", os.path.join(carpeta, "log_del_mensaje.txt"), "--mensaje", pub["messageId"]],
                           capture_output=True, text=True, encoding="utf-8")
        open(os.path.join(carpeta, "resumen.txt"), "w", encoding="utf-8").write(r.stdout or r.stderr)
        print(f"\n===== {nombre} · messageId {pub['messageId']} · {len(ls)} líneas de log =====")
        print(r.stdout or r.stderr)
        if not ls:
            print("[AVISO] Sin líneas en la ventana: ver LEEME, 'Varios pods'.")
    print(f"\nEnviar la carpeta (con .\\03_empaquetar.ps1): {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
