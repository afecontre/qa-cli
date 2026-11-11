# -*- coding: utf-8 -*-
"""
e2e_trazabilidad_rda.py - Ejecuta los TCs de la HT 1257355
"[Saludweb] Crear tabla de trazabilidad RDA medicamentos" contra Oracle.

  CP01 #1307900  Estructura de TSLW_AUT_RDADIRECCIONAMI (se valida contra los
                 14 campos del criterio, no solo los 11 que lista el TC).
  CP02 #1307903  Precision/escala/longitud via ALL_TAB_COLUMNS (solo lectura).
  CP03 #1307905  Insert con DSJSON CLOB > 4000 chars, ciclo de estados 0 -> 1 -> 2,
                 CDDIRECCIONAMIENTORDA / FEDIRECCIONAMIENTORDA.
                 Por defecto hace ROLLBACK al final (no deja datos en la tabla).
                 Con --commit confirma, re-consulta en una sesion nueva y borra la traza.

Conexion (variables de entorno, ponerlas en set_env.ps1):
  SW_BD_HOST, SW_BD_PORT (1521), SW_BD_SERVICE, SW_BD_USER, SW_BD_PASS,
  SW_BD_OWNER (esquema propietario de la tabla; default = SW_BD_USER)

Uso:
  python e2e_trazabilidad_rda.py               # CP01 + CP02 + CP03 (rollback)
  python e2e_trazabilidad_rda.py --solo-lectura  # solo CP01 + CP02
  python e2e_trazabilidad_rda.py --commit      # CP03 persistiendo + limpieza

Evidencia: output/HT_1257355/<timestamp>/  (un xlsx y un json por TC)
"""
import json
import os
import sys
import time
from datetime import datetime

import oracledb
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

TABLA = "TSLW_AUT_RDADIRECCIONAMI"

# Tipos del TC CP01 (11) + los 3 campos de texto que exige el criterio y el TC no tipa
ESPERADO_CP01 = {
    "NMIDENTIFICADORREGISTRO": ("NUMBER", 15), "CDIPSEMITE": ("NUMBER", 6),
    "NMCONSECUTIVOAUTORIZACION": ("NUMBER", 8), "CDTIPOPRESTACION": ("NUMBER", 1),
    "CDORIGENAUTORIZACION": ("NUMBER", 1), "CDMEDICAMENTO": ("NUMBER", 7),
    "FEENVIO": ("DATE", None), "CDESTADO": ("NUMBER", 1), "DSJSON": ("CLOB", None),
    "CDDIRECCIONAMIENTORDA": ("VARCHAR2", 50), "FEDIRECCIONAMIENTORDA": ("DATE", None),
    "DSMENSAJERESPUESTA": (None, None), "DSMENSAJEDIRECCIONAMIENTO": (None, None),
    "DSCAUSAERROR": (None, None),
}
CAMPOS_CP02 = ["NMIDENTIFICADORREGISTRO", "CDIPSEMITE", "NMCONSECUTIVOAUTORIZACION",
               "CDTIPOPRESTACION", "CDORIGENAUTORIZACION", "CDMEDICAMENTO",
               "CDESTADO", "CDDIRECCIONAMIENTORDA"]

VERDE = PatternFill("solid", fgColor="C6EFCE")
ROJO = PatternFill("solid", fgColor="FFC7CE")
AMARILLO = PatternFill("solid", fgColor="FFEB9C")
AZUL = PatternFill("solid", fgColor="1F4E78")


# ------------------------------------------------------------- conexion ----
def conectar():
    falta = [v for v in ("SW_BD_HOST", "SW_BD_SERVICE", "SW_BD_USER", "SW_BD_PASS")
             if not os.environ.get(v)]
    if falta:
        raise SystemExit(f"[ERROR] Faltan variables: {', '.join(falta)} (agregalas a set_env.ps1)")
    dsn = f"{os.environ['SW_BD_HOST']}:{os.environ.get('SW_BD_PORT', '1521')}/{os.environ['SW_BD_SERVICE']}"
    return oracledb.connect(user=os.environ["SW_BD_USER"], password=os.environ["SW_BD_PASS"], dsn=dsn)


