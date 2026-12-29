# -*- coding: utf-8 -*-
"""
desbloquear_hts_400.py - Saca de Impedimento a las HT que el QA bloqueo el 2026-11-06 por el 400 TECH-001 de la
consulta del Composition, y deja en la Discussion la evidencia de que ya no ocurre.

  (HT 1242640 Patient queda fuera: sigue en Impedimento por la dependencia de la HU #1281924)
  HT 1242643  Resolver Referencias Practitioner desde el Bundle del RDA
  HT 1242646  Construir y Enviar MedicationRequestAddresing desacoplado
  HT 1282949  Resolver Referencia al Encounter desde el Bundle del RDA

Por defecto es DRY-RUN (no escribe). Con --aplicar: pone el estado "En pruebas" y publica el comentario.
Solo toca una HT si hoy esta en "Impedimento". Uso:
  py handoff/herramientas_sesion/desbloquear_hts_400.py                 # dry-run
  py handoff/herramientas_sesion/desbloquear_hts_400.py --aplicar [--ht 1242640]
Requiere $env:AZURE_DEVOPS_PAT. Sin nombres de desarrolladores ni credenciales en los comentarios.
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from qa_core import ADO, Config  # noqa: E402

ESTADO_NUEVO = "En pruebas"
FECHA = "2026-11-25"
MENSAJE = "23608098745028032"
POD = "rda-medications-ms-5897549cc8-m6d4f"
COMPOSITION = "e5f1ee9d-a39b-4b48-96bf-e9170dddcbae"

COMUN = [
    ("Consulta del Composition",
     "Consulting prescription composition: eapb=EPS010, identifierType=CC, identifierValue=1037600201"),
    ("Candidatos y selección",
     f"Composition selection parameters: candidatesFound=2, selectedId={COMPOSITION}"),
    ("Composition resuelto",
     f"Prescription composition resolved: status=FOUND, compositionId={COMPOSITION}, candidatesFound=2"),
    ("Error previo (400 TECH-001)",
     "En este mensaje NO aparece «Composition request failed» ni «TECH-001»"),
]

# id -> (nombre, [(etiqueta, linea del log)], nota final opcional)
HTS = {
    1242640: ("HT - Resolver Referencias Patient desde el Bundle del RDA",
              [("Patient resuelto desde el Bundle",
                "Patient resolved from RDA Bundle: patientId=8b3fe2ea-fc0f-798f-ba6e-267f029e973e, identifier=1037600201")], ""),
    1242643: ("HT - Resolver Referencias Practitioner desde el Bundle del RDA",
              [("Practitioner resuelto desde el Bundle",
                "Practitioner resolved from RDA Bundle: practitionerId=edf0e204-c48a-439b-4af1-9450695e52d4, documentType=CC")], ""),
    1282949: ("* HT - Resolver Referencia al Encounter desde el Bundle del RDA",
              [("Encounter resuelto desde el Bundle",
                f"Encounter resolved from RDA Bundle: encounterId={COMPOSITION}")], ""),
    1242646: ("HT - Construir y Enviar MedicationRequestAddresing desacoplado",
              [("Direccionamiento construido", "MedicationRequestAddressing built: mode=DECOUPLED"),
               ("Envío al Gobierno",
                "Sending MedicationRequestAddressing to government: mode=DECOUPLED, path=/interoperability/v1/medication/addressing")],
              ""),
}
# HT 1242640 (Patient) NO se desbloquea: sigue en Impedimento por la dependencia de la HU #1281924 (decision del 2026-11-25).


def comentario(ht):
    nombre, extra, nota = HTS[ht]
    filas = "".join(f"<tr><td>{html.escape(e)}</td><td><code>{html.escape(l)}</code></td></tr>" for e, l in COMUN + extra)
    return (
        f"<div><b>Desbloqueo QA ({FECHA}):</b> el equipo de desarrollo informó que el error 400 TECH-001 en la consulta del "
        f"Composition (impedimento registrado el 2026-11-06) quedó corregido. La HT vuelve a «{ESTADO_NUEVO}» para retomar su prueba.</div>"
        f"<div><br/><b>Evidencia:</b> log del microservicio rda-medications-ms (namespace interoperabilidad, pod {POD}) del mensaje de "
        f"Pub/Sub {MENSAJE} (suscripción rda-fhir-medication-routing-sub), compartido por el equipo de desarrollo y revisado por QA el {FECHA}.</div>"
        f"<table border='1' cellpadding='4'><tr><th>Paso</th><th>Línea del log</th></tr>{filas}</table>"
        + (f"<div><br/>{html.escape(nota)}</div>" if nota else "")
        + "<div><br/>La evidencia formal por caso de prueba (Excel + JSON) se cargará en cada TC cuando se ejecute en QA.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    solo_comentario = "--solo-comentario" in sys.argv  # no cambia estados: solo publica el comentario si la HT ya está en "En pruebas"
    solo = int(sys.argv[sys.argv.index("--ht") + 1]) if "--ht" in sys.argv else None
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe nada'}] Impedimento -> {ESTADO_NUEVO}\n")
    for ht in HTS:
        if solo and ht != solo:
            continue
        wi = ado.get_wi(ht)
        if not wi:
            print(f"#{ht}: no se pudo leer en ADO. Se omite.")
            continue
        estado, titulo = wi["fields"]["System.State"], wi["fields"]["System.Title"]
        print(f"#{ht} {titulo}\n   estado actual: {estado}  ->  {ESTADO_NUEVO}")
        txt = comentario(ht)
        if solo_comentario:
            # El estado lo cambia el usuario a mano; aqui solo se publica el comentario (una vez) cuando ya esta en "En pruebas".
            if estado != ESTADO_NUEVO:
                print(f"   OMITIDA: todavía no está en «{ESTADO_NUEVO}» (el comentario dice que vuelve a ese estado).\n")
                continue
            previos = ado._req("GET", ado._wit(f"workItems/{ht}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30)
            if f"Desbloqueo QA ({FECHA})" in previos.text:
                print("   OMITIDA: el comentario ya está publicado.\n")
                continue
            if aplicar:
                print(f"   comentario: {'OK' if ado.comentar(ht, txt) else 'NO PUBLICADO'}\n")
            else:
                print("   (dry-run) se publicaría el comentario de evidencia.\n")
            continue
        if estado != "Disponible pruebas":
            # Desde Impedimento ADO no permite ir directo a "En pruebas": el usuario las pasa primero a "Disponible pruebas".
            print("   OMITIDA: solo se mueve desde «Disponible pruebas» (paso de QA según la regla de oro).\n")
            continue
        if not aplicar:
            print("   comentario (HTML):\n   " + txt.replace("</tr>", "</tr>\n   ") + "\n")
            continue
        ok_estado = ado.set_estado(ht, ESTADO_NUEVO)
        ok_com = ado.comentar(ht, txt) if ok_estado else False
        print(f"   estado: {'OK' if ok_estado else 'ERROR'} | comentario: {'OK' if ok_com else 'NO PUBLICADO'}\n")
    if not aplicar:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
