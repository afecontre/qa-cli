# -*- coding: utf-8 -*-
"""
explorar_rdas.py - Recorre los RDA que YA existen en QA y los clasifica, para encontrar pacientes de prueba con la forma
que necesita cada TC (Bundle sin Patient/Practitioner/Encounter/Organization, campo obligatorio vacio, 3 Organizations...).

SOLO LECTURA contra Apigee (proxy de consulta de RDA y de detalle). No escribe en ningun sistema. No imprime ni guarda la
apikey ni nombres de personas: solo que recursos y campos vienen, ids, y los documentos de prueba (para armar el mensaje).

Uso:
  py handoff/herramientas_sesion/explorar_rdas.py --autotest                  # sin red: prueba la clasificacion con variantes sinteticas
  py handoff/herramientas_sesion/explorar_rdas.py --archivo <TC_xxx.json>     # sin red: clasifica los Bundles de un ejemplo guardado
  py handoff/herramientas_sesion/explorar_rdas.py [--max 60] [--por-paciente 3] [--eapb EPS010]   # en vivo (requiere RDA_APIKEY_MINSALUD)
Salida: output/explorar_rdas/<fecha_hora>/rdas.json y resumen.txt
"""
import copy
import json
import os
import sys
import time
from collections import Counter, OrderedDict

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(RAIZ)

BASE = "https://api.labsura.com/interoperability/v1"
# El Ministerio rechaza (400) rangos de authoredOn de mas de 90 dias: cada ventana abarca <= 90 dias
VENTANAS = [("2026-01-01", "2026-03-31"), ("2026-04-01", "2026-06-30"), ("2026-07-01", "2026-09-28"),
            ("2026-09-29", "2026-12-27"), ("2026-12-28", "2026-12-31")]
ETIQUETAS_TC = OrderedDict([
    ("TRES_ORGS", "Bundle con EAPB + IPS + gestor farmacéutico (TC 1258884, ejemplo 2 de TC 1258886)"),
    ("SIN_ORGANIZATION", "Bundle sin ninguna Organization (TC 1258885)"),
    ("SIN_PATIENT", "Bundle sin Patient (TC 1258882)"),
    ("SIN_PRACTITIONER", "Bundle sin Practitioner (TC 1258891)"),
    ("SIN_ENCOUNTER", "Bundle sin Encounter (TC 1303659)"),
    ("PATIENT_CAMPO_VACIO", "Patient con campo obligatorio ausente o vacío (TC 1258883)"),
    ("PRACT_CAMPO_VACIO", "Practitioner con campo obligatorio ausente o vacío (TC 1258892)"),
    ("ORG_CAMPO_VACIO", "Organization con campo obligatorio ausente o vacío (TC 1324030)"),
    ("PATIENT_ID_TEST", "Patient con identificador TEST123456 u otro distinto (TC 1337760, escenario «no coinciden»)"),
    ("DETALLE_ERROR", "El detalle del RDA no se obtiene: HTTP distinto de 200 o sin Bundle (TC 1324031, 1337761, 1337762, 1303660)"),
])


# ---------------------------------------------------------------- analisis ----
def _lista(x):
    return x if isinstance(x, list) else ([x] if isinstance(x, dict) else [])


def ids_de(res):
    out = []
    for i in _lista(res.get("identifier")):
        cods = [c.get("code") for c in i.get("type", {}).get("coding", [])]
        out.append({"valor": i.get("value"), "codigos": cods, "system": i.get("system") or ""})
    return out


def tiene_nombre(res):
    n = res.get("name")
    if isinstance(n, str):
        return bool(n.strip())
    for x in _lista(n):
        if x.get("text") or x.get("family") or x.get("given"):
            return True
    return False


def rol_org(res):
    ids = ids_de(res)
    cods = {c for i in ids for c in i["codigos"]}
    systems = " ".join(i["system"] for i in ids)
    perfil = " ".join(res.get("meta", {}).get("profile", []))
    if "EAPB" in cods or "/EAPB" in systems or "HealthBenefitPlan" in perfil:
        return "EAPB"
    if "CodigoPrestador" in cods or "REPS" in systems or "CareDelivery" in perfil:
        return "IPS"
    if "Gestor" in perfil or "GFA" in perfil:
        return "GESTOR"
    if "NIT" in cods:
        return "NIT_SIN_REPS"
    return "OTRA"