def owner():
    return (os.environ.get("SW_BD_OWNER") or os.environ["SW_BD_USER"]).upper()


def filas(cur, sql, **binds):
    cur.execute(sql, binds)
    cols = [d[0] for d in cur.description]
    return cols, [list(r) for r in cur.fetchall()]


# ------------------------------------------------------------ evidencia ----
def _celda(v):
    if hasattr(v, "read"):
        v = v.read()
    if isinstance(v, str) and len(v) > 300:
        return f"{v[:300]}... [{len(v)} caracteres]"
    return v


def guardar_xlsx(ruta, titulo, hojas):
    """hojas: [(nombre, columnas, filas, col_estado_o_None)]"""
    wb = Workbook()
    wb.remove(wb.active)
    for nombre, cols, rows, col_estado in hojas:
        ws = wb.create_sheet(nombre[:31])
        ws.append([titulo])
        ws["A1"].font = Font(bold=True, size=12)
        ws.append([])
        ws.append(cols)
        for c in ws[3]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = AZUL
        for r in rows:
            ws.append([_celda(v) for v in r])
            if col_estado is not None:
                est = str(r[col_estado])
                fill = VERDE if est == "OK" else ROJO if est.startswith("FALLA") else AMARILLO
                for c in ws[ws.max_row]:
                    c.fill = fill
        for i, _ in enumerate(cols, 1):
            ancho = max(len(str(ws.cell(row=f, column=i).value or "")) for f in range(3, ws.max_row + 1))
            ws.column_dimensions[get_column_letter(i)].width = min(max(ancho + 2, 12), 70)
        for row in ws.iter_rows(min_row=4):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(ruta)


def guardar_json(ruta, data):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


# ------------------------------------------------------------------ CP01 ----
def cp01(cur, out):
    cols, rows = filas(cur, f"""
        SELECT column_id, column_name, data_type, data_precision, data_scale,
               char_length, nullable
        FROM all_tab_columns WHERE owner = :o AND table_name = '{TABLA}'
        ORDER BY column_id""", o=owner())
    reales = {r[1]: r for r in rows}
    comp = []
    for campo, (tipo, tam) in ESPERADO_CP01.items():
        r = reales.get(campo)
        if not r:
            comp.append([campo, tipo or "-", tam or "-", "NO EXISTE", "", "FALLA: columna ausente"])
            continue
        tam_real = r[3] if r[2] == "NUMBER" else r[5] if r[2] == "VARCHAR2" else None
        if tipo is None:
            est = "OK"  # el TC no define tipo; basta con que exista
        elif r[2] != tipo or (tam is not None and tam_real != tam):
            est = f"FALLA: esperado {tipo}({tam}) real {r[2]}({tam_real})"
        else:
            est = "OK"
        comp.append([campo, tipo or "(no definido en TC)", tam or "-", r[2], tam_real or "-", est])
    extras = [r[1] for r in rows if r[1] not in ESPERADO_CP01]
    for e in extras:
        comp.append([e, "-", "-", reales[e][2], "-", "ADVERTENCIA: columna no especificada"])
    ok = bool(rows) and all(c[5] in ("OK",) or c[5].startswith("ADVERTENCIA") for c in comp)
    ccols = ["Campo", "Tipo esperado", "Tamano esperado", "Tipo real", "Tamano real", "Resultado"]
    guardar_xlsx(f"{out}/CP01_1307900.xlsx", f"CP01 #1307900 - Estructura {owner()}.{TABLA}",
                 [("Comparacion", ccols, comp, 5), ("ALL_TAB_COLUMNS", cols, rows, None)])
    guardar_json(f"{out}/CP01_1307900.json", {"tc": 1307900, "owner": owner(), "tabla": TABLA,
                 "all_tab_columns": [dict(zip(cols, r)) for r in rows], "comparacion": comp, "pasa": ok})
    return ok, f"{len(rows)} columnas en BD; {sum(c[5] == 'OK' for c in comp)}/14 OK" + (f"; extras: {extras}" if extras else "")


