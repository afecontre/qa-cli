"""Reparte la evidencia E2E del 2026-12-03 (comentario del TC 1326941) entre los TC del
componente integrador COUPA (Feature 1312395).
Las imágenes ya existen como blob en ADO (se pegaron en el comentario); aquí solo se vinculan
como AttachedFile (el gate no cuenta imágenes inline) y se deja un comentario HTML por TC.
No cambia estados ni expone hallazgos: las observaciones las analiza Andrés aparte.
Uso: python organizar_evidencia_1326941.py            (dry-run)
     python organizar_evidencia_1326941.py --aplicar"""
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
sys.stdout.reconfigure(encoding="utf-8")
from qa_core import ADO, Config  # noqa: E402

BASE = "https://dev.azure.com/SuraColombia/985807ad-7ff9-438d-849c-794c9bbc50f4/_apis/wit/attachments/"
FIRMA = "<div>— Andrés Contreras, QA</div>"

IMG = {  # n: (guid, nombre del adjunto, qué muestra)
    1: ("d625ec79-2868-4728-b483-b8e984a34102", "01_ARIBA_CW2240223_EPS_publicado.png",
        "ARIBA (sitio de prueba): contrato EPS CW2240223 publicado el 03/12/2026"),
    2: ("711a6ba3-bec5-497d-ade4-85663288c5c7", "02_Convenios_CW2240223_agrupador.png",
        "Convenios (saludweblab): CW2240223 creado con su agrupador"),
    3: ("fd4b002a-6fcb-4a86-8005-8c4fa46bbf96", "03_CloudRun_CW2240223_poblacion_SQL.png",
        "Cloud Run integrador-siifa: población guardada en SQL para CW2240223 (idContratoOperacion 51893)"),
    4: ("fd78302b-bfe1-4bb8-a9ee-948ef7eddb52", "04_SIIFA_CW2240223_poblacion.png",
        "SIIFA: CW2240223 (EPS SURA) en creación con 16 registros de población cubierta"),
    5: ("488146a7-96d9-4448-9a7b-d13e5c02a9e5", "05_ARIBA_CW2240225_ARL_publicado.png",
        "ARIBA (sitio de prueba): contrato ARL CW2240225 publicado el 03/12/2026"),
    6: ("2c4ad060-329c-4b22-b7a4-9853e6361cd7", "06_OHI_811007832_CW2240225.png",
        "OHI (uat-Claims): prestador 811007832 con el contrato CW2240225 en Datos Contrato"),
    7: ("e1e3f95f-eb69-469c-ae5d-8df6b6a921f2", "07_SIIFA_CW2240225_poblacion.png",
        "SIIFA: CW2240225 (Seguros de Vida Suramericana) en creación con población cubierta"),
    8: ("56b60675-27e8-42bf-970a-cc594ca06fa5", "08_Postman_start_process_2014.png",
        "Postman: POST /v1/jobs/start-process?process=ariba → 202 (2026-12-03T20:14:28Z)"),
    9: ("e78acd16-7102-464a-aa9c-df385f2c6f5e", "09_CloudRun_CW2240225_error_SIIFA_400.png",
        "Cloud Run: error controlado de SIIFA (400) para CW2240225 al pasar a 'En verificación contratista', registrado con contrato y etapa"),
    10: ("708eaae3-9a36-4fab-9961-4f24cfd41170", "10_ARIBA_CW2239503_v2_renovacion.png",
         "ARIBA (sitio de prueba): CW2239503 versión 2 (Renovación), fecha de terminación 31/03/2028"),
    11: ("7235d32c-f2a0-406c-9e84-57ca5d0b8cca", "11_SIIFA_CW2239503_otrosi.png",
         "SIIFA: listado de otrosíes de CW2239503"),
    12: ("05ec5f8d-8397-4cdb-b107-374a4cbec5b6", "12_Postman_start_process_2052.png",
         "Postman: POST /v1/jobs/start-process?process=ariba → 202 (2026-12-03T20:52:07Z)"),
    13: ("f5b43d35-a8ab-489f-855d-f7ac9f6e85f5", "13_CloudRun_CW2239503_proceso_SIIFA.png",
         "Cloud Run: 'Proceso SIIFA finalizado exitosamente' para CW2239503"),
}

