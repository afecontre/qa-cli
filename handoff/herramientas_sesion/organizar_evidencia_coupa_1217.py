"""Reparte la evidencia E2E del 2026-12-17 con contratos creados en COUPA (comentario 24394535 del TC 1326941)
entre los TC del componente integrador (Feature 1312395).
- 10 capturas se vinculan como AttachedFile reutilizando el blob ya pegado en el comentario.
- Las 2 capturas de Postman (03 y 10) traen el x-apikey visible: se suben versiones tapadas
  (output/HT_1312654/20261217_coupa/) y, con --limpiar-comentario, se reemplazan en el comentario original.
- La captura 04 (log Cloud Run) NO se usa: el registro es del contrato 439 (idContratoSiifa 338130), no del 458.
- Comentario HTML por TC + cambio de estado según PLAN.
Uso: python organizar_evidencia_coupa_1217.py                       (dry-run)
     python organizar_evidencia_coupa_1217.py --aplicar [--limpiar-comentario]"""
import os
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
sys.stdout.reconfigure(encoding="utf-8")
from qa_core import ADO, Config  # noqa: E402

BASE = "https://dev.azure.com/SuraColombia/985807ad-7ff9-438d-849c-794c9bbc50f4/_apis/wit/attachments/"
DIR = r"C:\Sura\AzureBoards-Workspace\output\HT_1312654\20261217_coupa"
COMENTARIO_ORIGEN = (1326941, 24394535)
FIRMA = "<div>— Andrés Contreras, QA</div>"

# n: (guid existente o None si se sube archivo local, nombre adjunto, qué muestra)
IMG = {
    1: ("488c09a0-d037-440a-a125-996990d35c3f", "COUPA_01_EPS_458_SIIFA-COUPA-5_publicado.png",
        "COUPA (sura-test): contrato EPS SIIFA-COUPA-5, N.º 458, EPS SURAMERICANA S.A, publicado"),
    2: ("97cae6b8-ef2d-458a-8cc9-31798f6c963a", "COUPA_02_Convenios_458_vigente.png",
        "Convenios (saludweblab): contrato 458 del prestador 811007832 VIGENTE, creado 2026/12/17 15:54:38"),
    3: (None, "COUPA_03_Postman_procurement_2056_EPS.png",
        "Postman: POST /v1/jobs/start-process?process=procurement → 202 'Proceso PROCUREMENT iniciado correctamente' (2026-12-17T20:56:08Z). x-apikey oculto"),
    5: ("1260eedb-d250-4077-8f73-044e798cb90b", "COUPA_05_SIIFA_458_listado_EPS_SURA.png",
        "SIIFA: contrato 458 (ID 338144), contratante EPS SURA (800088702), contratista 811007832, En creación, suscripción 2026-12-17"),
    6: ("aae58e25-4955-414d-a44e-15d3f20e7fef", "COUPA_06_SIIFA_458_poblacion_13.png",
        "SIIFA: población cubierta del contrato 458, 13 registros del 2026-12-17"),
    7: ("b4ad4f6b-e038-46db-8fcb-051271270017", "COUPA_07_ARL_461_SIIFA-COUPA-ARL-2.png",
        "COUPA (sura-test): contrato ARL SIIFA-COUPA-ARL-2, N.º 461, Seguros de vida Suramericana S.A.-RAMO ARL"),
    8: ("00ef895c-0b7f-4e81-8d14-39e24b758f35", "COUPA_08_ARL_461_vigencia.png",
        "COUPA: vigencia del 461 (inicia 17/12/2026, vence 31/01/2027, renovación automática)"),
    9: ("f0620e24-66aa-4814-ad50-e0a66e710146", "COUPA_09_OHI_811007832_461.png",
        "OHI (uat-Claims): prestador 811007832 con el contrato 461 en Datos Contrato"),
    10: (None, "COUPA_10_Postman_procurement_2110_ARL.png",
         "Postman: POST /v1/jobs/start-process?process=procurement → 202 (2026-12-17T21:10:12Z). x-apikey oculto"),
    11: ("d80adbfa-a22f-4ba7-8a9a-8e7b5f6795db", "COUPA_11_SIIFA_461_listado_SegurosVida.png",
         "SIIFA: contrato 461 (ID 338145), contratante SEGUROS DE VIDA SURAMERICANA S.A. (890903790), En creación, 2026-12-17"),
    12: ("0886e2d5-d1ce-4907-8f17-96dfcb4d8e68", "COUPA_12_SIIFA_461_poblacion.png",
         "SIIFA: población cubierta del contrato 461 (Medellín), registrada 2026-12-17 16:10:25"),
}
# guid original con apikey -> n de la versión tapada (para --limpiar-comentario)
CON_APIKEY = {"aaf6f726-c7a3-4154-925e-a684da06aedf": 3, "b453be69-1b48-4ec3-b045-7d4c55f73358": 10}
CAPTURA_439 = "3c7dd7fd-5de8-4780-b440-88f80e18a5ef"  # captura 04: log del contrato 439, se marca
NOTA_439 = "*Nota QA: la siguiente captura corresponde al contrato 439 (idContratoSiifa 338130), no al 458.*\n\n"