# ------------------------------------------------------------------ CP02 ----
def cp02(cur, out):
    lista = ",".join(f"'{c}'" for c in CAMPOS_CP02)
    sql = f"""SELECT owner, column_name, data_type, data_precision, data_scale,
                     char_length, char_used, data_length
              FROM all_tab_columns
              WHERE owner = :o AND table_name = '{TABLA}' AND column_name IN ({lista})
              ORDER BY column_id"""
    cols, rows = filas(cur, sql, o=owner())
    comp = []
    for r in rows:
        campo, tipo, prec, esc, clen, cused, dlen = r[1], r[2], r[3], r[4], r[5], r[6], r[7]
        if campo == "CDDIRECCIONAMIENTORDA":
            ok = tipo == "VARCHAR2" and clen == 50 and (cused != "B" or dlen == 50)
            esperado = "VARCHAR2, CHAR_LENGTH 50" + (", DATA_LENGTH 50 (CHAR_USED=B)" if cused == "B" else "")
            real = f"{tipo}, CHAR_LENGTH {clen}, CHAR_USED {cused}, DATA_LENGTH {dlen}"
        else:
            p = ESPERADO_CP01[campo][1]
            ok = tipo == "NUMBER" and prec == p and esc == 0
            esperado = f"NUMBER({p},0)"
            real = f"{tipo}({prec},{esc})"
        comp.append([campo, esperado, real, "OK" if ok else "FALLA"])
    faltan = set(CAMPOS_CP02) - {r[1] for r in rows}
    for f in faltan:
        comp.append([f, "debe existir", "NO DEVUELTO", "FALLA"])
    pasa = len(rows) == 8 and all(c[3] == "OK" for c in comp)
    guardar_xlsx(f"{out}/CP02_1307903.xlsx", f"CP02 #1307903 - Metadatos {owner()}.{TABLA}",
                 [("Comparacion", ["Campo", "Esperado", "Real", "Resultado"], comp, 3),
                  ("Resultado consulta", cols, rows, None)])
    guardar_json(f"{out}/CP02_1307903.json", {"tc": 1307903, "sql": " ".join(sql.split()),
                 "filas": [dict(zip(cols, r)) for r in rows], "comparacion": comp, "pasa": pasa})
    return pasa, f"{len(rows)}/8 campos devueltos; {sum(c[3] == 'OK' for c in comp)} OK"