# tc: (titulo, HT, imágenes, cubre, pendiente)
PLAN = {
    1326941: ("Consulta exitosa del listado de contratos por fecha recuperando todos los identificadores",
              "1312654 HT - Implementar API Listado contratos por fecha COUPA",
              list(range(1, 14)),
              "El job tomó los 3 contratos publicados el 03/12 en ARIBA (CW2240223, CW2240225, CW2239503) y cada uno "
              "continuó a su procesamiento posterior (logs de Cloud Run por contrato).",
              ""),
    1326935: ("Ejecución exitosa del flujo de Convenios y OHI usando información contractual de COUPA",
              "1312659 HT - Ajuste flujo Convenios y OHI",
              [1, 2, 5, 6, 8],
              "Contrato EPS de ARIBA (CW2240223) creado en Convenios y contrato ARL de ARIBA (CW2240225) creado en OHI.",
              ""),
    1326938: ("Consulta exitosa del detalle de contrato en COUPA con mapeo correcto hacia el modelo SIIFA",
              "1312655 HT - Ajuste flujo Buscar par en COUPA",
              [1, 4, 5, 7],
              "Los contratos de ARIBA llegan a SIIFA con número, contratante y contratista.",
              "Falta comparar campo por campo el detalle del contrato contra lo registrado en SIIFA."),
    1326929: ("Homologación exitosa de área solicitante y compañía contratante según valores de COUPA",
              "1312656 HT - Homologación área solicitante y compañía contratante",
              [1, 4, 5, 6, 7],
              "Con contratos de ARIBA, la compañía contratante queda en SIIFA así: EPS SURAMERICANA → EPS SURA; "
              "SEGUROS DE VIDA SURAMERICANA (Ramo ARL) → SEGUROS DE VIDA SURAMERICANA S.A.",
              "Falta validar la homologación del área solicitante contra la tabla de equivalencias."),
    1326923: ("Construcción exitosa del objeto canónico usando el detalle de contrato de COUPA",
              "1312657 HT - Ajuste del Objeto Canónico",
              [3, 13],
              "Logs de construcción del contrato (BuilderContractUseCase) y del envío a SIIFA para contratos de ARIBA.",
              "Falta revisar el objeto canónico generado (payload) contra la estructura definida."),
    1326950: ("Ejecución exitosa del flujo inicial de contratos por la vía COUPA sin dependencias a ARIBA",
              "1312658 HT - Ajuste y mejora en el flujo inicial ARIBA y MASIVO",
              [8, 12, 3, 13],
              "El job de inicio (start-process) responde 202 y procesa contratos de ARIBA hasta SIIFA.",
              "Falta evidenciar la ausencia de llamadas a ARIBA (el job se invoca hoy con process=ariba; "
              "el cambio del scheduler está en la T 1312678)."),
    1326952: ("Manejo controlado de errores en cualquiera de los flujos identificando el flujo y la etapa",
              "1312658 HT - Ajuste y mejora en el flujo inicial ARIBA y MASIVO",
              [9],
              "Un rechazo de SIIFA (HTTP 400) queda registrado como 'Error durante proceso SIIFA' con el nombre del "
              "contrato y el detalle del error, sin detener el procesamiento de los demás contratos.",
              ""),
}


def comentario(tc, titulo, ht, imgs, cubre, pendiente):
    filas = "".join(
        f"<tr><td>{IMG[n][1]}</td><td>{IMG[n][2]}</td></tr>" for n in imgs)
    pend = ("<div><b>Pendiente:</b> repetir la prueba con contratos creados en COUPA, tanto para EPS como para ARL."
            + (f" {pendiente}" if pendiente else "") + "</div>")
    return (f"<div><b>Evidencia QA – TC {tc}</b>: {titulo}</div>"
            f"<div>HT {ht}. Ejecución E2E del integrador SIIFA con contratos creados en ARIBA (sitio de prueba), ambiente de pruebas, 2026-12-03 "
            f"(origen: TC 1326941).</div><br>"
            f"<table border='1' cellpadding='4' style='border-collapse:collapse'>"
            f"<tr style='background:#DDEBF7'><th>Adjunto</th><th>Qué muestra</th></tr>{filas}</table><br>"
            f"<div><b>Cubre:</b> {cubre}</div>{pend}<br>{FIRMA}")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    actuales = {t["id"]: t for t in ado.get_varios(list(PLAN), relations=True)}
    print("MODO:", "APLICAR" if aplicar else "DRY-RUN", "\n")
    for tc, (titulo, ht, imgs, cubre, pend) in PLAN.items():
        t = actuales[tc]
        ya = {r["url"].rsplit("/", 1)[-1].split("?")[0] for r in t.get("relations", []) if r["rel"] == "AttachedFile"}
        nuevos = [n for n in imgs if IMG[n][0] not in ya]
        print(f"TC {tc} {titulo} [{t['fields']['System.State']}] (HT {ht.split()[0]})")
        print(f"   vincular {len(nuevos)} adjunto(s): {[IMG[n][1] for n in nuevos]}")
        print(f"   comentario: cubre={cubre[:90]}... | pendiente={'sí' if pend else 'no'}")
        if aplicar:
            ok = all(ado.vincular_attachment(tc, BASE + IMG[n][0], IMG[n][1]) for n in nuevos)
            okc = ado.comentar(tc, comentario(tc, titulo, ht, imgs, cubre, pend))
            print(f"   -> adjuntos {'OK' if ok else 'ERROR'} | comentario {'OK' if okc else 'ERROR'}")
    if aplicar:  # verificación
        print("\nVERIFICACIÓN")
        for t in ado.get_varios(list(PLAN), relations=True):
            n = sum(1 for r in t.get("relations", []) if r["rel"] == "AttachedFile")
            print(f"   TC {t['id']}: {n} adjuntos | estado {t['fields']['System.State']}")


