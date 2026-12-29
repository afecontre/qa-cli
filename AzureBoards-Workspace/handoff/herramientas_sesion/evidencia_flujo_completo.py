# -*- coding: utf-8 -*-
"""
evidencia_flujo_completo.py - Evidencia formal (JSON + Excel + log) y carga en ADO de los TC que cubre la corrida
"01_flujo_completo" que el equipo de desarrollo ejecuto en QA el 2026-11-25 (messageId en publicacion.json).

TC con cierre propuesto (solo si TODAS sus validaciones son PASA/INFO):
  1258881  HT 1242640 Patient       resolucion exitosa en formato acoplado
  1258890  HT 1242643 Practitioner  resolucion exitosa en formato acoplado
  1303658  HT 1282949 Encounter     resolucion en formato acoplado
  1258899  HT 1242646 Construir y enviar desacoplado: envio exitoso
TC con evidencia PARCIAL (se comenta y se adjunta; el estado NO cambia):
  1258886  HT 1242641 Organization  resolucion parcial (solo 1 de los 2 ejemplos del criterio)
  1337760  HT 1242640 Patient       consistencia de identificadores (solo el escenario "coinciden")

Las validaciones se calculan del log y del recurso publicado: nada se marca PASA sin evidencia en esos archivos.
El log adjunto omite las 2 lineas con el payload completo (llevan datos del paciente/prescriptor de prueba).

Por defecto es DRY-RUN (genera los archivos en output/ y muestra lo que se escribiria en ADO). Con --aplicar sube
adjuntos, publica el comentario y cambia el estado de los TC con cierre propuesto.
Uso:
  py handoff/herramientas_sesion/evidencia_flujo_completo.py <carpeta 01_flujo_completo/<fecha>> [--aplicar] [--tc 1258881]
Requiere $env:AZURE_DEVOPS_PAT. Sin nombres de desarrolladores ni credenciales en los comentarios.
"""
import html
import json
import os
import re
import sys
import time
from datetime import datetime

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

FECHA = "2026-11-25"
MARCA = f"Ejecución QA {FECHA} (flujo completo)"
IMAGEN = "Beta-Estable-e750438f"  # imagen de rda-medications-ms informada por kubectl al preparar la corrida
COLOR = {"PASA": "C6EFCE", "FALLA": "FFC7CE", "PENDIENTE": "FFEB9C", "INFO": "FFFFFF"}
RE_SLICE = re.compile(r"ReferenceResolution\[slice=(\w+), status=(\w+), reference=([^,\]]*)")


# ------------------------------------------------------------------ datos ----
def cargar(carpeta):
    lineas = open(os.path.join(carpeta, "log_del_mensaje.txt"), encoding="utf-8").read().splitlines()
    pub = json.load(open(os.path.join(carpeta, "publicacion.json"), encoding="utf-8"))
    entrada = json.load(open(os.path.join(carpeta, "recurso_enviado.json"), encoding="utf-8"))
    return lineas, pub, entrada


class Log:
    def __init__(self, lineas):
        self.lineas = lineas

    def buscar(self, texto):
        return next((l for l in self.lineas if texto in l), None)

    @staticmethod
    def msg(l):
        return l.split("[MEDICATIONS] ", 1)[-1].strip() if l else ""

    @staticmethod
    def ts(l):
        return datetime.strptime(l[:26], "%Y-%m-%dT%H:%M:%S.%f")

    def ms_entre(self, a, b):
        la, lb = self.buscar(a), self.buscar(b)
        return round((self.ts(lb) - self.ts(la)).total_seconds() * 1000) if la and lb else None

    def salida(self):
        l = self.buscar("MedicationRequestAddressing resource: messageId=")
        return json.loads(l.split("resource=", 1)[1]) if l else {}

    def redactado(self):
        """Log para adjuntar: reemplaza las lineas con el payload completo (datos de paciente/prescriptor)."""
        out = []
        for l in self.lineas:
            if "MedicationRequestAddressing resource: messageId=" in l or "MedicationRequestAddressing payload: mode=" in l:
                pref = l.split("resource=", 1)[0] if "resource=" in l else l.split("body=", 1)[0]
                out.append(pref + "[payload FHIR omitido en esta evidencia; las referencias resueltas figuran en la línea 'built']")
            else:
                out.append(l)
        return out


