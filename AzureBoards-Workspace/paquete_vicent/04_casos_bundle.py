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

  reintento         TC 1258901 (HT 1242646) y TC 1303657 (HT 1281924): reintentos ante falla transitoria. NO corre con --ejecutar a secas:
                    se pide con --caso reintento, ESPERA 240 s por defecto, y solo tiene sentido si desarrollo activo la falla antes.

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
SOLO = sys.argv[sys.argv.index("--caso") + 1] if "--caso" in sys.argv else None
# El caso 'reintento' necesita una ventana mas larga (reintentos con espera entre intentos); el resto, 40 s.
ESPERA = int(sys.argv[sys.argv.index("--espera") + 1]) if "--espera" in sys.argv else (240 if SOLO == "reintento" else 40)
CLAVES = ("Practitioner", "Encounter", "Patient", "Organization", "built", "government", "Notifying", "Failed message",
          "Composition", "invalid reference", "normaliz", "etry", "ttempt", "imeout", "status=5", "status=429", "failed topic", "dead")
# Palabras que delatan un reintento o una falla transitoria (para el resumen de 'reintentos.txt')
CLAVES_REINTENTO = ("etry", "ttempt", "imeout", "status=5", "status=429", "503", "429", "failed topic", "Failed message", "dead", "Notifying")


# Fechas de fin ya usadas contra el Ministerio (409 si se repite medicamento+paciente+farmacia+EAPB+fechas): 2026-09-29 (corrida del 2026-11-25)
USADAS = {(date(2026, 9, 26), 3), (date(2026, 9, 26), 15), (date(2026, 9, 26), 22)}  # 09-29, 10-11 y 10-18 ya usadas con el paciente 1037600201


def base():
    return json.load(open(os.path.join("handoff", "herramientas_sesion", "recurso_luis.json"), encoding="utf-8"))


def sin_referencias_resueltas(r):
    """Deja el mensaje como lo manda SaludWeb (ejemplo de Carolina): solo identificadores, NINGUNA 'reference' (ni Patient/, Practitioner/,
    Organization/, Encounter/, Composition/ ni las '#' internas). Asi lo que el ms devuelva acoplado lo resolvio el ms, no vino en el mensaje."""
    def limpiar(o):
        if isinstance(o, dict):
            o.pop("reference", None)
            for v in o.values():
                limpiar(v)
        elif isinstance(o, list):
            for v in o:
                limpiar(v)
    r.pop("encounter", None)
    r["supportingInformation"] = [x for x in r["supportingInformation"] if x.get("id") != "ReferenceRDA"]
    limpiar(r)
    r["meta"]["profile"] = ["http://fhir.sura.com.co/rda/StructureDefinition/MedicationRequestAddressingRDA"]
    return r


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


def caso_base_limpia():
    r = sin_referencias_resueltas(base())
    fin = unico(r, "BASE-LIMPIA", date(2026, 9, 26), 24)
    return r, f"paciente 1037600201; mensaje como lo manda SaludWeb (cero 'reference'); validityPeriod.end {fin}"


def caso_cedula_propia():
    r = sin_referencias_resueltas(base())
    fin = unico(r, "CEDULA-PROPIA", date(2026, 9, 26), 24)
    r["subject"]["identifier"]["value"] = "1040046069"
    r["subject"]["display"] = "PACIENTE DE PRUEBA QA"
    return r, f"paciente CC 1040046069 (sin registro en el Gobierno); cero 'reference'; validityPeriod.end {fin}"


def caso_cedula_ceros():
    r = sin_referencias_resueltas(base())
    fin = unico(r, "CEDULA-CEROS", date(2026, 9, 26), 24)
    r["subject"]["identifier"]["value"] = "000000"
    r["subject"]["display"] = "PACIENTE DE PRUEBA QA"
    return r, f"paciente CC 000000 (TC 1258900); cero 'reference'; validityPeriod.end {fin}"


def caso_reintento():
    """Mensaje limpio con RDA (paciente 1037600201): el ms recorre Composition, detalle del RDA y envio al Ministerio.
    Solo prueba los reintentos si, ANTES de publicar, el equipo de desarrollo dejo activa la falla transitoria (5xx/timeout/429)."""
    r = sin_referencias_resueltas(base())
    fin = unico(r, "REINTENTO", date(2026, 9, 26), 24)
    return r, f"paciente 1037600201; mensaje como lo manda SaludWeb; falla transitoria activada por desarrollo antes de publicar; validityPeriod.end {fin}"


