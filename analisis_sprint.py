# -*- coding: utf-8 -*-
"""
analisis_sprint.py - Analisis QA de inicio de sprint: alcance, riesgo, prioridad y brechas.

SOLO LECTURA de Azure DevOps. Para cada HT/HU del sprint y del area del frente revisa:
  - criterio de aceptacion (y cuantos "Escenario N" tiene),
  - casos de prueba hijos (cuantos, cuales en Gherkin, cuantos asignados a mi),
  - esfuerzo, cumplimiento regulatorio, integraciones externas (por el titulo/descripcion),
  - estado (Disponible pruebas = urgente para QA).
Calcula un puntaje de riesgo con reglas explicitas (ver PESOS) y sugiere la accion QA.

Salida en output/analisis_sprint/<sprint>_<frente>_<ts>/: analisis.xlsx, datos.json, analisis.md

Uso:
    py analisis_sprint.py --frente siifa --mias
    py analisis_sprint.py --frente rda --siguiente            (el sprint que viene)
    py analisis_sprint.py --frente rda --sprint "Sprint 4 Q4 2026" --incluir 1242640
"""
import argparse
import datetime as dt
import json
import os
import re

from qa_core import ADO, Config, API, limpiar_html, es_gherkin
from informe_cierre_sprint import (FRENTES, EXCLUIR_TITULO, TIPOS_HISTORIA, TIPO_TC,
                                   wiql, resolver_sprint, hijos, upn, cat_tc)

# Integraciones externas: mas puntos de falla y datos que QA no controla
INTEGRACIONES = ["apigee", "coupa", "sap", "ministerio", "gobierno", "rabbit", "pub/sub", "pubsub",
                 "ohi", "ariba", "fhir", "healthcare", "firestore", "cosmos", "mongo", "saludweb", "entra id"]

# Reglas de puntaje (transparentes; ajustar aqui si el equipo decide otro criterio)
PESOS = {
    "sin_criterio": 3,          # no hay criterio de aceptacion: no hay oraculo
    "sin_tc": 3,                # no hay casos de prueba
    "tc_menos_que_escenarios": 2,
    "tc_no_gherkin": 1,         # al menos un TC sin Gherkin
    "integracion_externa": 2,
    "esfuerzo_alto": 2,         # >= 8 puntos
    "esfuerzo_medio": 1,        # >= 5 puntos
    "regulatorio": 1,
    "disponible_pruebas": 2,    # ya esta en LABO esperando a QA
    "impedimento": 1,
}
UMBRAL_ALTA, UMBRAL_MEDIA = 8, 5