def fila(v, esperado, obtenido, ok, nota="", estado=None):
    return [v, esperado, obtenido, estado or ("PASA" if ok else "FALLA"), nota]


def obtenido(lg, texto, recorte=230):
    l = lg.buscar(texto)
    return Log.msg(l)[:recorte] if l else "no aparece en el log"


def filas_base(lg, entrada, doc_paciente):
    """Precondiciones comunes: desencolado, normalizacion, consulta del Composition y Bundle en memoria."""
    f = []
    f.append(fila("El ms desencola el mensaje de Pub/Sub", "línea 'Message received from Pub/Sub'",
                  obtenido(lg, "Message received from Pub/Sub"), bool(lg.buscar("Message received from Pub/Sub"))))
    l = lg.buscar("addressing data extracted")
    f.append(fila(f"Paciente identificado por el documento CC {doc_paciente}", f"patientIdentifier={doc_paciente}",
                  Log.msg(l)[:230] if l else "no aparece", bool(l) and f"patientIdentifier={doc_paciente}" in l))
    f.append(fila("El recurso supera la normalización", "línea 'normalized, ready for reference resolution'",
                  obtenido(lg, "MedicationRequest normalized"), bool(lg.buscar("MedicationRequest normalized"))))
    l = lg.buscar("Consulting prescription composition")
    f.append(fila("Consulta del Composition del paciente", f"identifierType=CC, identifierValue={doc_paciente}",
                  Log.msg(l)[:230] if l else "no aparece", bool(l) and f"identifierValue={doc_paciente}" in l))
    l1, l2 = lg.buscar("Composition detail processed"), lg.buscar("Composition resolved from RDA document")
    ok = bool(l1) and "documentAvailable=true" in l1 and bool(l2) and "bundleType=transaction-response" in l2
    f.append(fila("El Bundle (transaction-response) del RDA queda en memoria", "documentAvailable=true y bundleType=transaction-response",
                  (Log.msg(l1)[:120] + " | bundleType=" + (re.search(r"bundleType=([\w-]+)", l2).group(1) if l2 and "bundleType=" in l2 else "?")) if l1 else "no aparece", ok))
    return f


def fila_sin_consulta(lg, resolutor_texto, rol):
    d = lg.ms_entre("Composition detail processed", resolutor_texto)
    return fila(f"No se realiza ninguna consulta adicional a servicios gubernamentales para resolver {rol}",
                "sin consultas extra", f"{d} ms entre el detalle del Composition y esta resolución; sin líneas de consulta en el log" if d is not None else "no medible",
                False, "El log del ms no registra todas las llamadas HTTP: es una inferencia por tiempos, no una verificación directa. "
                "Confirmar con el log del proxy si se necesita.", estado="INFO")


def nota_entrada(valor_entrada, valor_salida):
    if valor_entrada == valor_salida:
        return ("El recurso publicado ya traía esa misma referencia (dato de referencia del equipo de desarrollo), así que este paso "
                "no distingue si el ms la sobrescribió; la resolución sí queda registrada en el log.")
    return f"El recurso publicado traía «{valor_entrada}» y el ms envió «{valor_salida}»."


# -------------------------------------------------------------------- TC ----
def tc_patient(lg, entrada, pub):
    doc = entrada["subject"]["identifier"]["value"]
    f = filas_base(lg, entrada, doc)
    l = lg.buscar("Patient resolved from RDA Bundle")
    m = re.search(r"patientId=(?P<id>[\w-]+), identifier=(?P<doc>[^,]+), reference=(?P<ref>\S+)", l or "")
    f.append(fila("Localiza el Patient en el Bundle y registra su id y el documento", "patientId y identifier en el log",
                  Log.msg(l)[:230] if l else "no aparece", bool(m) and m["doc"] == doc,
                  "Los campos name, gender y birthDate no se imprimen en el log; el nombre sí viaja en subject.display del recurso construido."))
    sub = lg.salida().get("subject", {}).get("reference")
    f.append(fila("MedicationRequest.subject.reference queda acoplada «Patient/{Patient.id}»", f"Patient/{m['id'] if m else '{id}'}",
                  str(sub), bool(m) and sub == f"Patient/{m['id']}", nota_entrada(entrada["subject"].get("reference"), sub)))
    f.append(fila_sin_consulta(lg, "Patient resolved from RDA Bundle", "el Patient"))
    return f