def caso_tipo_doc_nulo():
    """TC 1346387: mensaje como lo manda SaludWeb pero con el tipo de documento del paciente nulo (no se puede armar #tipoDocumento-numeroDocumento)."""
    r = sin_referencias_resueltas(base())
    fin = unico(r, "TIPO-DOC-NULO", date(2026, 9, 26), 24)
    r["subject"]["identifier"].pop("type", None)
    return r, f"paciente 1037600201 con subject.identifier.type ausente; cero 'reference'; validityPeriod.end {fin}"


def caso_nit_vacio():
    """TC 1346387: mensaje como lo manda SaludWeb pero con el NIT del gestor farmaceutico vacio (no se puede armar #GFA-NIT)."""
    r = sin_referencias_resueltas(base())
    fin = unico(r, "NIT-VACIO", date(2026, 9, 26), 24)
    r["dispenseRequest"]["performer"]["identifier"]["value"] = ""
    return r, f"paciente 1037600201 con dispenseRequest.performer.identifier.value vacio; cero 'reference'; validityPeriod.end {fin}"


CASOS = [("base_limpia", "Mensaje como lo manda SaludWeb, paciente 1037600201: todo lo acoplado lo resolvio el ms (refuerza TC 1258886, 1258881, 1258890, 1303658)", caso_base_limpia),
         ("cedula_propia", "Cedula 1040046069 sin registro en el Gobierno (TC 1337761, 1324031 y los de 'Bundle no disponible')", caso_cedula_propia),
         ("cedula_ceros", "Cedula 000000 (TC 1258900, rechazo del Ministerio)", caso_cedula_ceros),
         ("cedula_mala", "Cedula inexistente: sin Bundle, todo desacoplado (TC 1303660, 1337761/62, 1324031, 1258882/85, 1258892, 1303659, 1258900)",
          caso_cedula_mala),
         ("sin_practitioner", "TC 1258891 - Bundle sin Practitioner", caso_sin_practitioner),
         ("ips_encontrada", "TC 1258886 ejemplo 1 - EAPB e IPS encontradas, gestor faltante", caso_ips_encontrada),
         ("sin_referencias", "Mensaje sin referencias gubernamentales (TC 1258881, 1258890, 1303658)", caso_sin_referencias),
         ("reintento", "SOLO con la falla transitoria activada: reintentos y cola de fallidos (TC 1258901 envio al Ministerio; TC 1303657 detalle del RDA)",
          caso_reintento)]
def caso_todo_acoplado():
    """HT 1242645: mensaje como lo manda SaludWeb pero con la IPS (9100100196) y el numero de la prescripcion original (ORD-123) que SI
    estan en el Bundle real del paciente 1037600201. El gestor 860007336 sigue sin estar en el Bundle (el Gobierno no lo devuelve)."""
    r = sin_referencias_resueltas(base())
    fin = unico(r, "TODO-ACOPLADO", date(2026, 9, 26), 24)
    ips = next(s for s in r["supportingInformation"] if s["id"] == "CareDeliveryOrganization")
    ips["reference"] = "#9100100196"
    ips["identifier"]["value"] = "9100100196"
    for b in r.get("basedOn", []):
        b["identifier"]["value"] = "ORD-123"
    r["groupIdentifier"]["value"] = "ORD-123"
    return r, f"paciente 1037600201; IPS 9100100196 y prescripcion original ORD-123 (estan en el Bundle); gestor 860007336 (no esta); validityPeriod.end {fin}"


def caso_no_direccionamiento():
    """HT 1242766 (prueba a ciegas): mensaje como lo manda SaludWeb pero con doNotPerform = true y un statusReason.
    No se sabe si el micro procesa este evento por el mismo topico; este caso solo lo publica y deja el log para analizarlo."""
    r = sin_referencias_resueltas(base())
    fin = unico(r, "NO-DIRECCION", date(2026, 9, 26), 24)
    r["doNotPerform"] = True
    r["status"] = "stopped"
    r["statusReason"] = {"coding": [{"system": "https://fhir.minsalud.gov.co/rda/CodeSystem/MipresCausasNoDireccionamiento",
                                     "code": "ND07", "display": "Prescripción anulada o sustituida"}]}
    return r, f"paciente 1037600201; status stopped, doNotPerform = true y statusReason ND07 (HT 1242766); validityPeriod.end {fin}"


