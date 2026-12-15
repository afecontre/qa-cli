# -*- coding: utf-8 -*-
"""
informe_cierre_sprint.py - Reporte de ejecucion + informe de resultados QA de un sprint.

SOLO LECTURA de Azure DevOps: no cambia estados, no comenta, no adjunta.
Lee las HT/HU del sprint y del area del frente, sus Casos de prueba y Bugs,
y genera en output/cierre_sprint/<sprint>_<frente>_<ts>/:
  - informe_cierre.xlsx  (Resumen, HT, TC, Riesgos; con colores)
  - datos.json           (todo lo consultado, para trazabilidad)
  - informe.md           (borrador del informe; la conclusion la redacta QA)

El resultado de un TC se infiere SOLO de hechos de ADO: estado, adjunto de
evidencia (AttachedFile) y bugs vinculados. En este proceso no existe un campo
Passed/Failed, asi que el informe no afirma "aprobado"/"fallido".

Uso:
    py informe_cierre_sprint.py --frente siifa
    py informe_cierre_sprint.py --frente rda --sprint "Sprint 3 Q4 2026"
    py informe_cierre_sprint.py --frente rda --mias          (solo HT con TC asignados a mi)
    py informe_cierre_sprint.py --area "Gerencia_Tecnologia\\otra_area" --excluir 123,456
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

from qa_core import ADO, Config, API

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

FRENTES = {
    "siifa": "Gerencia_Tecnologia\\t-regulat_crossf-Iniciativa Normativa SIIFA",
    "rda": "Gerencia_Tecnologia\\t-regulat_crossf-iniciativa_normativa_rda_medicamentos_direccion",
}
# En RDA, lo de SaludWeb no es del alcance de QA (ver handoff/memoria/alcance_qa_rda_sin_saludweb.md)
EXCLUIR_TITULO = {"rda": [r"saludweb"]}

TIPOS_HISTORIA = ("Historia técnica", "Historia de usuario", "Historia")
TIPO_TC = "Caso de prueba"
TIPO_BUG = "Bug"

ESTADOS_TC = {
    "cerrado": {"cerrado", "closed", "done"},
    "ejecucion": {"en progreso", "active", "activo", "en pruebas"},
    "bloqueado": {"impedimento", "bloqueado", "blocked"},
    "sin_ejecutar": {"new", "nuevo", "design", "diseño", "ready", "planeado", "listo"},
}
ESTADOS_BUG_CERRADO = {"cerrado", "closed", "resolved", "resuelto", "done", "removed", "descartado"}


def cat_tc(estado):
    e = (estado or "").strip().lower()
    for cat, vals in ESTADOS_TC.items():
        if e in vals:
            return cat
    return "otro"


# ------------------------------------------------------------------ ADO (lectura)
def wiql(ado, query):
    url = ado._wit(f"wiql?api-version={API}")
    r = ado._req("POST", url, headers=ado._headers(), json={"query": query}, timeout=60)
    if r.status_code != 200:
        raise SystemExit(f"[ERROR] WIQL {r.status_code}: {r.text[:300]}")
    return [w["id"] for w in r.json().get("workItems", [])]


def resolver_sprint(ado, nombre):
    """Devuelve (path, inicio, fin). Sin nombre: el sprint vigente hoy."""
    c = ado.cfg
    url = f"{c.base}/{c.project}/_apis/wit/classificationnodes/Iterations?$depth=4&api-version={API}"
    r = ado._req("GET", url, headers=ado._headers(), timeout=60)
    if r.status_code != 200:
        raise SystemExit(f"[ERROR] iteraciones {r.status_code}")
    hoy = dt.date.today().isoformat()
    candidatos = []

    def walk(n, ruta):
        ruta = ruta + [n["name"]]
        at = n.get("attributes") or {}
        ini, fin = (at.get("startDate") or "")[:10], (at.get("finishDate") or "")[:10]
        if nombre and n["name"].strip().lower() == nombre.strip().lower():
            candidatos.append(("\\".join(ruta), ini, fin))
        elif not nombre and ini and fin and ini <= hoy <= fin:
            candidatos.append(("\\".join(ruta), ini, fin))
        for ch in n.get("children", []):
            walk(ch, ruta)

    walk(r.json(), [])
    if not candidatos:
        raise SystemExit(f"[ERROR] No encontre el sprint '{nombre or 'vigente'}'. Pasa --sprint con el nombre exacto.")
    if len(candidatos) > 1:
        # preferir los sprints de 11 dias habiles (los del equipo)
        pref = [x for x in candidatos if "11 días hábiles" in x[0]]
        candidatos = pref or candidatos
    return candidatos[0]


def hijos(wi, rel="System.LinkTypes.Hierarchy-Forward"):
    return [int(r["url"].rsplit("/", 1)[-1]) for r in wi.get("relations") or [] if r.get("rel") == rel]


def relacionados(wi):
    out = []
    for r in wi.get("relations") or []:
        if r.get("rel", "").startswith("System.LinkTypes") and "workItems/" in r.get("url", ""):
            out.append(int(r["url"].rsplit("/", 1)[-1]))
    return out


def tiene_evidencia(wi):
    return any(r.get("rel") == "AttachedFile" for r in wi.get("relations") or [])


def upn(f):
    a = f.get("System.AssignedTo") or {}
    return (a.get("uniqueName") or "").lower() if isinstance(a, dict) else ""


# ------------------------------------------------------------------ analisis
def clasificar_ht(ht, tcs):
    est = ht["estado"].lower()
    if est in ("certificado", "cerrado", "closed"):
        return "Certificada/Cerrada (PO)"
    if est in ("impedimento",):
        return "Impedimento"
    if est in ("new", "nuevo", "planeado", "en progreso", "active"):
        return "En desarrollo (QA no inicia)"
    if not tcs:
        return "Sin casos de prueba"
    cats = [t["cat"] for t in tcs]
    if all(c == "cerrado" for c in cats):
        if all(t["evidencia"] for t in tcs):
            return "Lista para PO" if est in ("en pruebas", "disponible pruebas") else "TC cerrados"
        return "TC cerrados sin evidencia completa"
    if est == "disponible pruebas":
        return "Disponible pruebas (QA no ha iniciado)"
    return "En pruebas con TC abiertos"


def riesgos(hts, plan_ids):
    out = []
    if not plan_ids:
        out.append(("Alta", "-", "No hay work item 'Plan de pruebas' en el area para este sprint (regla: plan obligatorio por sprint)."))
    for h in hts:
        ref = f"{h['id']} - {h['titulo']}"
        abiertos = [t for t in h["tcs"] if t["cat"] != "cerrado"]
        if h["clasificacion"] == "Sin casos de prueba":
            out.append(("Alta", ref, "HT sin casos de prueba hijos."))
        if h["estado"].lower() in ("certificado", "cerrado") and abiertos:
            out.append(("Media", ref, f"HT {h['estado']} con {len(abiertos)} TC sin cerrar: "
                        + ", ".join(f"{t['id']} ({t['estado']})" for t in abiertos)))
        for t in h["tcs"]:
            if t["cat"] == "cerrado" and not t["evidencia"]:
                out.append(("Media", ref, f"TC {t['id']} - {t['titulo']} cerrado sin adjunto de evidencia."))
            if t["cat"] == "bloqueado":
                out.append(("Alta", ref, f"TC {t['id']} - {t['titulo']} en {t['estado']}."))
        for b in h["bugs"]:
            if not b["cerrado"]:
                out.append(("Alta", ref, f"Bug {b['id']} - {b['titulo']} abierto ({b['estado']})."))
        if h["clasificacion"] == "Disponible pruebas (QA no ha iniciado)":
            out.append(("Media", ref, "HT en Disponible pruebas: QA aun no la pasa a En pruebas."))
    orden = {"Alta": 0, "Media": 1, "Baja": 2}
    return sorted(out, key=lambda r: orden[r[0]])


def recolectar(ado, area, sprint_path, excluir_ids, excluir_regex, solo_upn, incluir_ids=frozenset()):
    q = (f"SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = @project "
         f"AND [System.AreaPath] UNDER '{area}' AND [System.IterationPath] UNDER '{sprint_path}' "
         f"AND [System.WorkItemType] IN ({', '.join(repr(t) for t in TIPOS_HISTORIA)})")
    ids = wiql(ado, q.replace('"', "'"))
    items = ado.get_varios(ids, relations=True)

    planes, historias, excluidas = [], [], []
    for w in items:
        f = w["fields"]
        titulo = f.get("System.Title", "")
        if titulo.lower().startswith("plan de pruebas"):
            planes.append({"id": w["id"], "titulo": titulo, "estado": f.get("System.State")})
            continue
        forzada = w["id"] in incluir_ids
        if not forzada and re.match(r"\s*descartad[ao]", titulo, re.I):
            excluidas.append({"id": w["id"], "titulo": titulo, "motivo": "descartada"})
            continue
        if not forzada and (w["id"] in excluir_ids or any(re.search(rx, titulo, re.I) for rx in excluir_regex)):
            excluidas.append({"id": w["id"], "titulo": titulo, "motivo": "fuera de alcance QA"})
            continue
        w["_forzada"] = forzada
        historias.append(w)

    # hijos (TC y Bug) de todas las historias en un solo lote
    hijo_ids = sorted({i for w in historias for i in hijos(w)})
    hijos_wi = {w["id"]: w for w in ado.get_varios(hijo_ids, relations=True)}
    # bugs vinculados a los TC (hijos o relacionados)
    rel_ids = sorted({i for w in hijos_wi.values()
                      if w["fields"].get("System.WorkItemType") == TIPO_TC
                      for i in relacionados(w)} - set(hijos_wi))
    extra = {w["id"]: w for w in ado.get_varios(rel_ids, relations=False)}

    def bug_dict(b):
        f = b["fields"]
        return {"id": b["id"], "titulo": f.get("System.Title"), "estado": f.get("System.State"),
                "cerrado": (f.get("System.State") or "").lower() in ESTADOS_BUG_CERRADO}

    hts = []
    for w in historias:
        f = w["fields"]
        tcs, bugs = [], {}
        for hid in hijos(w):
            h = hijos_wi.get(hid)
            if not h:
                continue
            hf = h["fields"]
            tipo = hf.get("System.WorkItemType")
            if tipo == TIPO_BUG:
                bugs[hid] = bug_dict(h)
            elif tipo == TIPO_TC:
                tcs.append({
                    "id": hid, "titulo": hf.get("System.Title"), "estado": hf.get("System.State"),
                    "cat": cat_tc(hf.get("System.State")), "evidencia": tiene_evidencia(h),
                    "prioridad": hf.get("Custom.Prioridaddecaso"), "nivel": hf.get("Custom.Niveldeprueba"),
                    "cerrado_el": (hf.get("Microsoft.VSTS.Common.ClosedDate") or "")[:10],
                    "_upn": upn(hf),
                })
                for rid in relacionados(h):
                    b = extra.get(rid) or hijos_wi.get(rid)
                    if b and b["fields"].get("System.WorkItemType") == TIPO_BUG:
                        bugs[rid] = bug_dict(b)
        if solo_upn and not w["_forzada"] and not any(t["_upn"] == solo_upn for t in tcs):
            excluidas.append({"id": w["id"], "titulo": f.get("System.Title"), "motivo": "sin TC asignados a mi"})
            continue
        for t in tcs:
            t.pop("_upn", None)
        ht = {"id": w["id"], "tipo": f.get("System.WorkItemType"), "titulo": f.get("System.Title"),
              "estado": f.get("System.State"), "tcs": sorted(tcs, key=lambda t: t["id"]),
              "bugs": sorted(bugs.values(), key=lambda b: b["id"])}
        ht["clasificacion"] = clasificar_ht(ht, ht["tcs"])
        hts.append(ht)
    return sorted(hts, key=lambda h: h["id"]), planes, excluidas


def metricas(hts):
    tcs = [t for h in hts for t in h["tcs"]]
    n = len(tcs)
    cnt = lambda c: sum(1 for t in tcs if t["cat"] == c)
    m = {
        "ht_total": len(hts),
        "tc_total": n,
        "tc_cerrados": cnt("cerrado"),
        "tc_en_ejecucion": cnt("ejecucion"),
        "tc_sin_ejecutar": cnt("sin_ejecutar"),
        "tc_bloqueados": cnt("bloqueado"),
        "tc_otro_estado": cnt("otro"),
        "tc_con_evidencia": sum(1 for t in tcs if t["evidencia"]),
        "bugs_total": len({b["id"] for h in hts for b in h["bugs"]}),
        "bugs_abiertos": len({b["id"] for h in hts for b in h["bugs"] if not b["cerrado"]}),
    }
    m["pct_avance"] = round(100 * m["tc_cerrados"] / n, 1) if n else 0.0
    m["pct_evidencia"] = round(100 * m["tc_con_evidencia"] / n, 1) if n else 0.0
    por = {}
    for h in hts:
        por[h["clasificacion"]] = por.get(h["clasificacion"], 0) + 1
    m["ht_por_clasificacion"] = por
    return m


# ------------------------------------------------------------------ salidas
VERDE, AMARILLO, ROJO, GRIS, AZUL = "C6EFCE", "FFEB9C", "FFC7CE", "EDEDED", "DDEBF7"
COLOR_CAT = {"cerrado": VERDE, "ejecucion": AMARILLO, "sin_ejecutar": GRIS, "bloqueado": ROJO, "otro": GRIS}
COLOR_CLASIF = {"Lista para PO": VERDE, "Certificada/Cerrada (PO)": AZUL, "TC cerrados": VERDE,
                "Sin casos de prueba": ROJO, "Impedimento": ROJO, "TC cerrados sin evidencia completa": AMARILLO,
                "En pruebas con TC abiertos": AMARILLO, "Disponible pruebas (QA no ha iniciado)": AMARILLO,
                "En desarrollo (QA no inicia)": GRIS}


def escribir_excel(ruta, ctx):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    fill = lambda c: PatternFill("solid", start_color=c, end_color=c)
    bold = Font(bold=True)
    head = Font(bold=True, color="FFFFFF")
    head_fill = fill("1F4E78")

    def tabla(ws, cols, filas, anchos, color_fn=None):
        ws.append(cols)
        for c in ws[ws.max_row]:
            c.font, c.fill = head, head_fill
        for fila, color in filas:
            ws.append(fila)
            if color:
                for c in ws[ws.max_row]:
                    c.fill = fill(color)
        for i, w in enumerate(anchos):
            ws.column_dimensions[chr(65 + i)].width = w
        for row in ws.iter_rows():
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = ws.cell(row=ws.max_row - len(filas) + 1, column=1) if filas else None

    m, wb = ctx["metricas"], Workbook()
    ws = wb.active
    ws.title = "Resumen"
    ws.append([f"Informe de cierre QA - {ctx['sprint']}"]); ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"Frente: {ctx['frente']}  |  Area: {ctx['area']}"])
    ws.append([f"Sprint: {ctx['sprint_inicio']} a {ctx['sprint_fin']}  |  Generado: {ctx['generado']}  |  Fuente: Azure DevOps (solo lectura)"])
    ws.append([])
    kpis = [("HT/HU en alcance", m["ht_total"], None), ("Casos de prueba", m["tc_total"], None),
            ("TC cerrados", m["tc_cerrados"], VERDE), ("TC en ejecución", m["tc_en_ejecucion"], AMARILLO),
            ("TC sin ejecutar", m["tc_sin_ejecutar"], GRIS), ("TC bloqueados", m["tc_bloqueados"], ROJO if m["tc_bloqueados"] else None),
            ("% avance (TC cerrados)", f"{m['pct_avance']}%", None), ("% TC con evidencia adjunta", f"{m['pct_evidencia']}%", None),
            ("Bugs vinculados", m["bugs_total"], None), ("Bugs abiertos", m["bugs_abiertos"], ROJO if m["bugs_abiertos"] else None),
            ("Plan de pruebas del sprint", ", ".join(f"{p['id']} ({p['estado']})" for p in ctx["planes"]) or "NO EXISTE",
             None if ctx["planes"] else ROJO)]
    tabla(ws, ["Indicador", "Valor"], [((k, v), c) for k, v, c in kpis], [42, 60])
    ws.append([])
    ws.append(["HT por clasificación", ""]); ws.cell(ws.max_row, 1).font = bold
    for k, v in sorted(m["ht_por_clasificacion"].items()):
        ws.append([k, v]); ws.cell(ws.max_row, 1).fill = fill(COLOR_CLASIF.get(k, GRIS))
    ws.append([])
    ws.append(["Conclusión QA", "(la redacta QA a partir de los hechos; ver informe.md)"]); ws.cell(ws.max_row, 1).font = bold
    ws.freeze_panes = None

    ws = wb.create_sheet("HT")
    filas = [((h["id"], h["tipo"], h["titulo"], h["estado"], h["clasificacion"], len(h["tcs"]),
               sum(t["cat"] == "cerrado" for t in h["tcs"]), sum(t["evidencia"] for t in h["tcs"]),
               ", ".join(f"{b['id']} ({b['estado']})" for b in h["bugs"])),
              COLOR_CLASIF.get(h["clasificacion"])) for h in ctx["hts"]]
    tabla(ws, ["ID", "Tipo", "Nombre", "Estado HT", "Clasificación QA", "# TC", "TC cerrados", "TC con evidencia", "Bugs"],
          filas, [10, 16, 60, 16, 30, 7, 11, 15, 30])

    ws = wb.create_sheet("TC")
    filas = [((h["id"], t["id"], t["titulo"], t["estado"], "Sí" if t["evidencia"] else "No", t["prioridad"], t["nivel"], t["cerrado_el"]),
              COLOR_CAT[t["cat"]] if t["evidencia"] or t["cat"] != "cerrado" else AMARILLO)
             for h in ctx["hts"] for t in h["tcs"]]
    tabla(ws, ["HT", "TC", "Nombre", "Estado", "Evidencia adjunta", "Prioridad", "Nivel", "Cerrado el"],
          filas, [10, 10, 70, 14, 10, 9, 12, 12])

    ws = wb.create_sheet("Riesgos")
    color = {"Alta": ROJO, "Media": AMARILLO, "Baja": GRIS}
    tabla(ws, ["Severidad", "HT", "Hallazgo"], [((s, r, d), color[s]) for s, r, d in ctx["riesgos"]], [10, 60, 90])

    if ctx["excluidas"]:
        ws = wb.create_sheet("Fuera de alcance")
        tabla(ws, ["ID", "Nombre", "Motivo"], [((e["id"], e["titulo"], e["motivo"]), GRIS) for e in ctx["excluidas"]], [10, 70, 25])
    wb.save(ruta)


def escribir_md(ruta, ctx):
    m = ctx["metricas"]
    L = [f"# Informe de cierre QA - {ctx['sprint']} ({ctx['frente']})", "",
         f"Periodo {ctx['sprint_inicio']} a {ctx['sprint_fin']}. Fuente: Azure DevOps, consultado {ctx['generado']}.", "",
         "## Métricas", "",
         "| Indicador | Valor |", "|---|---|",
         f"| HT/HU en alcance | {m['ht_total']} |",
         f"| Casos de prueba | {m['tc_total']} |",
         f"| Cerrados / en ejecución / sin ejecutar / bloqueados | {m['tc_cerrados']} / {m['tc_en_ejecucion']} / {m['tc_sin_ejecutar']} / {m['tc_bloqueados']} |",
         f"| % avance | {m['pct_avance']}% |",
         f"| % TC con evidencia adjunta | {m['pct_evidencia']}% |",
         f"| Bugs vinculados (abiertos) | {m['bugs_total']} ({m['bugs_abiertos']}) |",
         f"| Plan de pruebas | {', '.join(str(p['id']) + ' - ' + p['titulo'] for p in ctx['planes']) or '**NO EXISTE**'} |",
         "", "## Estado por HT", "", "| HT | Estado | Clasificación QA | TC cerrados |", "|---|---|---|---|"]
    for h in ctx["hts"]:
        L.append(f"| {h['id']} - {h['titulo']} | {h['estado']} | {h['clasificacion']} | "
                 f"{sum(t['cat'] == 'cerrado' for t in h['tcs'])}/{len(h['tcs'])} |")
    L += ["", "## Para el PO (todas sus TC cerradas con evidencia)", ""]
    listas = [h for h in ctx["hts"] if h["clasificacion"] == "Lista para PO"]
    L += [f"- {h['id']} - {h['titulo']}" for h in listas] or ["- Ninguna."]
    L += ["", "## Riesgos y pendientes", ""]
    L += [f"- **{s}** · {r} · {d}" for s, r, d in ctx["riesgos"]] or ["- Sin riesgos detectados en ADO."]
    if ctx["excluidas"]:
        L += ["", "## Fuera del informe (revisar; forzar con --incluir)", ""]
        L += [f"- {e['id']} - {e['titulo']} · {e['motivo']}" for e in ctx["excluidas"]]
    L += ["", "## Conclusión QA", "", "_Pendiente: la redacta QA con base en los hechos anteriores. "
          "No afirmar causas no verificadas ni exponer fallos sin análisis._", ""]
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ------------------------------------------------------------------ main
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--frente", choices=sorted(FRENTES), help="rda o siifa (define el area)")
    p.add_argument("--area", help="Area path explicita (sobrescribe --frente)")
    p.add_argument("--sprint", help='Nombre del sprint, ej. "Sprint 3 Q4 2026". Por defecto, el vigente.')
    p.add_argument("--excluir", default="", help="IDs de HT a excluir, separados por coma")
    p.add_argument("--incluir", default="", help="IDs de HT a incluir siempre (ganan sobre --mias y las exclusiones)")
    p.add_argument("--mias", action="store_true", help="Solo HT con al menos un TC asignado al user_upn de config.json")
    a = p.parse_args()
    if not (a.frente or a.area):
        p.error("indica --frente o --area")

    ado = ADO(Config())
    area = a.area or FRENTES[a.frente]
    frente = a.frente or "personalizado"
    sprint_path, ini, fin = resolver_sprint(ado, a.sprint)
    sprint = sprint_path.rsplit("\\", 1)[-1]
    solo = (ado.cfg.get("user_upn") or "afcontreras@sura.com.co").lower() if a.mias else None
    excluir_ids = {int(x) for x in a.excluir.split(",") if x.strip()}
    incluir_ids = {int(x) for x in a.incluir.split(",") if x.strip()}

    print(f"[INFO] {sprint} ({ini} a {fin}) | area: {area}")
    hts, planes, excluidas = recolectar(ado, area, sprint_path, excluir_ids, EXCLUIR_TITULO.get(frente, []),
                                        solo, incluir_ids)
    m = metricas(hts)
    ctx = {"frente": frente, "area": area, "sprint": sprint, "sprint_path": sprint_path,
           "sprint_inicio": ini, "sprint_fin": fin, "generado": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
           "hts": hts, "planes": planes, "excluidas": excluidas, "metricas": m}
    ctx["riesgos"] = riesgos(hts, planes)

    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", sprint).strip("_")
    out = os.path.join(ado.cfg.output_dir, "cierre_sprint", f"{slug}_{frente}_{ts}")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "datos.json"), "w", encoding="utf-8") as f:
        json.dump(ctx, f, ensure_ascii=False, indent=2)
    escribir_md(os.path.join(out, "informe.md"), ctx)
    escribir_excel(os.path.join(out, "informe_cierre.xlsx"), ctx)

    print(f"[OK] HT: {m['ht_total']} | TC: {m['tc_total']} | cerrados {m['pct_avance']}% | "
          f"con evidencia {m['pct_evidencia']}% | bugs abiertos {m['bugs_abiertos']} | riesgos {len(ctx['riesgos'])}")
    print(f"[OK] Salida: {out}")


if __name__ == "__main__":
    main()