def vacio(v):
    return v is None or (isinstance(v, str) and not v.strip())


def analizar_bundle(b, comp_id=None, http=200):
    """Devuelve un dict con la estructura del Bundle y las etiquetas que aplican. No incluye nombres."""
    r = {"composition": comp_id, "http": http, "etiquetas": [], "patient": None, "practitioners": [], "encounter": None, "organizaciones": []}
    if http != 200 or not isinstance(b, dict) or b.get("resourceType") != "Bundle":
        r["etiquetas"].append("DETALLE_ERROR")
        return r
    ent = [e.get("resource", {}) for e in b.get("entry", [])]
    por_tipo = {}
    for x in ent:
        por_tipo.setdefault(x.get("resourceType"), []).append(x)
    comp = (por_tipo.get("Composition") or [{}])[0]
    r["composition"] = comp.get("id") or comp_id
    r["fecha"] = comp.get("date")
    r["tipos"] = dict(Counter(x.get("resourceType") for x in ent))
    pats, prs, encs, orgs = (por_tipo.get(k, []) for k in ("Patient", "Practitioner", "Encounter", "Organization"))
    if not pats:
        r["etiquetas"].append("SIN_PATIENT")
    else:
        p = pats[0]
        ids = ids_de(p)
        faltan = [c for c, ok in (("identifier", bool(ids) and not vacio(ids[0]["valor"])), ("name", tiene_nombre(p)),
                                  ("gender", not vacio(p.get("gender"))), ("birthDate", not vacio(p.get("birthDate")))) if not ok]
        r["patient"] = {"id": p.get("id"), "identificadores": [{"valor": i["valor"], "codigos": i["codigos"]} for i in ids], "faltan": faltan}
        if faltan:
            r["etiquetas"].append("PATIENT_CAMPO_VACIO")
        if len(ids) > 1 or (ids and str(ids[0]["valor"]).upper().startswith("TEST")):
            r["etiquetas"].append("PATIENT_ID_TEST")
    if not prs:
        r["etiquetas"].append("SIN_PRACTITIONER")
    for p in prs:
        ids = ids_de(p)
        faltan = [c for c, ok in (("identifier", bool(ids) and not vacio(ids[0]["valor"])), ("name", tiene_nombre(p)),
                                  ("qualification", bool(p.get("qualification")))) if not ok]
        r["practitioners"].append({"id": p.get("id"), "identificadores": [{"valor": i["valor"], "codigos": i["codigos"]} for i in ids], "faltan": faltan})
        if faltan and "PRACT_CAMPO_VACIO" not in r["etiquetas"]:
            r["etiquetas"].append("PRACT_CAMPO_VACIO")
    if not encs:
        r["etiquetas"].append("SIN_ENCOUNTER")
    else:
        e = encs[0]
        ids = ids_de(e)
        r["encounter"] = {"id": e.get("id"), "identificador": ids[0]["valor"] if ids else None, "status": e.get("status"),
                          "faltan": [c for c, ok in (("identifier", bool(ids)), ("status", not vacio(e.get("status"))), ("class", bool(e.get("class")))) if not ok]}
    if not orgs:
        r["etiquetas"].append("SIN_ORGANIZATION")
    for o in orgs:
        ids = ids_de(o)
        faltan = [c for c, ok in (("identifier", bool(ids) and not vacio(ids[0]["valor"])), ("name", not vacio(o.get("name")))) if not ok]
        r["organizaciones"].append({"id": o.get("id"), "rol": rol_org(o), "faltan": faltan,
                                    "identificadores": [{"valor": i["valor"], "codigos": i["codigos"]} for i in ids]})
        if faltan and "ORG_CAMPO_VACIO" not in r["etiquetas"]:
            r["etiquetas"].append("ORG_CAMPO_VACIO")
    roles = {o["rol"] for o in r["organizaciones"]}
    if {"EAPB", "IPS", "GESTOR"} <= roles:
        r["etiquetas"].append("TRES_ORGS")
    return r


