# -*- coding: utf-8 -*-
"""
crear_bug_eapb_20261211.py - Crea el Bug "EAPB acoplada cuando el Bundle del RDA no esta disponible" como hijo de la HT 1242641,
relacionado con el TC 1346386, con la misma estructura de los Bug del proyecto (ej. 1337641).
Por defecto es DRY-RUN. Con --aplicar crea el Bug, sube los adjuntos y deja un comentario en las HT 1242641 y 1242646 (sin cambiar su estado).
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\crear_bug_eapb_20261211.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

HT, HT_2, TC = 1242641, 1242646, 1346386
CORRIDA = os.path.join(RAIZ, "paquete_vicent", "output", "04_casos_bundle", "20261211_084302")
ADJUNTOS = [
    (os.path.join(CORRIDA, "envio_recibido_por_el_mock.json"), "Bug_EAPB_body_enviado_por_el_micro.json"),
    (os.path.join(CORRIDA, "base_limpia", "log_del_mensaje.txt"), "Bug_EAPB_log_del_micro.txt"),
    (os.path.join(CORRIDA, "base_limpia", "recurso_enviado.json"), "Bug_EAPB_mensaje_publicado_en_PubSub.json"),
]
TITULO = "Error: la referencia de la EAPB se envía acoplada cuando el Bundle del RDA no está disponible"

REPRO = [
    "<b>Pasos para reproducir:</b>",
    "1. Con el microservicio rda-medications-ms en QA, simular que la búsqueda del Composition responde 200 y que el detalle "
    "(GET /composition/{id}/document) responde 404, de modo que el Bundle del RDA no queda disponible en memoria.",
    "2. Publicar en el tópico rda-fhir-medication-routing un MedicationRequest sin referencias, con paciente CC 1037600201 y EAPB EPS010 "
    "(requester con solo identifier y display).",
    "3. Consultar los logs del microservicio (línea 'Organization references resolved') y el body enviado al servicio de direccionamiento.",
]
DESCRIPCION = [
    "<b>Descripción:</b>",
    "Cuando el detalle del Composition falla y no hay Bundle (bundleAvailable=false), el microservicio construye la IPS, el gestor farmacéutico, "
    "el paciente y el profesional en formato desacoplado (#identificador), pero deja la EAPB acoplada con el id de una Organization.",
    "<b>Resultado actual:</b> requester.reference = Organization/67bdd41d-5be5-ea61-6099-0b3dd053c687 (identifier.value = EPS010). "
    "En el log: ReferenceResolution[slice=EAPB, status=COUPLED, reference=Organization/67bdd41d-…]. El valor #EPS010 no aparece en el body enviado.",
    "<b>Resultado esperado (criterio de la HT 1242641, Escenario 3):</b> sin Bundle por fallo del detalle, el MedicationRequestAddressing se marca como "
    "desacoplado para los tres campos de Organization, con la referencia desacoplada de la EAPB #codigoEAPB (#EPS010), igual que la IPS (#0500104259) "
    "y el gestor (#GFA-860007336). Tampoco se cumple el Escenario 2 cuando el Bundle no trae la Organization de la EAPB.",
    "<b>Contraste:</b> con la búsqueda sin Composition (candidatesFound=0) la EAPB sí sale desacoplada (#EPS010).",
    "<b>Afecta:</b> HT 1242641 (Resolver Referencias Organization desde el Bundle del RDA) y HT 1242646 (Construir y Enviar MedicationRequestAddresing "
    "desacoplado), por el TC 1346386 - Construcción de referencias desacopladas con formato #identificador y marcado del recurso como desacoplado.",
    "<b>Alcance de la prueba:</b> reproducido el 2026-12-11 con el microservicio en QA y el servicio del Gobierno simulado (mock): búsqueda 200 y detalle 404. "
    "El equipo de desarrollo confirmó que la EAPB debe ir desacoplada.",
]
DATOS = [
    "Mensaje publicado: rda-fhir-medication-routing, MedicationRequest sin 'reference', paciente CC 1037600201, EAPB EPS010, IPS 0500104259, NIT gestor 860007336.",
    "Respuestas del Gobierno simuladas: búsqueda 200 (1 Composition), detalle 404 (OperationOutcome), envío 201.",
    "Body enviado por el micro (extracto): requester = { reference: 'Organization/67bdd41d-5be5-ea61-6099-0b3dd053c687', type: 'Organization', "
    "identifier.value: 'EPS010' }; IPS = '#0500104259'; gestor = '#GFA-860007336'; paciente = '#CC-1037600201'; profesional = '#CC-71391945'.",
    "Adjuntos: body enviado por el micro, log del micro y mensaje publicado.",
]


def div(parrafos):
    return "".join(f"<div>{p if p.startswith('<b>') else html.escape(p)}</div>" for p in parrafos)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    ht = ado.get_wi(HT, relations=True)
    tc = ado.get_wi(TC)
    f = ht["fields"]
    existentes = [r for r in ht.get("relations", []) if r["rel"] == "System.LinkTypes.Hierarchy-Forward"]
    hijos = ado.get_varios([int(r["url"].rsplit("/", 1)[-1]) for r in existentes], relations=False)
    ya = [h["id"] for h in hijos if h["fields"].get("System.WorkItemType") == "Bug" and "EAPB" in h["fields"].get("System.Title", "")]
    campos = {
        "System.Title": TITULO,
        "System.AreaPath": f["System.AreaPath"],
        "System.IterationPath": f["System.IterationPath"],
        "System.Description": div(DESCRIPCION),
        "Microsoft.VSTS.TCM.ReproSteps": div(REPRO),
        "Microsoft.VSTS.Common.Priority": 2,
        "Microsoft.VSTS.Common.Severity": "2. Media",
        "Custom.Bloqueante": "Sí",
        "Custom.Nivelprueba": "Integración",
        "Custom.Origen": "Manual",
        "Custom.Etapadedescubrimiento": "Certificación",
        "Custom.Atributodecalidad": "Funcional",
        "Custom.Datosdeprueba": div(DATOS),
        "Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14": 1.0,  # ID de la solución en el APM (obligatorio; mismo valor que el Bug 1337641 del área RDA)
    }
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    print(f"Padre: HT {HT} - {f['System.Title']} [{f['System.State']}]")
    print(f"Relacionado: TC {TC} - {tc['fields']['System.Title']}")
    for k, v in campos.items():
        print(f"  {k}: {str(v)[:170] if k not in ('System.Description', 'Microsoft.VSTS.TCM.ReproSteps', 'Custom.Datosdeprueba') else '(' + str(len(v)) + ' caracteres)'}")
    for ruta, nombre in ADJUNTOS:
        print(f"  adjunto: {nombre} <- {os.path.basename(ruta)} ({'existe' if os.path.exists(ruta) else 'NO EXISTE'})")
    if ya:
        print(f"\nOMITIDO: la HT ya tiene un Bug con 'EAPB' en el título: {ya}")
        return
    if not aplicar:
        print("\nPara escribir en ADO: agregar --aplicar.")
        return
    ops = [{"op": "add", "path": f"/fields/{k}", "value": v} for k, v in campos.items()]
    ops.append({"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": ht["url"]}})
    ops.append({"op": "add", "path": "/relations/-", "value": {"rel": "System.LinkTypes.Related", "url": tc["url"]}})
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
    aviso = (f"<div><b>Actualización QA 2026-12-11 - bug registrado</b></div>"
             f"<div>El equipo de desarrollo confirmó que la EAPB debe ir desacoplada cuando el Bundle no está disponible. "
             f"Se registró el Bug {bug} - {html.escape(TITULO)}. La HT sigue en Impedimento hasta que se corrija.</div>")
    for h in (HT, HT_2):
        print(f"  comentario en HT {h}: {'OK' if ado.comentar(h, aviso) else 'NO PUBLICADO'}")
    w = ado.get_wi(bug, relations=True)
    print(f"\nVerificación: Bug {bug} [{w['fields']['System.State']}] · {len(w.get('relations', []))} relaciones")


if __name__ == "__main__":
    main()
