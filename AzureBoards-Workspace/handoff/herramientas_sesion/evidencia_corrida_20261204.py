# -*- coding: utf-8 -*-
"""
evidencia_corrida_20261204.py - Evidence (Excel + JSON + log) and ADO comment for the runs of 2026-12-04, executed after the
base URL of rda-medications-ms was restored to the real Government proxy:
  04_casos_bundle.py --caso sin_referencias  (20261204_104722)
  04_casos_bundle.py --caso ips_encontrada   (20261204_104811)

  TC 1258890  HT 1242643  Practitioner acoplado aunque el mensaje no traia la referencia
  TC 1258881  HT 1242640  Patient: el ms rellena subject.reference
  TC 1303658  HT 1282949  Encounter: el ms rellena encounter
  TC 1258884  HT 1242641  Resolucion de las dos Organizations (EAPB e IPS)
  TC 1258886  HT 1242641  Resolucion parcial de Organizations (ej.1 natural, ej.2 emulado)

Never changes the TC state. DRY-RUN by default; --aplicar uploads attachments and comments.
  py handoff/herramientas_sesion/evidencia_corrida_20261204.py [--aplicar]
"""
import glob
import json
import os
import re
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(__file__))
os.chdir(RAIZ)
import evidencia_casos_bundle as cb  # noqa: E402
import evidencia_flujo_completo as base  # noqa: E402
import evidencia_sin_referencias as esr  # noqa: E402
from evidencia_flujo_completo import Log, fila  # noqa: E402
from qa_core import ADO, Config  # noqa: E402

FECHA = "20261204"
MARCA = "Ejecución QA 2026-12-04 (URL base restaurada)"
cb.MARCA = MARCA
SALIDA = os.path.join(RAIZ, "paquete_vicent", "output", "04_casos_bundle")
CARP_SR = glob.glob(os.path.join(SALIDA, "20261204_104722", "sin_referencias"))[0]
CARP_IPS = glob.glob(os.path.join(SALIDA, "20261204_104811", "ips_encontrada"))[0]


def f_1258884(sp, B):
    lg, pub, ent = sp
    o, linea = cb.orgs(lg)
    cid = re.search(r"compositionId=([\w-]+)", lg.buscar("Composition detail processed")).group(1)
    bun = B[cid]
    ids = {x["rol"]: x["id"] for x in bun["organizaciones"]}
    f = [fila("Precondición: el Bundle del RDA contiene las dos Organizations (EAPB e IPS Prestadora), verificado con GET /composition/{id}/document",
              "EAPB + IPS en el Bundle", f"Organizations del Bundle: {sorted(ids)} · Composition {cid}", sorted(ids) == ["EAPB", "IPS"])]
    for slice_, rol, etiqueta in (("EAPB", "EAPB", "requester (EAPB)"), ("CARE_DELIVERY_ORGANIZATION", "IPS", "supportingInformation:CareDeliveryOrganization (IPS Prestadora)")):
        v = o.get(slice_)
        esperado = f"COUPLED Organization/{ids.get(rol)}"
        f.append(fila(f"Referencia acoplada en {etiqueta}", esperado, f"{v[0]} {v[1]}" if v else "no aparece",
                      bool(v) and v[0] == "COUPLED" and v[1] == f"Organization/{ids.get(rol)}"))
    f.append(fila("Registra en logs el Organization.id resuelto y el rol asignado de cada entidad", "línea «Organization references resolved» con ids y roles",
                  (Log.msg(linea)[:230] if linea else "no aparece"),
                  bool(linea) and all(i in linea for i in ids.values()) and "bundleAvailable=true" in linea))
    f.append(cb.sin_consulta(lg, "Organization references resolved", "las Organizations"))
    p = o.get("PHARMACY")
    f.append(fila("Gestor farmacéutico (informativo: el criterio de este TC cubre EAPB e IPS)", "informativo",
                  f"{p[0]} {p[1]}" if p else "no aparece", False,
                  "El gestor no está en el Bundle y queda desacoplado; el MedicationRequestAddressing se marca DECOUPLED.", estado="INFO"))
    return f