def datos_mensaje(r):
    """Datos que hay que poner en el mensaje para que el ms encuentre este RDA y empareje sus recursos."""
    def val(lista, rol=None, cod=None):
        for o in lista:
            if rol and o.get("rol") != rol:
                continue
            for i in o["identificadores"]:
                if cod is None or cod in i["codigos"]:
                    return i["valor"]
        return None
    pid = (r.get("patient") or {}).get("identificadores") or [{}]
    return {"paciente_doc": pid[0].get("valor"), "paciente_tipo": [c for c in pid[0].get("codigos", []) if c != "PN"][:1],
            "prescriptor_doc": next((i["valor"] for p in r["practitioners"] for i in p["identificadores"]), None),
            "eapb": val(r["organizaciones"], "EAPB", "EAPB"), "ips_reps": val(r["organizaciones"], "IPS", "CodigoPrestador"),
            "gestor_nit": val(r["organizaciones"], "GESTOR", "NIT")}


# ----------------------------------------------------------------- pruebas ----
def bundles_de_ejemplo(ruta):
    d = json.load(open(ruta, encoding="utf-8"))
    out = []
    for l in d.get("llamadas", []):
        resp = l.get("response")
        if isinstance(resp, dict) and resp.get("resourceType") == "Bundle" and "/composition/" in (l.get("url") or ""):
            out.append((l["url"].split("/composition/")[1].split("/")[0], resp))
    return out


def autotest(ruta):
    base = bundles_de_ejemplo(ruta)
    assert base, "no se encontraron Bundles en el ejemplo"
    cid, b0 = base[1] if len(base) > 1 else base[0]
    r = analizar_bundle(b0, cid)
    print(f"Base {cid}: etiquetas={r['etiquetas']} orgs={[(o['rol']) for o in r['organizaciones']]}")
    assert r["etiquetas"] == [] or r["etiquetas"] == ["PATIENT_ID_TEST"], r["etiquetas"]

    def sin(tipo):
        b = copy.deepcopy(b0)
        b["entry"] = [e for e in b["entry"] if e.get("resource", {}).get("resourceType") != tipo]
        return b

    def mod(tipo, fn):
        b = copy.deepcopy(b0)
        for e in b["entry"]:
            if e.get("resource", {}).get("resourceType") == tipo:
                fn(e["resource"])
                break
        return b
    casos = [
        ("SIN_PATIENT", sin("Patient")), ("SIN_PRACTITIONER", sin("Practitioner")), ("SIN_ENCOUNTER", sin("Encounter")),
        ("SIN_ORGANIZATION", sin("Organization")),
        ("PATIENT_CAMPO_VACIO", mod("Patient", lambda p: p.pop("birthDate", None))),
        ("PRACT_CAMPO_VACIO", mod("Practitioner", lambda p: p.pop("qualification", None))),
        ("ORG_CAMPO_VACIO", mod("Organization", lambda o: o.pop("name", None))),
        ("PATIENT_ID_TEST", mod("Patient", lambda p: p["identifier"][0].update(value="TEST123456"))),
    ]
    for esperado, b in casos:
        et = analizar_bundle(b, cid)["etiquetas"]
        assert esperado in et, f"{esperado} no detectado: {et}"
        print(f"  OK  {esperado:<22} detectado ({et})")
    assert "DETALLE_ERROR" in analizar_bundle({"resourceType": "OperationOutcome"}, cid, 404)["etiquetas"]
    print("  OK  DETALLE_ERROR          detectado (HTTP 404)")
    b3 = copy.deepcopy(b0)
    b3["entry"].append({"resource": {"resourceType": "Organization", "id": "x", "name": "g", "meta": {"profile": ["https://x/GestorFarmaceuticoRDA"]},
                                     "identifier": [{"system": "https://x/NIT", "value": "860007336", "type": {"coding": [{"code": "NIT"}]}}]}})
    et = analizar_bundle(b3, cid)["etiquetas"]
    assert "TRES_ORGS" in et, et
    print(f"  OK  TRES_ORGS              detectado ({et})")
    print("  datos para el mensaje:", datos_mensaje(analizar_bundle(b0, cid)))
    print("\nAUTOTEST OK: la clasificación detecta todos los casos.")