RENOMBRAR = {IMG[n][0]: IMG[n][1] for n in (1, 5, 10)}  # adjuntos que se publicaron con prefijo COUPA_
HT_EN_PRUEBAS = {1312654: "HT - Implementar API Listado contratos por fecha COUPA",
                 1312659: "HT - Ajuste flujo Convenios y OHI. Buscar par en COUPA"}


def corregir():
    """Corrige lo publicado el 2026-12-03: la evidencia es con contratos de ARIBA, no de COUPA.
    Reescribe el comentario 'Evidencia QA', renombra los adjuntos 01/05/10 y pasa las HT a En pruebas."""
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config()); H = ado._headers()
    print("MODO CORREGIR:", "APLICAR" if aplicar else "DRY-RUN", "\n")
    for t in ado.get_varios(list(PLAN), relations=True):
        tc = t["id"]; titulo, ht, imgs, cubre, pend = PLAN[tc]
        coms = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=H, timeout=60).json()["comments"]
        mio = [c for c in coms if f"Evidencia QA – TC {tc}" in c["text"]]
        rels = t.get("relations", [])
        idx = [i for i, r in enumerate(rels) if r["rel"] == "AttachedFile" and r["url"].rsplit("/", 1)[-1] in RENOMBRAR]
        print(f"TC {tc}: reescribir comentario {[c['id'] for c in mio]} | renombrar {[RENOMBRAR[rels[i]['url'].rsplit('/',1)[-1]] for i in idx]}")
        if not aplicar:
            continue
        for c in mio:
            r = ado._req("PATCH", ado._wit(f"workItems/{tc}/comments/{c['id']}?api-version=7.1-preview.4"), headers=H,
                         json={"text": comentario(tc, titulo, ht, imgs, cubre, pend)}, timeout=60)
            print("   comentario", r.status_code)
        if idx:
            ops = [{"op": "remove", "path": f"/relations/{i}"} for i in sorted(idx, reverse=True)]
            for i in idx:
                g = rels[i]["url"].rsplit("/", 1)[-1]
                ops.append({"op": "add", "path": "/relations/-", "value": {"rel": "AttachedFile", "url": rels[i]["url"],
                            "attributes": {"name": RENOMBRAR[g], "comment": RENOMBRAR[g]}}})
            r = ado._req("PATCH", ado._wit(f"workitems/{tc}?api-version=7.1"), headers=ado._headers(patch=True), json=ops, timeout=60)
            print("   adjuntos", r.status_code)
    for ht, nombre in HT_EN_PRUEBAS.items():
        est = ado.get_wi(ht)["fields"]["System.State"]
        print(f"HT {ht} {nombre}: {est} -> En pruebas" if est == "Disponible pruebas" else f"HT {ht}: está en {est}, no se toca")
        if aplicar and est == "Disponible pruebas":
            print("   ", "OK" if ado.set_estado(ht, "En pruebas") else "ERROR")
    if aplicar:
        print("\nVERIFICACIÓN")
        for t in ado.get_varios(list(PLAN), relations=True):
            nombres = sorted(r["attributes"].get("name") for r in t.get("relations", []) if r["rel"] == "AttachedFile")
            coms = ado._req("GET", ado._wit(f"workItems/{t['id']}/comments?api-version=7.1-preview.4"), headers=H, timeout=60).json()["comments"]
            ok = any("creados en ARIBA" in c["text"] for c in coms)
            print(f"   TC {t['id']}: {len(nombres)} adj, COUPA_ en nombres={any('COUPA_' in n for n in nombres)}, comentario ARIBA={ok}, estado {t['fields']['System.State']}")
        for ht in HT_EN_PRUEBAS:
            print(f"   HT {ht}: {ado.get_wi(ht)['fields']['System.State']}")


if __name__ == "__main__":
    corregir() if "--corregir" in sys.argv else main()