# tc: (titulo, HT, imágenes, cubre, pendiente o "", estado destino o None)
PLAN = {
    1326941: ("Consulta exitosa del listado de contratos por fecha recuperando todos los identificadores",
              "1312654 HT - Implementar API Listado contratos por fecha COUPA",
              [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12],
              "Los contratos 458 (EPS) y 461 (ARL) creados en COUPA el 17/12 llegaron a SIIFA, cada uno una sola vez en el listado de contratos, "
              "tras invocar el job con process=procurement.",
              "Pendiente análisis de QA sobre la corrida del 17/12 antes de cerrar el caso.", None),
    1326935: ("Ejecución exitosa del flujo de Convenios y OHI usando información contractual de COUPA",
              "1312659 HT - Ajuste flujo Convenios y OHI",
              [1, 2, 3, 7, 9, 10],
              "Contrato EPS de COUPA (458) VIGENTE en Convenios y contrato ARL de COUPA (461) registrado en OHI.",
              "Pendiente análisis de QA sobre la corrida del 17/12 antes de cerrar el caso.", None),
    1326950: ("Ejecución exitosa del flujo inicial de contratos por la vía COUPA sin dependencias a ARIBA",
              "1312658 HT - Ajuste y mejora en el flujo inicial ARIBA y MASIVO",
              [3, 10, 5, 11],
              "El job start-process con process=procurement responde 202 y los contratos de COUPA (458 EPS y 461 ARL) "
              "llegan a SIIFA. La corrida no usa process=ariba.",
              "", "Cerrado"),
    1326938: ("Consulta exitosa del detalle de contrato en COUPA con mapeo correcto hacia el modelo SIIFA",
              "1312655 HT - Ajuste flujo Buscar par en COUPA",
              [1, 7, 8, 5, 6, 11, 12],
              "Los contratos de COUPA llegan a SIIFA con número (458/461), contratante, contratista, fecha de suscripción y población cubierta.",
              "Falta comparar campo por campo (valor, vigencia) el detalle de COUPA contra lo registrado en SIIFA.", None),
    1326929: ("Homologación exitosa de área solicitante y compañía contratante según valores de COUPA",
              "1312656 HT - Homologación área solicitante y compañía contratante",
              [1, 5, 7, 9, 11],
              "Con contratos de COUPA, la compañía contratante queda en SIIFA así: EPS SURAMERICANA S.A → EPS SURA; "
              "Seguros de vida Suramericana S.A.-RAMO ARL → SEGUROS DE VIDA SURAMERICANA S.A.",
              "Falta validar la homologación del área solicitante contra la tabla de equivalencias.", None),
}
HT_A_EN_PRUEBAS = [1312655, 1312656, 1312658]  # QA solo mueve Disponible pruebas -> En pruebas


def comentario(tc, titulo, ht, imgs, cubre, pendiente, estado):
    filas = "".join(f"<tr><td>{IMG[n][1]}</td><td>{IMG[n][2]}</td></tr>" for n in imgs)
    res = ("<div><b>Resultado:</b> EXITOSO. Se cierra el caso.</div>" if estado == "Cerrado"
           else f"<div><b>Pendiente:</b> {pendiente}</div>")
    return (f"<div><b>Evidencia QA – TC {tc} (COUPA)</b>: {titulo}</div>"
            f"<div>HT {ht}. Ejecución E2E del integrador SIIFA con contratos creados en COUPA (sura-test), "
            f"EPS (458) y ARL (461), ambiente de pruebas, 2026-12-17 (origen: TC 1326941 Consulta exitosa del listado de contratos por fecha recuperando todos los identificadores). "
            f"Atiende el pendiente de repetir la prueba con contratos de COUPA.</div><br>"
            f"<table border='1' cellpadding='4' style='border-collapse:collapse'>"
            f"<tr style='background:#DDEBF7'><th>Adjunto</th><th>Qué muestra</th></tr>{filas}</table><br>"
            f"<div><b>Cubre:</b> {cubre}</div>{res}<br>{FIRMA}")