def analizar_ht(w, tcs_wi, mi_upn):
    f = w["fields"]
    titulo = f.get("System.Title", "")
    estado = f.get("System.State", "")
    criterio = limpiar_html(f.get("Microsoft.VSTS.Common.AcceptanceCriteria", "") or "")
    desc = limpiar_html(f.get("System.Description", "") or "")
    escenarios = len(set(re.findall(r"escenario\s*(\d+)", criterio, re.I))) or (
        len(re.findall(r"\bscenario\b", criterio, re.I)))
    texto = f"{titulo} {desc}".lower()
    integ = sorted({k for k in INTEGRACIONES if k in texto})
    try:
        puntos = float(f.get("Custom.PuntosdeEsfuerzo") or 0)
    except (TypeError, ValueError):
        puntos = 0.0
    regulatorio = str(f.get("Custom.Lahistoriacorrespondeauncumplimientoregulatorio", "")).lower() in ("si", "sí")

    tcs = [{"id": t["id"], "titulo": t["fields"].get("System.Title"), "estado": t["fields"].get("System.State"),
            "cat": cat_tc(t["fields"].get("System.State")), "gherkin": es_gherkin(t),
            "mio": upn(t["fields"]) == mi_upn} for t in tcs_wi]

    motivos, score = [], 0

    def suma(clave, texto_motivo):
        nonlocal score
        score += PESOS[clave]
        motivos.append(f"{texto_motivo} (+{PESOS[clave]})")

    if len(criterio) < 30:
        suma("sin_criterio", "sin criterio de aceptación")
    if not tcs:
        suma("sin_tc", "sin casos de prueba")
    elif escenarios and len(tcs) < escenarios:
        suma("tc_menos_que_escenarios", f"{len(tcs)} TC para {escenarios} escenarios")
    if tcs and not all(t["gherkin"] for t in tcs):
        suma("tc_no_gherkin", f"{sum(not t['gherkin'] for t in tcs)} TC sin Gherkin")
    if integ:
        suma("integracion_externa", "integra con " + ", ".join(integ))
    if puntos >= 8:
        suma("esfuerzo_alto", f"esfuerzo {puntos:g} pts")
    elif puntos >= 5:
        suma("esfuerzo_medio", f"esfuerzo {puntos:g} pts")
    if regulatorio:
        suma("regulatorio", "cumplimiento regulatorio")
    if estado.lower() == "disponible pruebas":
        suma("disponible_pruebas", "ya en Disponible pruebas")
    if estado.lower() == "impedimento":
        suma("impedimento", "en Impedimento")

    prioridad = "Alta" if score >= UMBRAL_ALTA else "Media" if score >= UMBRAL_MEDIA else "Baja"

    # accion QA sugerida (la primera que aplique en este orden)
    e = estado.lower()
    todos_cerrados = bool(tcs) and all(t["cat"] == "cerrado" for t in tcs)
    if e in ("certificado", "cerrado"):
        prioridad, score = "Cerrada", 0
        accion = "Ninguna: ya la gestionó el PO"
    elif todos_cerrados and e in ("en pruebas", "disponible pruebas"):
        prioridad = "Baja"
        faltan = f" (ojo: {escenarios} escenarios y {len(tcs)} TC)" if escenarios > len(tcs) else ""
        accion = "Avisar al PO para certificar" + faltan
    elif len(criterio) < 30:
        accion = "Pedir criterio de aceptación al PO antes de diseñar"
    elif not tcs:
        accion = "Diseñar TC (qa-cli.py / refinar-casos-gherkin)"
    elif (escenarios and len(tcs) < escenarios) or not all(t["gherkin"] for t in tcs):
        accion = "Refinar TC contra el criterio (skill refinar-casos-gherkin)"
    elif e == "disponible pruebas":
        accion = "Pasar a En pruebas y ejecutar (skill ejecutar-ht-con-evidencia)"
    elif e == "en pruebas" and any(t["cat"] != "cerrado" for t in tcs):
        accion = "Continuar ejecución de TC abiertos"
    elif e == "impedimento":
        accion = "Revisar motivo del impedimento en la Discussion"
    elif e in ("new", "nuevo", "planeado", "en progreso", "active"):
        accion = "Preparar datos de prueba; esperar Disponible pruebas"
    else:
        accion = "Listo para avisar al PO" if tcs and all(t["cat"] == "cerrado" for t in tcs) else "Revisar"

    return {"id": w["id"], "tipo": f.get("System.WorkItemType"), "titulo": titulo, "estado": estado,
            "escenarios": escenarios, "tcs": tcs, "puntos": puntos, "regulatorio": regulatorio,
            "integraciones": integ, "score": score, "prioridad": prioridad, "motivos": motivos, "accion": accion}


def siguiente_sprint(ado, sprint_path):
    c = ado.cfg
    url = f"{c.base}/{c.project}/_apis/wit/classificationnodes/Iterations?$depth=4&api-version={API}"
    nodos = []

    def walk(n, ruta):
        ruta = ruta + [n["name"]]
        at = n.get("attributes") or {}
        if at.get("startDate"):
            nodos.append(("\\".join(ruta), at["startDate"][:10], (at.get("finishDate") or "")[:10]))
        for ch in n.get("children", []):
            walk(ch, ruta)

    walk(ado._req("GET", url, headers=ado._headers(), timeout=60).json(), [])
    padre = sprint_path.rsplit("\\", 1)[0]
    hermanos = sorted([x for x in nodos if x[0].rsplit("\\", 1)[0] == padre], key=lambda x: x[1])
    actual = next((i for i, x in enumerate(hermanos) if x[0] == sprint_path), None)
    if actual is None or actual + 1 >= len(hermanos):
        raise SystemExit("[ERROR] No hay sprint siguiente configurado.")
    return hermanos[actual + 1]