def f_1258886(sp_ips, sp_sr, B):
    lgA, pubA, _ = sp_ips
    lgB, pubB, _ = sp_sr
    oA, _ = cb.orgs(lgA)
    oB, _ = cb.orgs(lgB)
    cid = re.search(r"compositionId=([\w-]+)", lgA.buscar("Composition detail processed")).group(1)
    bun = B[cid]
    reps = next(x["identificadores"] for x in bun["organizaciones"] if x["rol"] == "IPS")
    reps_ips = next((i["valor"] for i in reps if "CodigoPrestador" in i["codigos"]), "?")
    f = [fila(f"Ej.1 — Precondición: el Bundle contiene EAPB e IPS (REPS {reps_ips}) y no contiene gestor (mensaje {pubA['messageId']}, paciente CC 1037600201)",
              "EAPB + IPS, sin gestor farmacéutico", f"Organizations del Bundle: {sorted(x['rol'] for x in bun['organizaciones'])}",
              sorted(x["rol"] for x in bun["organizaciones"]) == ["EAPB", "IPS"])]
    for sl, esp, ref in (("EAPB", "COUPLED", "Organization/"), ("CARE_DELIVERY_ORGANIZATION", "COUPLED", "Organization/"), ("PHARMACY", "DECOUPLED", "#GFA-860007336")):
        v = oA.get(sl)
        f.append(fila(f"Ej.1 — {sl}", f"{esp} {ref}…" if esp == "COUPLED" else f"{esp} {ref}", f"{v[0]} {v[1]}" if v else "no aparece",
                      bool(v) and v[0] == esp and v[1].startswith(ref)))
    lbA = lgA.buscar("MedicationRequestAddressing built")
    f.append(fila("Ej.1 — Marca el recurso como desacoplado y registra qué quedó sin resolver", "mode=DECOUPLED; PHARMACY en unresolvedReferences",
                  re.search(r"mode=\w+.*?unresolvedReferences=\[[^\]]*\]", lbA).group(0) if lbA else "no aparece",
                  bool(lbA) and "mode=DECOUPLED" in lbA and "PHARMACY" in lbA))
    f.append(fila(f"Ej.2 (EMULADO) — Precondición: el Bundle no trae la IPS 0500104259 del mensaje ni el gestor (mensaje {pubB['messageId']}, paciente CC 1037600201)",
                  "sin IPS 0500104259 ni gestor 860007336 en el Bundle", f"La IPS del Bundle es REPS {reps_ips}; el mensaje envió 0500104259",
                  reps_ips != "0500104259",
                  "Emulación: el criterio pide un Bundle con solo la EAPB; en QA el Bundle trae otra IPS y el mensaje usa un código de IPS que no coincide con ella."))
    for sl, esp, ref in (("EAPB", "COUPLED", "Organization/"), ("CARE_DELIVERY_ORGANIZATION", "DECOUPLED", "#0500104259"), ("PHARMACY", "DECOUPLED", "#GFA-860007336")):
        v = oB.get(sl)
        f.append(fila(f"Ej.2 — {sl}", f"{esp} {ref}…" if esp == "COUPLED" else f"{esp} {ref}", f"{v[0]} {v[1]}" if v else "no aparece",
                      bool(v) and v[0] == esp and v[1].startswith(ref)))
    lbB = lgB.buscar("MedicationRequestAddressing built")
    f.append(fila("Ej.2 — Marca el recurso como desacoplado y registra qué quedó sin resolver", "mode=DECOUPLED; IPS y PHARMACY en unresolvedReferences",
                  re.search(r"mode=\w+.*?unresolvedReferences=\[[^\]]*\]", lbB).group(0) if lbB else "no aparece",
                  bool(lbB) and "mode=DECOUPLED" in lbB and "CARE_DELIVERY_ORGANIZATION" in lbB and "PHARMACY" in lbB))
    f.append(cb.sin_consulta(lgA, "Organization references resolved", "las Organizations (ej.1)"))
    f.append(cb.sin_consulta(lgB, "Organization references resolved", "las Organizations (ej.2)"))
    return f