def main():
    aplicar = "--aplicar" in sys.argv
    limpiar = "--limpiar-comentario" in sys.argv
    ado = ADO(Config()); H = ado._headers()
    print("MODO:", "APLICAR" if aplicar else "DRY-RUN", "| limpiar comentario:", limpiar, "\n")

    # 1. subir las versiones tapadas
    urls = {n: BASE + g for n, (g, _, _) in IMG.items() if g}
    for n, (g, nombre, _) in IMG.items():
        if g:
            continue
        ruta = os.path.join(DIR, nombre)
        print(f"subir {nombre} ({os.path.getsize(ruta)} bytes, apikey tapado)")
        if aplicar:
            urls[n] = ado.subir_attachment(ruta, nombre)
            print("   ->", "OK" if urls[n] else "ERROR")
            if not urls[n]:
                sys.exit("No se pudo subir; no se sigue.")

    # 2. adjuntos + comentario + estado por TC
    actuales = {t["id"]: t for t in ado.get_varios(list(PLAN), relations=True)}
    for tc, (titulo, ht, imgs, cubre, pend, estado) in PLAN.items():
        t = actuales[tc]
        ya = {r["url"].rsplit("/", 1)[-1].split("?")[0] for r in t.get("relations", []) if r["rel"] == "AttachedFile"}
        nuevos = [n for n in imgs if not (IMG[n][0] and IMG[n][0] in ya)]
        print(f"\nTC {tc} {titulo} [{t['fields']['System.State']} -> {estado or 'sin cambio'}] (HT {ht.split()[0]})")
        print(f"   vincular {len(nuevos)}: {[IMG[n][1] for n in nuevos]}")
        print(f"   comentario: cubre={cubre[:100]}... | {'EXITOSO' if estado == 'Cerrado' else 'pendiente: ' + pend[:80]}")
        if aplicar:
            ok = all(ado.vincular_attachment(tc, urls[n], IMG[n][1]) for n in nuevos)
            okc = ado.comentar(tc, comentario(tc, titulo, ht, imgs, cubre, pend, estado))
            oke = ado.set_estado(tc, estado) if estado and t["fields"]["System.State"] != estado else True
            print(f"   -> adjuntos {'OK' if ok else 'ERROR'} | comentario {'OK' if okc else 'ERROR'} | estado {'OK' if oke else 'ERROR'}")

    # 3. HT que se están probando
    for ht in HT_A_EN_PRUEBAS:
        f = ado.get_wi(ht)["fields"]
        accion = "-> En pruebas" if f["System.State"] == "Disponible pruebas" else "no se toca"
        print(f"\nHT {ht} {f['System.Title'][:70]}: {f['System.State']} {accion}")
        if aplicar and f["System.State"] == "Disponible pruebas":
            print("   ", "OK" if ado.set_estado(ht, "En pruebas") else "ERROR")

    # 4. quitar las capturas con apikey del comentario original
    wid, cid = COMENTARIO_ORIGEN
    url_c = ado._wit(f"workItems/{wid}/comments/{cid}?api-version=7.1-preview.4")
    texto = ado._req("GET", url_c, headers=H, timeout=60).json()["text"]
    hay = [g for g in CON_APIKEY if g in texto]
    print(f"\nComentario {cid} del TC {wid}: {len(hay)} captura(s) con apikey visible -> "
          f"{'reemplazar por la versión tapada' if limpiar else 'NO se toca (usar --limpiar-comentario)'}")
    marca = CAPTURA_439 in texto and NOTA_439.strip() not in texto
    print(f"   captura 04 (contrato 439): {'agregar nota antes de la imagen' if marca else 'sin cambio'}")
    fmt = ado._req("GET", url_c, headers=H, timeout=60).json().get("format", "markdown")
    if aplicar and limpiar and (hay or marca):
        if marca:
            ini = texto.rfind("![", 0, texto.index(CAPTURA_439))
            texto = texto[:ini] + NOTA_439 + texto[ini:]
        for g in hay:
            n = CON_APIKEY[g]
            viejo = next(u for u in texto.split("(") if g in u).split(")")[0]
            texto = texto.replace(viejo, urls[n] + "?fileName=" + IMG[n][1])
        url_p = url_c.replace("?api-version", f"?format={fmt}&api-version")
        r = ado._req("PATCH", url_p, headers=H, json={"text": texto}, timeout=60)
        print("   ->", r.status_code)

    if aplicar:  # verificación
        print("\nVERIFICACIÓN")
        for t in ado.get_varios(list(PLAN), relations=True):
            n = sum(1 for r in t.get("relations", []) if r["rel"] == "AttachedFile")
            coms = ado._req("GET", ado._wit(f"workItems/{t['id']}/comments?api-version=7.1-preview.4"), headers=H, timeout=60).json()["comments"]
            print(f"   TC {t['id']}: {n} adjuntos | estado {t['fields']['System.State']} | comentario COUPA={any('(COUPA)</b>' in c['text'] for c in coms)}")
        for ht in HT_A_EN_PRUEBAS:
            print(f"   HT {ht}: {ado.get_wi(ht)['fields']['System.State']}")
        texto = ado._req("GET", url_c, headers=H, timeout=60).json()["text"]
        print(f"   comentario {cid}: capturas con apikey restantes = {sum(g in texto for g in CON_APIKEY)}")


if __name__ == "__main__":
    main()
