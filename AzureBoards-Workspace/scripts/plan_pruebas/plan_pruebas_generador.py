# -*- coding: utf-8 -*-
"""
plan_pruebas_generador.py - Genera el HTML del "Plan de Pruebas" replicando
EXACTAMENTE la estructura de tablas de la plantilla oficial (#1096673):
  Tabla 1: TIPO DE PRUEBA (12 cols) + TIPO DE EJECUCION (2 cols) + ID HUs/Actividades/Roles
  Tabla 2: SET DE DATOS

Uso tipico:
    from plan_pruebas_generador import generar_html_plan

    filas = [
        {"tipo_prueba": ["Funcional", "Integración"], "tipo_ejecucion": "Automatizada",
         "id_hus": "1171857, 1171859, 1171867", "actividades": "...", "roles": ""},
        {"tipo_prueba": ["Funcional"], "tipo_ejecucion": "Manual",
         "id_hus": "1171858, 1171860", "actividades": "...", "roles": ""},
    ]
    html = generar_html_plan(alcance="...", estrategia_texto="...", filas=filas, set_datos=[])
"""

TIPOS_PRUEBA = ["Unitarias", "Análisis estático", "Integración", "Revisión par",
                "P. Humo", "Funcional", "Seguridad", "Rendimiento", "Regresión",
                "P. Aceptación", "Exploratorias", "Otro"]

_TD = ("style=\"padding:4px 6px;border:1px solid rgb(212,212,212);"
       "text-align:center;vertical-align:middle;font-size:10pt;"
       "font-family:'Helvetica Neue',sans-serif;\"")
_TD_L = ("style=\"padding:4px 6px;border:1px solid rgb(212,212,212);"
         "text-align:left;vertical-align:middle;font-size:10pt;"
         "font-family:'Helvetica Neue',sans-serif;\"")
_TH = _TD.replace("text-align:center", "text-align:center;font-weight:700;background:#f2f2f2")


def _fila_tipo_prueba(fila):
    marcados = set(fila.get("tipo_prueba", []))
    tds = "".join(
        f"<td {_TD}>{'X' if t in marcados else '&nbsp;'}</td>" for t in TIPOS_PRUEBA
    )
    tds += f"<td {_TD}>{fila.get('otro_cual', '&nbsp;') or '&nbsp;'}</td>"
    exec_marcado = fila.get("tipo_ejecucion", "")
    tds += f"<td {_TD}>{'X' if exec_marcado == 'Manual' else '&nbsp;'}</td>"
    tds += f"<td {_TD}>{'X' if exec_marcado == 'Automatizada' else '&nbsp;'}</td>"
    tds += f"<td {_TD_L}>{fila.get('id_hus', '&nbsp;') or '&nbsp;'}</td>"
    tds += f"<td {_TD_L}>{fila.get('actividades', '&nbsp;') or '&nbsp;'}</td>"
    tds += f"<td {_TD_L}>{fila.get('roles', '&nbsp;') or '&nbsp;'}</td>"
    return f"<tr>{tds}</tr>"


def _tabla_tipo_prueba(filas):
    encabezado_tipos = "".join(f"<th {_TH}>{t}</th>" for t in TIPOS_PRUEBA)
    filas_html = "".join(_fila_tipo_prueba(f) for f in filas)
    return f"""
<table style="border-collapse:collapse;width:100%;">
  <tr>
    <th colspan="{len(TIPOS_PRUEBA)+1}" {_TH}>TIPO DE PRUEBA (marcar con una "x")</th>
    <th colspan="2" {_TH}>TIPO DE EJECUCIÓN (marcar con una "x")</th>
    <th {_TH}>ID HUs ESTRATEGIA</th>
    <th {_TH}>ACTIVIDADES</th>
    <th {_TH}>ROLES ADICIONALES</th>
  </tr>
  <tr>{encabezado_tipos}<th {_TH}>¿Cuál?</th><th {_TH}>Manual</th><th {_TH}>Automatizada</th>
     <th {_TH}></th><th {_TH}></th><th {_TH}></th></tr>
  {filas_html}
</table>"""


def _tabla_set_datos(set_datos):
    filas_html = "".join(
        f"<tr><td {_TD_L}>{d.get('condicion','&nbsp;')}</td>"
        f"<td {_TD}>{d.get('calidad_sn','&nbsp;')}</td>"
        f"<td {_TD}>{d.get('otro_equipo','&nbsp;')}</td>"
        f"<td {_TD}>{d.get('requiere_migracion','&nbsp;')}</td>"
        f"<td {_TD}>{d.get('requiere_maduracion','&nbsp;')}</td>"
        f"<td {_TD_L}>{d.get('condiciones_maduracion','&nbsp;')}</td></tr>"
        for d in set_datos
    ) or (f"<tr><td {_TD_L}>&nbsp;</td><td {_TD}>&nbsp;</td><td {_TD}>&nbsp;</td>"
          f"<td {_TD}>&nbsp;</td><td {_TD}>&nbsp;</td><td {_TD_L}>&nbsp;</td></tr>")
    return f"""
<table style="border-collapse:collapse;width:100%;">
  <tr>
    <th {_TH}>CONDICIONES SET DATOS REQUERIDO</th>
    <th colspan="2" {_TH}>DATOS GENERADOS POR:</th>
    <th colspan="3" {_TH}>CONDICIONES REQUERIDAS</th>
  </tr>
  <tr><th {_TH}></th><th {_TH}>CALIDAD (S/N)</th><th {_TH}>OTRO EQUIPO ¿CUÁL?</th>
      <th {_TH}>REQUIERE MIGRACIÓN (S/N)</th><th {_TH}>REQUIERE MADURACIÓN (S/N)</th>
      <th {_TH}>CONDICIONES MADURACIÓN</th></tr>
  {filas_html}
</table>"""


def generar_html_plan(alcance, estrategia_texto, filas, set_datos=None,
                      nota_no_probado=""):
    set_datos = set_datos or []
    return f"""
<p><strong>ALCANCE</strong>:</p>
<p>{alcance}</p>
<p><strong>ESTRATEGIA</strong>:</p>
<p>{estrategia_texto}</p>
<p style="color:rgb(192,57,43);">Se debe indicar mínimamente: (a) el aspecto que NO se probará,
(b) el motivo y (c) el plan de contingencia. {nota_no_probado}</p>
<p><strong>ESTRATEGIA</strong> (por favor diligencie la siguiente tabla para indicar lo que
aplica para el sprint):</p>
{_tabla_tipo_prueba(filas)}
<p><strong>SET DE DATOS</strong>:</p>
{_tabla_set_datos(set_datos)}
"""