# ------------------------------------------------------------------ en vivo ----
def vivo(maxd, por_pac, eapb):
    import requests
    key = os.environ.get("RDA_APIKEY_MINSALUD", "").strip()
    if not key:
        raise SystemExit("[ERROR] Falta $env:RDA_APIKEY_MINSALUD (cargarla desde la variable de usuario). No se consultó nada.")
    h = {"Accept": "application/json", "x-apikey": key}

    def get(ruta):
        return requests.get(BASE + ruta, headers=h, timeout=90)

    def consulta(start, end):
        body = {"resourceType": "Parameters", "parameter": [
            {"name": "eapb", "valueString": eapb},
            {"name": "authoredOn", "part": [{"name": "start", "valueString": start}, {"name": "end", "valueString": end}]},
            {"name": "identifier", "part": [{"name": "type", "valueString": "CC"}, {"name": "value", "valueString": ""}]},
            {"name": "lastUpdated", "part": [{"name": "start", "valueString": "2024-01-01"}, {"name": "end", "valueString": "2026-12-31"}]},
            {"name": "reason", "valueString": "Exploracion de RDA de prueba (QA, solo lectura)"}]}
        return requests.post(BASE + "/composition/prescripcion", headers={**h, "Content-Type": "application/json"}, json=body, timeout=90)

    cands, vistos = [], set()
    for s, e in VENTANAS:
        r = consulta(s, e)
        print(f"consulta {s}..{e}: HTTP {r.status_code}", end="")
        if r.status_code != 200:
            print(" (se omite)")
            continue
        entradas = [x.get("resource", {}) for x in r.json().get("entry", [])]
        print(f" · {len(entradas)} Compositions")
        for c in entradas:
            if c.get("id") and c["id"] not in vistos:
                vistos.add(c["id"])
                cands.append((c["id"], (c.get("subject") or {}).get("reference")))
        time.sleep(0.3)
    print(f"Compositions únicas: {len(cands)} · pacientes distintos: {len({s for _, s in cands})}")
    cuenta, elegidas = Counter(), []
    for cid, sub in cands:
        if cuenta[sub] < por_pac and len(elegidas) < maxd:
            cuenta[sub] += 1
            elegidas.append(cid)
    res = []
    for n, cid in enumerate(elegidas, 1):
        r = get(f"/composition/{cid}/document")
        try:
            b = r.json()
        except ValueError:
            b = None
        a = analizar_bundle(b, cid, r.status_code)
        a["mensaje"] = datos_mensaje(a) if "DETALLE_ERROR" not in a["etiquetas"] else None
        res.append(a)
        print(f"  [{n}/{len(elegidas)}] {cid[:8]}… HTTP {r.status_code} {a['etiquetas']}", flush=True)
        time.sleep(0.3)
    return res


def resumen_txt(res):
    L = []
    for et, desc in ETIQUETAS_TC.items():
        hits = [r for r in res if et in r["etiquetas"]]
        L.append(f"{'ENCONTRADO' if hits else 'no encontrado':<14} {et:<20} {desc}")
        for r in hits[:4]:
            m = r.get("mensaje") or {}
            L.append(f"     Composition {r['composition']} · paciente {m.get('paciente_tipo')}{m.get('paciente_doc')} · prescriptor {m.get('prescriptor_doc')} "
                     f"· EAPB {m.get('eapb')} · IPS {m.get('ips_reps')} · gestor {m.get('gestor_nit')} · orgs {[o['rol'] for o in r.get('organizaciones', [])]}")
    return "\n".join(L)


def main():
    a = sys.argv
    ej = os.path.join(RAIZ, "handoff", "contratos_api", "ejemplos_reales", "HT_1242683", "TC_1258981.json")
    if "--autotest" in a:
        return autotest(ej)
    if "--archivo" in a:
        res = []
        for cid, b in bundles_de_ejemplo(a[a.index("--archivo") + 1]):
            x = analizar_bundle(b, cid)
            x["mensaje"] = datos_mensaje(x)
            res.append(x)
    else:
        g = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
        res = vivo(g("--max", 60), g("--por-paciente", 3), g("--eapb", "EPS010"))
    out = os.path.join("output", "explorar_rdas", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "rdas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    txt = resumen_txt(res)
    open(os.path.join(out, "resumen.txt"), "w", encoding="utf-8").write(txt + "\n")
    print("\n" + txt + f"\n\nGuardado en {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