def main():
    aplicar = "--aplicar" in sys.argv
    sr, ips = cb.cargar(CARP_SR), cb.cargar(CARP_IPS)
    B = json.load(open(cb.BUNDLES, encoding="utf-8"))
    pub_sr = (f"Mensaje {sr[1]['messageId']} publicado {sr[1]['publicado_cot']} COT (paciente CC 1037600201, sin referencias gubernamentales), "
              "con la URL base del micro restaurada al proxy real del Gobierno.")
    pub_ips = (f"Mensaje {ips[1]['messageId']} publicado {ips[1]['publicado_cot']} COT (paciente CC 1037600201, IPS 9100100196, gestor 860007336).")
    plan = [(1258890, "HT 1242643 - Resolver Referencias Practitioner desde el Bundle del RDA", esr.f_practitioner(sr),
             pub_sr + " Refuerza el cierre: el ms resuelve el Practitioner y lo acopla aunque el mensaje no traía la referencia."),
            (1258881, "HT 1242640 - Resolver Referencias Patient desde el Bundle del RDA", cb.f_complemento_patient(sr), "Evidencia complementaria. " + pub_sr),
            (1303658, "HT 1282949 - Resolver Referencia al Encounter desde el Bundle del RDA", cb.f_complemento_encounter(sr), "Evidencia complementaria. " + pub_sr),
            (1258884, "HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", f_1258884(ips, B), pub_ips),
            (1258886, "HT 1242641 - Resolver Referencias Organization desde el Bundle del RDA", f_1258886(ips, sr, B),
             f"Ej.1: {pub_ips} Ej.2 (emulado): mensaje {sr[1]['messageId']} ({sr[1]['publicado_cot']} COT).")]
    out = os.path.join("output", f"casos_bundle_{FECHA}", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log_sr, log_ips = sr[0].redactado(), ips[0].redactado()
    ruta_sr = os.path.join(out, f"Log_rda_medications_sin_referencias_{FECHA}.txt")
    ruta_ips = os.path.join(out, f"Log_rda_medications_ips_encontrada_{FECHA}.txt")
    open(ruta_sr, "w", encoding="utf-8").write("\n".join(log_sr) + "\n")
    open(ruta_ips, "w", encoding="utf-8").write("\n".join(log_ips) + "\n")
    ado = ADO(Config())
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}] salida local: {os.path.abspath(out)}\n")
    resumen = []
    for tc, ht, filas, intro in plan:
        wi = ado.get_wi(tc)
        titulo, estado = wi["fields"]["System.Title"], wi["fields"]["System.State"]
        ver = cb.veredicto(filas)
        con_ips = tc in (1258884, 1258886)
        logs = [(ruta_ips, f"Log_rda_medications_TC_{tc}_ips_encontrada_{FECHA}.txt")] if tc == 1258884 else \
               [(ruta_ips, f"Log_rda_medications_TC_{tc}_ips_encontrada_{FECHA}.txt"), (ruta_sr, f"Log_rda_medications_TC_{tc}_sin_referencias_{FECHA}.txt")] if tc == 1258886 else \
               [(ruta_sr, f"Log_rda_medications_TC_{tc}_sin_referencias_{FECHA}.txt")]
        xl, js = f"Evidencia_TC_{tc}_{FECHA}.xlsx", f"TC_{tc}_{FECHA}.json"
        pub, log_red = (ips[1], log_ips) if con_ips else (sr[1], log_sr)
        base.guardar_xlsx(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), tc, titulo, ht, pub, filas, log_red, ver)
        json.dump({"tc": tc, "titulo": titulo, "ht": ht, "resultado": ver, "mensaje": pub["messageId"],
                   "validaciones": [dict(zip(("validacion", "esperado", "obtenido", "resultado", "nota"), x)) for x in filas]},
                  open(os.path.join(out, f"TC_{tc}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"TC {tc} [{estado}] {titulo}\n   {ht}\n   veredicto: {ver} · estado: sin cambio")
        for x in filas:
            print(f"   {x[3]:<9} {x[0][:105]}")
        resumen.append(tc)
        previos = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if MARCA in previos:
            print("   OMITIDO: ya tiene el comentario de este lote.\n")
            continue
        if not aplicar:
            print(f"   (dry-run) se subirían: {xl}, {js}, {len(logs)} log(s) + comentario\n")
            continue
        adj = []
        for ruta, nombre in [(os.path.join(out, f"Evidencia_TC_{tc}.xlsx"), xl), (os.path.join(out, f"TC_{tc}.json"), js)] + logs:
            url = ado.subir_attachment(ruta, nombre)
            ok = bool(url) and ado.vincular_attachment(tc, url, nombre)
            print(f"   adjunto {nombre}: {'OK' if ok else 'ERROR'}")
            if ok:
                adj.append((nombre, url))
        ok_c = ado.comentar(tc, cb.comentario(tc, titulo, ht, intro, filas, ver, adj, "Comentario de evidencia: el estado del TC no cambia."))
        print(f"   comentario: {'OK' if ok_c else 'NO PUBLICADO'}\n")
    if aplicar:
        print("Verificación en ADO:")
        for w in ado.get_varios(resumen):
            print(f"   TC {w['id']}: {w['fields']['System.State']} · {sum(1 for r in w.get('relations', []) if r['rel'] == 'AttachedFile')} adjuntos")
    else:
        print("Para escribir en ADO: agregar --aplicar (solo con el 'aplica' del usuario).")


if __name__ == "__main__":
    main()