def escribir_salidas(out, ctx):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    fill = lambda c: PatternFill("solid", start_color=c, end_color=c)
    col = {"Alta": "FFC7CE", "Media": "FFEB9C", "Baja": "C6EFCE", "Cerrada": "DDEBF7"}
    wb = Workbook()
    ws = wb.active
    ws.title = "Priorización"
    ws.append([f"Análisis QA - {ctx['sprint']} ({ctx['frente']})"]); ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"{ctx['sprint_inicio']} a {ctx['sprint_fin']} | generado {ctx['generado']} | fuente ADO (solo lectura)"])
    ws.append([])
    cols = ["Prioridad", "Puntaje", "ID", "Tipo", "Nombre", "Estado", "Escenarios", "# TC", "TC Gherkin", "TC míos",
            "Pts", "Integraciones", "Por qué", "Acción QA sugerida"]
    ws.append(cols)
    for c in ws[ws.max_row]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), fill("1F4E78")
    for h in ctx["hts"]:
        ws.append([h["prioridad"], h["score"], h["id"], h["tipo"], h["titulo"], h["estado"], h["escenarios"],
                   len(h["tcs"]), sum(t["gherkin"] for t in h["tcs"]), sum(t["mio"] for t in h["tcs"]),
                   h["puntos"], ", ".join(h["integraciones"]), "; ".join(h["motivos"]), h["accion"]])
        ws.cell(ws.max_row, 1).fill = fill(col[h["prioridad"]])
    for i, w in enumerate([9, 8, 10, 15, 55, 16, 10, 6, 10, 8, 6, 22, 50, 40]):
        ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows(min_row=4):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A5"

    ws = wb.create_sheet("Reglas de puntaje")
    ws.append(["Regla", "Puntos"])
    for k, v in PESOS.items():
        ws.append([k, v])
    ws.append([]); ws.append([f"Alta >= {UMBRAL_ALTA}", f"Media >= {UMBRAL_MEDIA}"])
    ws.column_dimensions["A"].width = 30
    if ctx["excluidas"]:
        ws = wb.create_sheet("Fuera de alcance")
        ws.append(["ID", "Nombre", "Motivo"])
        for e in ctx["excluidas"]:
            ws.append([e["id"], e["titulo"], e["motivo"]])
        ws.column_dimensions["B"].width = 70
    wb.save(os.path.join(out, "analisis.xlsx"))

    with open(os.path.join(out, "datos.json"), "w", encoding="utf-8") as f:
        json.dump(ctx, f, ensure_ascii=False, indent=2)

    por = {}
    for h in ctx["hts"]:
        por[h["prioridad"]] = por.get(h["prioridad"], 0) + 1
    L = [f"# Análisis QA - {ctx['sprint']} ({ctx['frente']})", "",
         f"Periodo {ctx['sprint_inicio']} a {ctx['sprint_fin']}. {len(ctx['hts'])} HT/HU en alcance: "
         + ", ".join(f"{v} {k}" for k, v in sorted(por.items())) + ".",
         f"Plan de pruebas en el sprint: {', '.join(str(p['id']) + ' - ' + p['titulo'] for p in ctx['planes']) or '**NO EXISTE (crear: regla obligatoria)**'}",
         "", "| Prioridad | HT | Estado | TC/Esc. | Por qué | Acción QA |", "|---|---|---|---|---|---|"]
    for h in ctx["hts"]:
        L.append(f"| {h['prioridad']} ({h['score']}) | {h['id']} - {h['titulo']} | {h['estado']} | "
                 f"{len(h['tcs'])}/{h['escenarios'] or '?'} | {'; '.join(h['motivos'])} | {h['accion']} |")
    if ctx["excluidas"]:
        L += ["", "## Fuera del análisis (revisar; forzar con --incluir)", ""]
        L += [f"- {e['id']} - {e['titulo']} · {e['motivo']}" for e in ctx["excluidas"]]
    L += ["", "## Notas de QA", "", "_Pendiente: riesgos de negocio, dependencias y datos de prueba que no se ven en ADO._", ""]
    with open(os.path.join(out, "analisis.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--frente", choices=sorted(FRENTES))
    p.add_argument("--area")
    p.add_argument("--sprint", help="Nombre del sprint. Por defecto el vigente.")
    p.add_argument("--siguiente", action="store_true", help="Analizar el sprint que sigue al indicado/vigente")
    p.add_argument("--excluir", default="")
    p.add_argument("--incluir", default="")
    p.add_argument("--mias", action="store_true", help="Solo HT con TC asignados a mi o sin TC todavia")
    a = p.parse_args()
    if not (a.frente or a.area):
        p.error("indica --frente o --area")

    ado = ADO(Config())
    area, frente = a.area or FRENTES[a.frente], a.frente or "personalizado"
    sprint_path, ini, fin = resolver_sprint(ado, a.sprint)
    if a.siguiente:
        sprint_path, ini, fin = siguiente_sprint(ado, sprint_path)
    sprint = sprint_path.rsplit("\\", 1)[-1]
    mi_upn = (ado.cfg.get("user_upn") or "afcontreras@sura.com.co").lower()
    excluir = {int(x) for x in a.excluir.split(",") if x.strip()}
    incluir = {int(x) for x in a.incluir.split(",") if x.strip()}
    print(f"[INFO] {sprint} ({ini} a {fin}) | area: {area}")

    q = (f"SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project "
         f"AND [System.AreaPath] UNDER '{area}' AND [System.IterationPath] UNDER '{sprint_path}' "
         f"AND [System.WorkItemType] IN ({', '.join(repr(t) for t in TIPOS_HISTORIA)})")
    items = ado.get_varios(wiql(ado, q), relations=True)

    planes, candidatas, excluidas = [], [], []
    for w in items:
        t = w["fields"].get("System.Title", "")
        if t.lower().startswith("plan de pruebas"):
            planes.append({"id": w["id"], "titulo": t, "estado": w["fields"].get("System.State")})
        elif w["id"] not in incluir and re.match(r"\s*descartad[ao]", t, re.I):
            excluidas.append({"id": w["id"], "titulo": t, "motivo": "descartada"})
        elif w["id"] not in incluir and (w["id"] in excluir or any(re.search(rx, t, re.I) for rx in EXCLUIR_TITULO.get(frente, []))):
            excluidas.append({"id": w["id"], "titulo": t, "motivo": "fuera de alcance QA"})
        else:
            candidatas.append(w)

    hijos_wi = {x["id"]: x for x in ado.get_varios(sorted({i for w in candidatas for i in hijos(w)}), relations=False)}
    hts = []
    for w in candidatas:
        tcs = [hijos_wi[i] for i in hijos(w) if i in hijos_wi and hijos_wi[i]["fields"].get("System.WorkItemType") == TIPO_TC]
        h = analizar_ht(w, tcs, mi_upn)
        if a.mias and w["id"] not in incluir and h["tcs"] and not any(t["mio"] for t in h["tcs"]):
            excluidas.append({"id": w["id"], "titulo": h["titulo"], "motivo": "TC de otra persona"})
            continue
        hts.append(h)
    hts.sort(key=lambda h: (-h["score"], h["id"]))

    ctx = {"frente": frente, "area": area, "sprint": sprint, "sprint_path": sprint_path, "sprint_inicio": ini,
           "sprint_fin": fin, "generado": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "pesos": PESOS,
           "hts": hts, "planes": planes, "excluidas": excluidas}
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = os.path.join(ado.cfg.output_dir, "analisis_sprint",
                       f"{re.sub(r'[^A-Za-z0-9]+', '_', sprint).strip('_')}_{frente}_{ts}")
    os.makedirs(out, exist_ok=True)
    escribir_salidas(out, ctx)
    cnt = {k: sum(h["prioridad"] == k for h in hts) for k in ("Alta", "Media", "Baja", "Cerrada")}
    print(f"[OK] HT: {len(hts)} | Alta {cnt['Alta']} · Media {cnt['Media']} · Baja {cnt['Baja']} · "
          f"Cerradas {cnt['Cerrada']} | "
          f"plan de pruebas: {'sí' if planes else 'NO'}")
    print(f"[OK] Salida: {out}")


if __name__ == "__main__":
    main()