def tc_practitioner(lg, entrada, pub):
    si = next(s for s in entrada["supportingInformation"] if s.get("id") == "PrescriberPractitioner")
    doc = si["identifier"]["value"]
    f = filas_base(lg, entrada, entrada["subject"]["identifier"]["value"])
    l = lg.buscar("Practitioner resolved from RDA Bundle")
    m = re.search(r"practitionerId=(?P<id>[\w-]+), documentType=(?P<tipo>\w+), documentNumber=(?P<doc>[^,]+), rethus=(?P<rethus>[^,]+), "
                  r"specialty=(?P<esp>[^,]+), reference=(?P<ref>\S+)", l or "")
    f.append(fila(f"Localiza el Practitioner (prescriptor CC {doc}) y registra su id, documento y calificación",
                  f"practitionerId, documentNumber={doc}, rethus y specialty en el log", Log.msg(l)[:230] if l else "no aparece",
                  bool(m) and m["doc"] == doc, "El nombre no se imprime en el log; sí viaja en el recurso construido."))
    ref = next((s for s in lg.salida().get("supportingInformation", []) if s.get("id") == "PrescriberPractitioner"), {}).get("reference")
    f.append(fila("supportingInformation:PrescriberPractitioner queda acoplada «Practitioner/{Practitioner.id}»",
                  f"Practitioner/{m['id'] if m else '{id}'}", str(ref), bool(m) and ref == f"Practitioner/{m['id']}",
                  nota_entrada(si.get("reference"), ref)))
    f.append(fila_sin_consulta(lg, "Practitioner resolved from RDA Bundle", "el Practitioner"))
    return f


def tc_encounter(lg, entrada, pub):
    f = filas_base(lg, entrada, entrada["subject"]["identifier"]["value"])[3:]  # desde la consulta del Composition
    l = lg.buscar("Encounter resolved from RDA Bundle")
    m = re.search(r"encounterId=(?P<id>[\w-]+), identifier=(?P<ident>[^,]+), status=(?P<status>\w+), class=(?P<clase>\w+), reference=(?P<ref>\S+)", l or "")
    f.append(fila("Extrae del Encounter id, identifier, status y class y los registra", "encounterId, identifier, status, class en el log",
                  Log.msg(l)[:230] if l else "no aparece", bool(m),
                  "El criterio también lista type, period, subject y serviceProvider: el log no los imprime, no se verifican."))
    ref = lg.salida().get("encounter", {}).get("reference")
    f.append(fila("El campo encounter queda acoplado «Encounter/{Encounter.id}»", f"Encounter/{m['id'] if m else '{id}'}", str(ref),
                  bool(m) and ref == f"Encounter/{m['id']}", nota_entrada(entrada.get("encounter", {}).get("reference"), ref)))
    f.append(fila("Registra el Encounter.id y el identificador del encuentro", "encounterId e identifier en el log",
                  f"encounterId={m['id']}, identifier={m['ident']}" if m else "no aparece", bool(m)))
    return f