# ------------------------------------------------------------------ CP03 ----
def payload_fhir(ident):
    """MedicationRequest perfil MedicationRequestAddressingRDA. Datos de prueba ficticios;
    basedOn/subject/performer como referencias logicas por identifier."""
    rel = {
        "resourceType": "MedicationRequest",
        "meta": {"profile": ["http://fhir.sura.com.co/rda/StructureDefinition/MedicationRequestAddressingRDA"]},
        "identifier": [{"system": "https://saludweb.com", "value": ident}],
        "status": "active", "intent": "order",
        "category": [{"coding": [{"system": "https://fhir.minsalud.gov.co/rda/CodeSystem/ColombianHealthTechnologyCategory",
                                  "code": "02", "display": "Medicamento con registro sanitario"}]}],
        "reportedBoolean": True,
        "medicationCodeableConcept": {"coding": [{"system": "https://fhir.minsalud.gov.co/rda/CodeSystem/IUMPrimerNivel",
                                                  "code": "1L102552", "display": "LEVOTIROXINA 75 µg tabletas"}],
                                      "text": "LEVOTIROXINA SODICA 75 MICROGRAMOS TABLETA"},
        "basedOn": [{"type": "MedicationRequest", "identifier": {"system": "https://saludweb.com/prescripcion",
                                                                 "value": f"PRESC-{ident}"}}],
        "subject": {"type": "Patient", "identifier": {"system": "https://fhir.minsalud.gov.co/rda/NamingSystem/CC",
                                                      "value": "1000000001"}, "display": "PACIENTE PRUEBA QA"},
        "requester": {"type": "Practitioner", "identifier": {"system": "https://fhir.minsalud.gov.co/rda/NamingSystem/RETHUS",
                                                             "value": "RETHUS-QA-0001"}, "display": "MEDICO PRUEBA QA"},
        "authoredOn": datetime.now().astimezone().isoformat(timespec="seconds"),
        "dispenseRequest": {
            "validityPeriod": {"start": datetime.now().strftime("%Y-%m-%d"), "end": "2026-12-31"},
            "numberOfRepeatsAllowed": 2,
            "quantity": {"value": 30, "unit": "tableta", "system": "http://unitsofmeasure.org", "code": "{tbl}"},
            "expectedSupplyDuration": {"value": 30, "unit": "dias", "system": "http://unitsofmeasure.org", "code": "d"},
            "performer": {"type": "Organization", "identifier": {"system": "https://fhir.minsalud.gov.co/rda/NamingSystem/NIT",
                                                                 "value": "900000001"}, "display": "GESTOR FARMACEUTICO QA"},
        },
        "extension": [
            {"url": "http://fhir.sura.com.co/rda/StructureDefinition/CareDeliveryOrganization",
             "valueReference": {"type": "Organization", "identifier": {"system": "https://fhir.minsalud.gov.co/rda/NamingSystem/REPS",
                                                                       "value": "050010000001"}, "display": "IPS PRUEBA QA"}},
            {"url": "http://fhir.sura.com.co/rda/StructureDefinition/TotalQuantityToDeliver",
             "valueQuantity": {"value": 90, "unit": "tableta"}},
            {"url": "http://fhir.sura.com.co/rda/StructureDefinition/DeliveryNumber", "valuePositiveInt": 1},
            {"url": "http://fhir.sura.com.co/rda/StructureDefinition/DeliveryAddress",
             "valueAddress": {"line": ["CALLE 49 # 63-100 BARRIO PRUEBA QA"], "city": "05001",
                              "district": "05", "country": "CO",
                              "extension": [{"url": "http://fhir.sura.com.co/rda/StructureDefinition/DIVIPOLA",
                                             "valueCoding": {"system": "https://fhir.minsalud.gov.co/rda/CodeSystem/DIVIPOLA",
                                                             "code": "05001", "display": "MEDELLIN"}}]}},
        ],
        "note": [{"text": "Registro de prueba QA HT 1257355 - CP03. Datos ficticios."}],
    }
    txt = json.dumps(rel, ensure_ascii=False, indent=2)
    if len(txt) <= 4000:  # garantiza el > 4000 que exige el TC sin romper el JSON
        rel["note"].append({"text": "Relleno de prueba para superar 4000 caracteres. " * 60})
        txt = json.dumps(rel, ensure_ascii=False, indent=2)
    return txt


