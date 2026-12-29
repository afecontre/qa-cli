# -*- coding: utf-8 -*-
"""
analizar_log_rda.py - Resume el flujo de rda-medications-ms a partir de un log EXPORTADO (texto), sin red ni GCP.

Uso:
  py analizar_log_rda.py <archivo_log.txt>                      # un resumen por cada mensaje de Pub/Sub del log
  py analizar_log_rda.py <archivo_log.txt> --mensaje <messageId>
  py analizar_log_rda.py <archivo_log.txt> --json salida.json   # ademas guarda el resumen

Solo LEE el log: no publica, no llama a ADO. No imprime los payloads (las lineas 'payload'/'resource' llevan el body).
Reporta "observado" o "no aparece": NO decide PASA/FALLA. Esa decision se toma contra el criterio de cada HT.
Un log pegado desde una captura (lineas cortadas) da un resumen parcial: pedir el log en texto.
"""
import json
import re
import sys

# (clave, HT, texto a buscar, regex opcional para extraer datos)
PASOS = [
    ("recibido", "Flujo", "Message received from Pub/Sub", r"subscriptionId=(?P<suscripcion>\S+?),"),
    ("normalizado", "Flujo", "MedicationRequest normalized", None),
    ("consulta_composition", "1242639", "Consulting prescription composition",
     r"eapb=(?P<eapb>\S+?), identifierType=(?P<tipo>\S+?), identifierValue=(?P<valor>\S+)"),
    ("seleccion_composition", "1242639", "Composition selection parameters",
     r"candidatesFound=(?P<candidatos>\d+), selectedId=(?P<seleccionado>[\w-]+)"),
    ("composition_fallo", "1242639", "Composition request failed", r"status=(?P<status>\d+)(?: (?P<codigo>TECH-\d+))?"),
    ("composition_resuelto", "1242639", "Prescription composition resolved",
     r"status=(?P<status>\w+), compositionId=(?P<composition>[\w-]+)"),
    ("detalle_composition", "1242639", "Composition detail processed",
     r"compositionId=(?P<composition>[\w-]+), documentAvailable=(?P<documento>\w+)"),
    ("detalle_parcial", "1242639", "Composition detail is partially resolved", None),
    ("patient", "1242640", "Patient resolved from RDA Bundle", r"patientId=(?P<patient>[\w-]+)"),
    ("organization", "1242641", "Organization references resolved", None),
    ("practitioner", "1242643", "Practitioner resolved from RDA Bundle", r"practitionerId=(?P<practitioner>[\w-]+)"),
    ("encounter", "Otro", "Encounter resolved from RDA Bundle", r"encounterId=(?P<encounter>[\w-]+)"),
    ("prescripcion_original", "Otro", "Original prescription resolved from RDA Bundle", None),
    ("construido", "Flujo", "MedicationRequestAddressing built", r"mode=(?P<modo>\w+)"),
    ("envio_gobierno", "Flujo", "Sending MedicationRequestAddressing to government", r"mode=(?P<modo>\w+), path=(?P<ruta>\S+)"),
    ("respuesta_gobierno", "Flujo", "by government: status=", r"(?P<veredicto>accepted|rejected|sent)? ?by government: status=(?P<status>\d+)"),
    ("notifica_saludweb", "Flujo", "Notifying SaludWeb", r"outcome=(?P<resultado>\w+)"),
    ("publicado_fallidos", "Flujo", "Failed message published", r"topic=(?P<topico>\S+?),"),
    ("error_conexion", "Fallas", "The connection observed an error", r"(?P<excepcion>\w+Exception): (?P<detalle>[^\n]+)"),
    ("error_tecnico", "Fallas", "GlobalErrorHandler", r'"message":"(?P<mensaje>[^"]+)".*?Request to (?P<metodo>[A-Z]+) (?P<url>\S+?) \['),
    ("gestor_errores", "Fallas", "Enviando comando: errores.recuperables", r"a la app: (?P<app>\S+)"),
    ("ack", "Flujo", "Message processed and ACK sent", None),
]
# Cuantas veces aparece cada evento en el mensaje: sirve para contar intentos y reintentos (criterio de las HT: 3 reintentos)
CONTEOS = [("consultas_composition", "Consulting prescription composition"),
           ("errores_de_conexion", "The connection observed an error"),
           ("errores_tecnicos", "GlobalErrorHandler"),
           ("envios_al_gobierno", "Sending MedicationRequestAddressing to government"),
           ("envios_al_gestor_de_errores", "Enviando comando: errores.recuperables")]