def tc_envio(lg, entrada, pub):
    l = lg.buscar("MedicationRequestAddressing built")
    m = re.search(r"mode=(?P<modo>\w+), compositionId=[\w-]+, unresolvedReferences=\[(?P<no>[^\]]*)\]", l or "")
    f = [fila("Hay referencias gubernamentales obligatorias sin resolver", "unresolvedReferences no vacío",
              Log.msg(l)[:260].split(", references=")[0] if l else "no aparece", bool(m) and bool(m["no"].strip()))]
    sal = lg.salida()
    perf = sal.get("dispenseRequest", {}).get("performer", {})
    ips = next((s for s in sal.get("supportingInformation", []) if s.get("id") == "CareDeliveryOrganization"), {})
    ok = perf.get("reference", "").startswith("#") and perf.get("identifier", {}).get("value") and ips.get("reference", "").startswith("#")
    f.append(fila("El recurso se construye con los identificadores originales de SaludWeb para lo no resuelto",
                  "referencias «#código» con su identifier", f"performer.reference={perf.get('reference')}, CareDeliveryOrganization.reference={ips.get('reference')}", bool(ok)))
    l = lg.buscar("Sending MedicationRequestAddressing to government")
    f.append(fila("Envía el direccionamiento desacoplado al Ministerio a través de Apigee", "línea 'Sending ... mode=DECOUPLED'",
                  Log.msg(l)[:230] if l else "no aparece", bool(l) and "mode=DECOUPLED" in l,
                  "El texto del TC cita /MedicationRequest/$enviar-direccionamiento; la ruta desplegada es /interoperability/v1/medication/addressing "
                  "(proxy de la HT 1242681). El TC conviene actualizarlo."))
    l = lg.buscar("accepted by government")
    f.append(fila("El Ministerio acepta el envío (HTTP 200 OK)", "línea 'accepted by government' con governmentId",
                  Log.msg(l)[:230] if l else "no aparece", bool(l) and "governmentId=" in l,
                  "El ms no imprime el código HTTP cuando acepta (en los rechazos sí imprime status=NNN); se evidencia por 'accepted' y el governmentId."))
    l = lg.buscar("sent successfully")
    f.append(fila("Registra la operación exitosa indicando que se envió como desacoplado", "línea 'sent successfully: mode=DECOUPLED'",
                  Log.msg(l)[:260] if l else "no aparece", bool(l) and "mode=DECOUPLED" in l))
    l = lg.buscar("Notifying SaludWeb")
    f.append(fila("Reporta el éxito a SaludWeb con el identificador gubernamental", "outcome=SENT y governmentId",
                  Log.msg(l)[:230] if l else "no aparece", bool(l) and "outcome=SENT" in l and "governmentId=" in l))
    f.append(fila("El mensaje se confirma (ACK)", "línea 'Message processed and ACK sent'",
                  obtenido(lg, "Message processed and ACK sent"), bool(lg.buscar("Message processed and ACK sent"))))
    return f


def tc_org_parcial(lg, entrada, pub):
    f = filas_base(lg, entrada, entrada["subject"]["identifier"]["value"])
    l = lg.buscar("Organization references resolved")
    refs = {s: (st, r.strip()) for s, st, r in RE_SLICE.findall(l or "")}
    e, i, g = refs.get("EAPB"), refs.get("CARE_DELIVERY_ORGANIZATION"), refs.get("PHARMACY")
    f.append(fila("EAPB encontrada en el Bundle: referencia acoplada «Organization/{id}»", "COUPLED Organization/{id}",
                  f"{e[0]} {e[1]}" if e else "no aparece", bool(e) and e[0] == "COUPLED" and e[1].startswith("Organization/")))
    f.append(fila("IPS Prestadora no encontrada: referencia desacoplada «#0500104259»", "DECOUPLED #0500104259",
                  f"{i[0]} {i[1]}" if i else "no aparece", bool(i) and i[0] == "DECOUPLED" and i[1] == "#0500104259"))
    f.append(fila("Gestor Farmacéutico no encontrado: referencia desacoplada «#GFA-860007336»", "DECOUPLED #GFA-860007336",
                  f"{g[0]} {g[1]}" if g else "no aparece", bool(g) and g[0] == "DECOUPLED" and g[1] == "#GFA-860007336"))
    lb = lg.buscar("MedicationRequestAddressing built")
    f.append(fila("El MedicationRequestAddressing se marca como desacoplado", "mode=DECOUPLED",
                  re.search(r"mode=\w+", lb).group(0) if lb else "no aparece", bool(lb) and "mode=DECOUPLED" in lb))
    f.append(fila("Registra cuáles Organizations se resolvieron y cuáles no", "líneas 'Organization references resolved' y unresolvedReferences",
                  (Log.msg(lb).split("unresolvedReferences=")[1].split("]")[0] + "]") if lb and "unresolvedReferences=" in lb else "no aparece",
                  bool(l) and bool(lb) and "unresolvedReferences=" in lb))
    f.append(fila("Precondición: el Bundle contiene solo la EAPB", "Bundle con EAPB y sin IPS ni gestor",
                  "no se inspeccionó el Bundle; se infiere por el resultado de la resolución", False,
                  "Para dejarlo verificado: consultar el detalle del RDA (Postman, carpeta 4/5) y listar sus Organizations.", estado="INFO"))
    f.append(fila("Ejemplo 1 del criterio: EAPB e IPS encontradas, gestor faltante", "EAPB e IPS COUPLED; gestor #GFA-…",
                  "no ejecutado: con el RDA de este paciente la IPS no se acopla", False,
                  "Requiere un RDA cuyo Bundle contenga la EAPB y la IPS (dato de desarrollo).", estado="PENDIENTE"))
    f.append(fila_sin_consulta(lg, "Organization references resolved", "las Organizations"))
    return f


