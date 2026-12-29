# -*- coding: utf-8 -*-
"""
crear_bug_bucle_gestor_20261217.py - Crea el Bug del bucle de reentregas cuando el envio al gestor de errores falla,
como hijo de la HT 1242767, relacionado con los TC que dependen del gestor, con la misma estructura de los Bug del proyecto.
Por defecto es DRY-RUN. Con --aplicar crea el Bug y sube los adjuntos (no cambia el estado de ninguna HT ni comenta en ellas).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\crear_bug_bucle_gestor_20261217.py [--aplicar]
"""
import html
import os
import re
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT = 1242767
TC_RELACIONADOS = [1259023, 1259024, 1258906, 1258904]
SALIDA = os.path.join(RAIZ, "paquete_vicent", "output", "04_casos_bundle")
ADJUNTOS = [
    (os.path.join(RAIZ, "handoff", "para_desarrollo_20261215", "log_ciclo_1_mensaje_23821360279420566.txt"),
     "Bug_bucle_log_de_un_ciclo_mensaje_23821360279420566.txt"),
    (os.path.join(SALIDA, "20261215_160713", "base_limpia", "publicacion.json"),
     "Bug_bucle_mensaje_publicado_en_PubSub.json"),
]
TITULO = ("Error: el mensaje se reentrega en bucle cuando falla el envío al gestor de errores, "
          "porque se exige un Bundle id persistido y el mensaje es un MedicationRequest")

REPRO = [
    "<b>Pasos para reproducir:</b>",
    "1. Con el microservicio rda-medications-ms en QA (imagen rda-medications-ms:Beta-Estable-2ea8d3494fd9cc49f2831beb1be87e16c9956045), publicar en el "
    "tópico rda-fhir-medication-routing un MedicationRequest (action CreateResource, payloadType FullResource), sin Bundle id, con paciente CC 1037600201 y EAPB EPS010.",
    "2. Provocar un fallo que lleve al microservicio a reportar el error al gestor de errores, por ejemplo: (a) el envío al Ministerio responde 400, "
    "(b) el envío no responde y se agotan los 3 reintentos por timeout, o (c) el envío responde 503 hasta agotar los reintentos.",
    "3. Consultar el log del microservicio y la entrega del mensaje en la suscripción rda-fhir-medication-routing-sub.",
]
DESCRIPCION = [
    "<b>Descripción:</b>",
    "Cuando el microservicio no puede completar el envío al Ministerio, intenta reportar el mensaje al gestor de errores y esa operación falla. "
    "El mensaje no se confirma (NACK), Pub/Sub lo reentrega de inmediato y el ciclo se repite hasta que se confirma el mensaje manualmente.",
    "<b>Resultado actual:</b> el log registra 'Medication processing failed' (resource_id=unknown) con IllegalArgumentException: "
    "'A valid persisted FHIR Bundle id is required' (StoreRetryCommand.create, llamado desde ProcessMedicationRequestEventUseCaseImpl.registerFailure), "
    "luego 'Error reporting failed, NACK sent' y el mensaje vuelve a llegar, unas 4 veces por segundo. No aparece 'Failed message published' en el tópico "
    "rda-fhir-medication-routing-failed. La suscripción rda-fhir-medication-routing-sub no tiene deadLetterPolicy ni retryPolicy.",
    "<b>Resultado esperado (criterios de los TC 1259023, 1259024 y 1258904):</b> el mensaje original (MedicationRequestAddressing) se envía al gestor de errores / "
    "Dead Letter Queue, se registra el evento con el correlation_id y el detalle del error, y el mensaje se confirma sin reentregarse en bucle.",
    "<b>Alcance:</b> el mensaje de entrada que publica QA es un MedicationRequest, no un Bundle id. El equipo de desarrollo indicó que se ajustará para que el gestor "
    "de errores acepte el MedicationRequest.",
    "<b>Afecta:</b> HT 1242767 (Ajuste a envio de errores a Gestor de errores para DeadLetter), con los TC 1259023 y 1259024; "
    "HT 1242648 (Implementar reenvío de datos para errores 5xx), con el TC 1258906; "
    "HT 1242647 (Identificar y Procesar Mensajes de Error y Notificarlos Vía Rabbit), con el TC 1258904.",
    "<b>Contraste:</b> cuando el envío se recupera tras los reintentos (503 dos veces y luego 201) no hay bucle: 1 recepción y 1 ACK.",
]
DATOS = [
    "Mensaje publicado: rda-fhir-medication-routing, MedicationRequest sin 'reference', paciente CC 1037600201, EAPB EPS010; "
    "atributos action=CreateResource, resourceType=MedicationRequest, payloadType=FullResource.",
    "Reproducido el 2026-12-15 y 2026-12-16 con el microservicio en QA: envío rechazado con 400 por el Ministerio (messageId 23821360279420566), "
    "timeout agotado con el servicio del Gobierno simulado (messageId 23827033987894519), 503 agotado con el simulador (messageId 23826312477747909) "
    "y 401 en la búsqueda del Composition en el servicio real.",
    "Cada bucle se detuvo confirmando (ACK) manualmente el mensaje de QA.",
    "Adjuntos: log de un ciclo completo y mensaje publicado en Pub/Sub (sin credenciales).",
]