AVISOS = ["Resource has invalid reference"]
# El id del mensaje de Pub/Sub es solo numerico: no confundirlo con ids internos tipo 9555bb15-... (correlationId)
RE_MSG = re.compile(r"messageId=(\d+)(?![\w-])")
RE_SLICE = re.compile(r"ReferenceResolution\[slice=(\w+), status=(\w+), reference=([^,\]]*)")


def leer(ruta):
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return open(ruta, encoding=enc).read().splitlines()
        except (UnicodeError, UnicodeDecodeError):
            continue
    raise SystemExit(f"[ERROR] No se pudo leer {ruta}")


def partir_por_mensaje(lineas):
    """Agrupa por messageId: avisos previos sin id (invalid reference) se pegan al mensaje que los sigue."""
    bloques, actual, pend = {}, None, []
    for l in lineas:
        m = RE_MSG.search(l)
        if "Message received from Pub/Sub" in l and m:
            actual = m.group(1)
            bloques[actual] = pend + [l]
            pend = []
        elif actual and (not m or m.group(1) == actual):
            bloques[actual].append(l)
            if "Message processed and ACK sent" in l:
                actual = None
        elif not actual and any(a in l for a in AVISOS):
            pend.append(l)
    return bloques


def resumir(mid, lineas):
    res = {"messageId": mid, "pasos": [], "avisos": [l.strip()[-120:] for l in lineas if any(a in l for a in AVISOS)]}
    for clave, ht, texto, rx in PASOS:
        l = next((x for x in lineas if texto in x), None)
        datos = {}
        if l and rx:
            m = re.search(rx, l)
            datos = {k: v for k, v in (m.groupdict().items() if m else []) if v}
        if clave == "organization" and l:
            datos = {f"{s}": f"{st} {ref}" for s, st, ref in RE_SLICE.findall(l)}
            b = re.search(r"bundleAvailable=(\w+)", l)
            if b:
                datos["bundleAvailable"] = b.group(1)
        res["pasos"].append({"paso": clave, "ht": ht, "observado": bool(l), "datos": datos})
    res["conteos"] = {k: sum(1 for x in lineas if t in x) for k, t in CONTEOS}
    # Espera entre intentos: diferencia entre las horas de las lineas de consulta/error repetidas (solo informativo)
    res["horas_errores_de_conexion"] = [x[:30] for x in lineas if "The connection observed an error" in x]
    return res


def imprimir(res):
    print(f"\n=== messageId {res['messageId']} ===")
    for p in res["pasos"]:
        d = ", ".join(f"{k}={v}" for k, v in p["datos"].items())
        print(f"  [{p['ht']:<7}] {p['paso']:<24} {'observado' if p['observado'] else 'NO APARECE':<11} {d}")
    c = res.get("conteos", {})
    if any(c.values()):
        print("  [Conteos] " + ", ".join(f"{k}={v}" for k, v in c.items()))
    for a in res["avisos"]:
        print(f"  [aviso ] {a}")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    lineas = leer(sys.argv[1])
    bloques = partir_por_mensaje(lineas)
    if "--mensaje" in sys.argv:
        mid = sys.argv[sys.argv.index("--mensaje") + 1]
        bloques = {mid: bloques[mid]} if mid in bloques else {}
    if not bloques:
        raise SystemExit("[AVISO] No se encontro ningun 'Message received from Pub/Sub' con messageId en el log.")
    resumenes = [resumir(mid, ls) for mid, ls in bloques.items()]
    for r in resumenes:
        imprimir(r)
    if "--json" in sys.argv:
        ruta = sys.argv[sys.argv.index("--json") + 1]
        json.dump(resumenes, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"\nResumen guardado en {ruta}")


if __name__ == "__main__":
    main()