def tc_patient_consistencia(lg, entrada, pub):
    doc = entrada["subject"]["identifier"]["value"]
    f = filas_base(lg, entrada, doc)
    l = lg.buscar("Patient resolved from RDA Bundle")
    m = re.search(r"patientId=(?P<id>[\w-]+), identifier=(?P<doc>[^,]+), reference=(?P<ref>\S+)", l or "")
    f.append(fila("Escenario «coinciden»: Patient.identifier del Bundle igual al documento de SaludWeb", f"identifier={doc}",
                  f"identifier={m['doc']}" if m else "no aparece", bool(m) and m["doc"] == doc))
    sub = lg.salida().get("subject", {}).get("reference")
    f.append(fila("Procede con la referencia acoplada «Patient/{Patient.id}»", f"Patient/{m['id'] if m else '{id}'}", str(sub),
                  bool(m) and sub == f"Patient/{m['id']}"))
    f.append(fila("Escenario «no coinciden» (identificador del Bundle TEST123456): advertencia de inconsistencia y prioridad del Bundle",
                  "WARN con ambos valores y decisión registrada", "no ejecutado", False,
                  "Requiere un Bundle cuyo Patient tenga otro identificador (dato de desarrollo; el valor TEST123456 está por confirmar).", estado="PENDIENTE"))
    return f


TCS = {  # tc -> (HT, funcion, cerrar?)
    1258881: ("HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", tc_patient, True),
    1258890: ("HT 1242643 - Resolver Referencias Practitioner desde el Bundle del RDA", tc_practitioner, True),
    1303658: ("HT 1282949 - Resolver Referencia al Encounter desde el Bundle del RDA", tc_encounter, True),
    1258899: ("HT 1242646 - Construir y Enviar MedicationRequestAddresing desacoplado", tc_envio, True),
    1258886: ("HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", tc_org_parcial, False),
    1337760: ("HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", tc_patient_consistencia, False),
}


def veredicto(filas):
    est = [f[3] for f in filas]
    return "CON HALLAZGO" if "FALLA" in est else ("PARCIAL" if "PENDIENTE" in est else "EXITOSO")