def cp03(conn, out, commit):
    cur = conn.cursor()
    log = []

    def paso(nombre, sql=None, ok=None, detalle=""):
        log.append([len(log) + 1, nombre, sql or "", "OK" if ok else "FALLA" if ok is False else "INFO", detalle])

    # Restricciones: si hay FKs, los valores ficticios podrian no ser validos
    _, fks = filas(cur, """SELECT constraint_name, constraint_type FROM all_constraints
                           WHERE owner = :o AND table_name = :t AND constraint_type IN ('R','P','U','C')""",
                   o=owner(), t=TABLA)
    paso("Restricciones de la tabla", ok=None, detalle="; ".join(f"{n}({t})" for n, t in fks) or "ninguna")
    _, iden = filas(cur, """SELECT identity_column, data_default FROM all_tab_columns
                            WHERE owner = :o AND table_name = :t AND column_name = 'NMIDENTIFICADORREGISTRO'""",
                    o=owner(), t=TABLA)
    es_identity = bool(iden) and iden[0][0] == "YES"

    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    nm_id = int("9" + stamp)  # 15 digitos, prefijo 9 para identificar trazas de QA
    ident = f"QA-RDA-{stamp}"
    js = payload_fhir(ident)
    fe_envio = datetime.now().replace(microsecond=0)
    datos = {"NMIDENTIFICADORREGISTRO": nm_id, "CDIPSEMITE": 999001, "NMCONSECUTIVOAUTORIZACION": 99000001,
             "CDTIPOPRESTACION": 1, "CDORIGENAUTORIZACION": 1, "CDMEDICAMENTO": 9900001,
             "FEENVIO": fe_envio, "CDESTADO": 0, "DSJSON": js}
    tabla = f"{owner()}.{TABLA}"
    cols = [c for c in datos if not (es_identity and c == "NMIDENTIFICADORREGISTRO")]
    sql_ins = (f"INSERT INTO {tabla} ({', '.join(cols)}) VALUES ({', '.join(':' + c for c in cols)})"
               + (" RETURNING NMIDENTIFICADORREGISTRO INTO :rid" if es_identity else ""))
    cur.setinputsizes(DSJSON=oracledb.DB_TYPE_CLOB)
    binds = {c: datos[c] for c in cols}
    if es_identity:
        rid = cur.var(int)
        binds["rid"] = rid
    try:
        cur.execute(sql_ins, binds)
    except oracledb.DatabaseError as e:
        paso("1. INSERT traza estado 0 con DSJSON CLOB", sql_ins, False, str(e))
        conn.rollback()
        return _cerrar_cp03(out, log, datos, False, "INSERT fallo: " + str(e).splitlines()[0])
    if es_identity:
        nm_id = rid.getvalue()[0]
        datos["NMIDENTIFICADORREGISTRO"] = nm_id
    paso("1. INSERT traza estado 0 con DSJSON CLOB", sql_ins, True,
         f"NMIDENTIFICADORREGISTRO={nm_id}; len(DSJSON)={len(js)}")

    sql_sel = f"SELECT * FROM {tabla} WHERE NMIDENTIFICADORREGISTRO = :id"

    def leer():
        c2 = conn.cursor()
        c2.execute(sql_sel, id=nm_id)
        nombres = [d[0] for d in c2.description]
        r = c2.fetchone()
        return dict(zip(nombres, [v.read() if hasattr(v, "read") else v for v in r])) if r else None

    r = leer()
    difs = [c for c in datos if r is None or r.get(c) != datos[c]]
    paso("2. Consultar y comparar (incluye DSJSON completo)", sql_sel, not difs,
         f"len leido={len(r['DSJSON']) if r else 0} vs enviado={len(js)}; "
         f"JSON parsea={_parsea(r['DSJSON']) if r else False}; diferencias={difs or 'ninguna'}")
    snaps = [["Estado 0 (pendiente)", r]]

    sql_u1 = f"UPDATE {tabla} SET CDESTADO = 1 WHERE NMIDENTIFICADORREGISTRO = :id"
    cur.execute(sql_u1, id=nm_id)
    r = leer()
    paso("3. UPDATE CDESTADO=1 y consultar", sql_u1, r and r["CDESTADO"] == 1, f"CDESTADO={r and r['CDESTADO']}")
    snaps.append(["Estado 1 (enviado)", r])

    cd_dir = f"DIR-{stamp}"
    fe_dir = datetime.now().replace(microsecond=0)
    sql_u2 = (f"UPDATE {tabla} SET CDESTADO = 2, CDDIRECCIONAMIENTORDA = :cd, FEDIRECCIONAMIENTORDA = :fe, "
              f"DSMENSAJERESPUESTA = :mr, DSMENSAJEDIRECCIONAMIENTO = :md WHERE NMIDENTIFICADORREGISTRO = :id")
    msg_r = "201 Created - MedicationRequest registrado en RDA (prueba QA)"
    msg_d = "Direccionamiento confirmado por el Integrador RDA (prueba QA)"
    try:
        cur.execute(sql_u2, cd=cd_dir, fe=fe_dir, mr=msg_r, md=msg_d, id=nm_id)
    except oracledb.DatabaseError as e:
        paso("4. UPDATE CDESTADO=2 + identificador y fecha RDA", sql_u2, False, str(e))
        conn.rollback()
        return _cerrar_cp03(out, log, datos, False, "UPDATE estado 2 fallo")
    r = leer()
    ok4 = r and r["CDESTADO"] == 2 and r["CDDIRECCIONAMIENTORDA"] == cd_dir and r["FEDIRECCIONAMIENTORDA"] == fe_dir
    paso("4-5. UPDATE CDESTADO=2 + identificador/fecha RDA y consultar traza final", sql_u2, ok4,
         f"CDDIRECCIONAMIENTORDA={r and r['CDDIRECCIONAMIENTORDA']}; FEDIRECCIONAMIENTORDA={r and r['FEDIRECCIONAMIENTORDA']}")
    snaps.append(["Estado 2 (confirmado) - traza final", r])
    ok_json = r and r["DSJSON"] == js

    if commit:
        conn.commit()
        with conectar() as c_nueva:  # sesion distinta: prueba que quedo persistido
            c3 = c_nueva.cursor()
            c3.execute(sql_sel, id=nm_id)
            fila = c3.fetchone()
            paso("6. Commit y relectura desde una sesion nueva", "COMMIT", fila is not None,
                 "registro visible en otra sesion" if fila else "no visible")
        cur.execute(f"DELETE FROM {tabla} WHERE NMIDENTIFICADORREGISTRO = :id", id=nm_id)
        conn.commit()
        paso("7. Limpieza: DELETE de la traza de prueba", "DELETE", True, f"id {nm_id}")
    else:
        conn.rollback()
        paso("6. ROLLBACK (no se dejan datos de prueba)", "ROLLBACK", None, "")

    pasa = all(l[3] != "FALLA" for l in log) and bool(ok_json)
    with open(f"{out}/CP03_1307905_DSJSON_enviado.json", "w", encoding="utf-8") as f:
        f.write(js)
    return _cerrar_cp03(out, log, datos, pasa, f"JSON {len(js)} chars sin truncar={bool(ok_json)}; estados 0->1->2 OK={pasa}", snaps)