def div(parrafos):
    return "".join(f"<div>{p if p.startswith('<b>') else html.escape(p)}</div>" for p in parrafos)


def credenciales(ruta):
    if not os.path.exists(ruta):
        return None
    txt = open(ruta, encoding="utf-8", errors="replace").read()
    return len(re.findall(r"apikey|bearer |authorization|password|secret", txt, re.I))


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    ht = ado.get_wi(HT, relations=True)
    f = ht["fields"]
    existentes = [r for r in ht.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Forward"]
    hijos = ado.get_varios([int(r["url"].rsplit("/", 1)[-1]) for r in existentes], relations=False)
    ya = [h["id"] for h in hijos if h["fields"].get("System.WorkItemType") == "Bug" and "reentrega" in h["fields"].get("System.Title", "")]
    tcs = [ado.get_wi(i) for i in TC_RELACIONADOS]
    campos = {
        "System.Title": TITULO,
        "System.AreaPath": f["System.AreaPath"],
        "System.IterationPath": f["System.IterationPath"],
        "System.Description": div(DESCRIPCION),
        "Microsoft.VSTS.TCM.ReproSteps": div(REPRO),
        "Microsoft.VSTS.Common.Priority": 2,
        "Microsoft.VSTS.Common.Severity": "1. Crítica",
        "Custom.Bloqueante": "Sí",
        "Custom.Nivelprueba": "Integración",
        "Custom.Origen": "Manual",
        "Custom.Etapadedescubrimiento": "Certificación",
        "Custom.Atributodecalidad": "Funcional",
        "Custom.Datosdeprueba": div(DATOS),
        "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14": 1.0,  # ID de la solucion en el APM (obligatorio; mismo valor que los otros Bug del area RDA)
    }
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    print(f"Padre: HT {HT} - {f['System.Title']} [{f['System.State']}]")
    for t in tcs:
        print(f"Relacionado: TC {t['id']} - {t['fields']['System.Title']} [{t['fields']['System.State']}]")
    for k, v in campos.items():
        corto = k in ("System.Description", "Microsoft.VSTS.TCM.ReproSteps", "Custom.Datosdeprueba")
        print(f"  {k}: {'(' + str(len(v)) + ' caracteres)' if corto else str(v)[:200]}")
    for ruta, nombre in ADJUNTOS:
        c = credenciales(ruta)
        estado = "NO EXISTE" if c is None else f"existe, menciones de credenciales: {c}"
        print(f"  adjunto: {nombre} <- {os.path.basename(ruta)} ({estado})")
    if ya:
        print(f"\nOMITIDO: la HT ya tiene un Bug con 'reentrega' en el título: {ya}")
        return
    if any((c is None or c > 0) for c in (credenciales(r) for r, _ in ADJUNTOS)):
        print("\nABORTA: un adjunto no existe o menciona credenciales.")
        return
    if not aplicar:
        print("\nPara escribir en ADO: agregar --aplicar.")
        return
    ops = [{"op": "add", "path": f"/fields/{k}", "value": v} for k, v in campos.items()]
    ops.append({"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": ht["url"]}})
    for t in tcs:
        ops.append({"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Related", "url": t["url"]}})
    r = ado._req("POST", ado._wit("workitems/$Bug?api-version=7.1"), headers=ado._headers(patch=True), json=ops, timeout=60)
    if r.status_code not in (200, 201):
        print("ERROR creando el Bug:", r.status_code, r.text[:600])
        return
    bug = r.json()["id"]
    print(f"\nBug creado: {bug}")
    for ruta, nombre in ADJUNTOS:
        url = ado.subir_attachment(ruta, nombre)
        ok = bool(url) and ado.vincular_attachment(bug, url, nombre)
        print(f"  adjunto {nombre}: {'OK' if ok else 'ERROR'}")
    w = ado.get_wi(bug, relations=True)
    adj = sum(1 for x in w.get("relations", []) if x["rel"] == "AttachedFile")
    print(f"\nVerificación: Bug {bug} [{w['fields']['System.State']}] · {len(w.get('relations', []))} relaciones · {adj} adjuntos")


if __name__ == "__main__":
    main()