# ----------------------------------------------------------------- salida ----
def guardar_xlsx(ruta, tc, titulo, ht, pub, filas, lineas_log, ver):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultado"
    ws.append([f"{ht} - TC {tc}: {titulo}"])
    ws["A1"].font = Font(bold=True, size=12)
    ws.append([f"Resultado: {ver} · messageId {pub['messageId']} · publicado {pub['publicado_cot']} COT ({pub['publicado_utc']}) · "
               f"rda-medications-ms imagen {IMAGEN}…"])
    ws.append([])
    ws.append(["Validación", "Esperado", "Obtenido", "Resultado", "Nota"])
    for c in ws[4]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    for f in filas:
        ws.append(f)
        for c in ws[ws.max_row]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(ws.max_row, 4).fill = PatternFill("solid", fgColor=COLOR[f[3]])
        ws.cell(ws.max_row, 4).font = Font(bold=True)
    for col, w in zip("ABCDE", (58, 40, 70, 12, 70)):
        ws.column_dimensions[col].width = w
    wl = wb.create_sheet("Log microservicio")
    wl.append(["Log rda-medications-ms (kubectl, namespace interoperabilidad) del mensaje; payload FHIR omitido"])
    wl["A1"].font = Font(bold=True)
    for l in lineas_log:
        wl.append([l])
        wl.cell(wl.max_row, 1).font = Font(name="Consolas", size=9, color="9C5700" if " WARN " in l else "000000")
        wl.cell(wl.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    wl.column_dimensions["A"].width = 200
    wb.save(ruta)


def comentario(tc, titulo_tc, ht, pub, filas, ver, adjuntos, cierra, destino):
    trs = "".join(
        f'<tr style="background:#{COLOR[f[3]]}"><td>{html.escape(f[0])}</td><td>{html.escape(str(f[1]))}</td>'
        f"<td>{html.escape(str(f[2]))}</td><td><b>{f[3]}</b></td></tr>" for f in filas)
    notas = "".join(f"<li>{html.escape(f[4])} <i>({html.escape(f[0][:70])}…)</i></li>" for f in filas if f[4])
    links = " · ".join(f'<a href="{u}">{html.escape(n)}</a>' for n, u in adjuntos) if adjuntos else "(se adjuntan al aplicar)"
    destino_txt = (f"TC pasa a «{destino}»." if cierra else "El estado del TC no cambia: la evidencia es parcial y quedan escenarios pendientes.")
    return (
        f"<div><b>{MARCA} - TC {tc}</b>: {html.escape(titulo_tc)} → <b>{ver}</b></div>"
        f"<div>{html.escape(ht)}. Ejecutado por el equipo de desarrollo en el entorno QA con el paquete de pruebas de QA; análisis de QA. "
        f"Imagen de rda-medications-ms: {IMAGEN}…</div>"
        f"<div>Mensaje de Pub/Sub: <code>{pub['messageId']}</code> · Publicado: {pub['publicado_cot']} (hora Colombia) / {pub['publicado_utc']} · "
        f"suscripción rda-fhir-medication-routing-sub</div><br>"
        '<table border="1" cellpadding="4" style="border-collapse:collapse">'
        '<tr style="background:#1F4E78;color:#FFFFFF"><th>Validación</th><th>Esperado</th><th>Obtenido (log)</th><th>Resultado</th></tr>'
        f"{trs}</table><br>"
        + (f"<div><b>Notas:</b></div><ul>{notas}</ul>" if notas else "")
        + f"<div>{destino_txt}</div><div>Evidencia adjunta: {links}</div>"
        "<div>Disparador: publicación del recurso de referencia en el tópico rda-fhir-medication-routing (id y versionId nuevos). "
        "El log adjunto omite el payload FHIR completo.</div>")


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("--"):
        raise SystemExit(__doc__)
    carpeta = sys.argv[1]
    aplicar = "--aplicar" in sys.argv
    solo = int(sys.argv[sys.argv.index("--tc") + 1]) if "--tc" in sys.argv else None
    lineas, pub, entrada = cargar(carpeta)
    lg = Log(lineas)
    log_red = lg.redactado()
    out = os.path.join("output", "flujo_completo_20261125", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    ruta_log = os.path.join(out, "Log_rda_medications_flujo_completo_20261125.txt")
    open(ruta_log, "w", encoding="utf-8").write("\n".join(log_red) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] messageId {pub['messageId']} · salida local: {os.path.abspath(out)}\n")
    resumen = []
    for tc, (ht, fn, cerrar) in TCS.items():
        if solo and tc != solo:
            continue
        wi = ado.get_wi(tc)
        titulo, estado = wi["fields"]["System.Title"], wi["fields"]["System.State"]
        filas = fn(lg, entrada, pub)
        ver = veredicto(filas)
        cierra = cerrar and ver == "EXITOSO"
        destino = "Cerrado" if cierra else None
        nombre_x, nombre_j = f"Evidencia_TC_{tc}_flujo_completo.xlsx", f"TC_{tc}_flujo_completo.json"
        guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "messageId": pub["messageId"],
                   "publicacion": {k: pub[k] for k in ("publicado_utc", "publicado_cot", "topico", "atributos")},
                   "imagen_ms": IMAGEN, "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), f)) for f in filas]},
                  open(os.path.join(out, f"TC_{tc}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · estado propuesto: {destino or 'sin cambio'}")
        for f in filas:
            print(f"   {f[3]:<9} {f[0][:88]}")
        resumen.append((tc, estado, ver, destino))
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de esta ejecución.\n")
            continue
        if not aplicar:
            print("   (dry-run) se subirían: " + ", ".join((nombre_x, nombre_j, os.path.basename(ruta_log))) + " + comentario HTML"
                  + (f" + estado «{destino}»" if destino else "") + "\n")
            continue
        adjuntos = []
        for ruta, nombre in ((os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), nombre_x), (os.path.join(out, f"TC_{tc}.json"), nombre_j),
                             (ruta_log, f"Log_rda_medications_TC_{tc}_flujo_completo_20261125.txt")):
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adjuntos.append((nombre, url))
        ok_c = ado.comentar(tc, comentario(tc, titulo, ht, pub, filas, ver, adjuntos, cierra, destino))
        ok_e = ado.set_estado(tc, destino) if destino else None
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}" + (f" | estado «{destino}»: {'OK' if ok_e else 'ERROR'}" if destino else "") + "\n")
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios([r[0] for r in resumen]):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