def caso_no_direccionamiento_acoplado():
    """HT 1242766, escenario 1: como no_direccionamiento pero con la IPS y la prescripcion original que SI estan en el Bundle.
    Para que salga acoplado hay que activar el escenario 'detalle-completo' del simulador (Bundle con gestor, IPS y prescripcion)."""
    r, _ = caso_todo_acoplado()
    fin = unico(r, "NO-DIR-ACOPLADO", date(2026, 9, 26), 24)
    r["doNotPerform"] = True
    r["status"] = "stopped"
    r["statusReason"] = {"coding": [{"system": "https://fhir.minsalud.gov.co/rda/CodeSystem/MipresCausasNoDireccionamiento",
                                     "code": "ND07", "display": "Prescripción anulada o sustituida"}]}
    return r, f"paciente 1037600201; IPS 9100100196, prescripcion ORD-123, status stopped, doNotPerform = true y ND07 (HT 1242766, escenario 1); validityPeriod.end {fin}"


CASOS += [("no_direccionamiento_acoplado", "HT 1242766 - No Direccionamiento con todas las referencias en el Bundle (simulador detalle-completo)",
           caso_no_direccionamiento_acoplado)]

def caso_recurso_store():
    """HT 1242648 (reintentos): publica el MedicationRequest que YA existe en el store intermedio (id 594c3c72-...), con el mismo id
    y un versionId nuevo (el micro deduplica por id+versionId). Asi el gestor de reintentos lo encuentra en el store al reprocesar.
    No usa unico(): cambiar el id haria que el store devolviera 404."""
    r = json.load(open(os.path.join("handoff", "herramientas_sesion", "recurso_store_594c3c72.json"), encoding="utf-8"))
    r["meta"]["versionId"] = f"QA-{int(time.time())}"
    return r, f"recurso que existe en el store (id {r['id']}), versionId nuevo {r['meta']['versionId']}; paciente 1037600201"


CASOS += [("recurso_store", "HT 1242648 - recurso presente en el store, para probar el ciclo del gestor de reintentos", caso_recurso_store)]

CASOS += [("tipo_doc_nulo", "TC 1346387 - tipo de documento del paciente nulo", caso_tipo_doc_nulo),
          ("nit_vacio", "TC 1346387 - NIT del gestor farmaceutico vacio", caso_nit_vacio),
          ("todo_acoplado", "HT 1242645 - IPS y prescripcion original que SI estan en el Bundle real (gestor faltante)", caso_todo_acoplado),
          ("no_direccionamiento", "HT 1242766 - No Direccionamiento (doNotPerform = true), prueba a ciegas", caso_no_direccionamiento)]
SOLO_EXPLICITOS = {"reintento", "tipo_doc_nulo", "nit_vacio", "todo_acoplado", "no_direccionamiento", "no_direccionamiento_acoplado", "recurso_store"}  # no corren con  --ejecutar  a secas: hay que pedirlos con --caso


def _ts(l):
    try:
        return datetime.strptime(l[:26], "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)


def plan():
    print("[PLAN - no se publica nada]\n")
    for nombre, titulo, fn in CASOS:
        if (SOLO and nombre != SOLO) or (not SOLO and nombre in SOLO_EXPLICITOS):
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
            if (SOLO and nombre != SOLO) or (not SOLO and nombre in SOLO_EXPLICITOS):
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
        if nombre == "reintento":
            rei = [l.split("[MEDICATIONS] ", 1)[-1][:300] for l in ls if any(k in l for k in CLAVES_REINTENTO) and "resource={" not in l]
            cab = [f"Mensaje {pub['messageId']} publicado {pub['publicado_cot']} COT. Lineas de reintento/falla/notificacion en la ventana: {len(rei)}",
                   "Revisar: cuantos intentos hubo, la espera entre ellos, si al agotarlos hay 'Failed message'/cola de fallidos y si otros mensajes siguieron procesandose.", ""]
            open(os.path.join(carpeta, "reintentos.txt"), "w", encoding="utf-8").write("\n".join(cab + rei) + "\n")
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