def _parsea(txt):
    try:
        json.loads(txt)
        return True
    except (TypeError, ValueError):
        return False


def _cerrar_cp03(out, log, datos, pasa, resumen, snaps=()):
    hojas = [("Pasos", ["#", "Paso", "SQL", "Resultado", "Detalle"], log, 3)]
    for nombre, r in snaps:
        if r:
            hojas.append((nombre[:31], ["Campo", "Valor"], [[k, v] for k, v in r.items()], None))
    guardar_xlsx(f"{out}/CP03_1307905.xlsx", f"CP03 #1307905 - Almacenamiento de trazabilidad en {TABLA}", hojas)
    guardar_json(f"{out}/CP03_1307905.json", {"tc": 1307905, "pasa": pasa, "resumen": resumen,
                 "datos_insertados": {**datos, "DSJSON": f"<{len(datos['DSJSON'])} caracteres, ver CP03_1307905_DSJSON_enviado.json>"},
                 "pasos": log, "snapshots": {n: r for n, r in snaps}})
    return pasa, resumen


# ------------------------------------------------------------------ main ----
def main():
    out = os.path.join("output", "HT_1257355", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(out, exist_ok=True)
    resultados = []
    with conectar() as conn:
        cur = conn.cursor()
        print(f"Conectado como {os.environ['SW_BD_USER']} | owner tabla: {owner()}")
        resultados.append(("CP01 #1307900", *cp01(cur, out)))
        resultados.append(("CP02 #1307903", *cp02(cur, out)))
        if "--solo-lectura" not in sys.argv:
            resultados.append(("CP03 #1307905", *cp03(conn, out, "--commit" in sys.argv)))
    print(f"\n{'TC':<15}{'Resultado':<10}Detalle")
    for tc, ok, det in resultados:
        print(f"{tc:<15}{'PASA' if ok else 'FALLA':<10}{det}")
    print(f"\nEvidencia: {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
