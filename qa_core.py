# -*- coding: utf-8 -*-
"""
qa_core.py - Modulo comun del toolkit qa-cli.

Centraliza lo que hoy esta duplicado en 14 scripts:
  - Carga de config.json
  - Autenticacion y headers de Azure DevOps
  - Operaciones ADO (leer WI, cambiar estado, comentar, adjuntar)
  - Utilidades compartidas (limpiar_html, es_gherkin)

Uso tipico:
    from qa_core import Config, ADO, limpiar_html, es_gherkin

    cfg = Config()                 # lee config.json
    ado = ADO(cfg)                 # toma AZURE_DEVOPS_PAT del entorno
    wi = ado.get_wi(1129579, relations=True)
    ado.set_estado(1129579, "En progreso")
    ado.comentar(1129579, "<b>Hola</b>")
    url = ado.subir_attachment("evidencia.json")
    ado.vincular_attachment(1129579, url, "evidencia.json")
"""
import base64
import json
import os
import re
import sys
import time

import requests

# Consolas Windows con codepage heredado (cp1252) revientan al imprimir
# tildes/emes/cajas Unicode de los banners. Forzamos UTF-8 en stdout/stderr.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

TIMEOUT = 30
API = "7.1"                 # version unica para todo el toolkit
API_COMMENTS = "7.1-preview.4"
API_WIQL = "7.1"


# ============================================================
# CONFIG
# ============================================================
class Config:
    """Lee config.json (utf-8-sig por el BOM de Windows) y expone lo comun."""

    def __init__(self, path="config.json"):
        if not os.path.exists(path):
            raise SystemExit(f"[ERROR] No se encontro {path}. "
                             f"Copia config.json.example -> config.json")
        with open(path, encoding="utf-8-sig") as f:
            self._raw = json.load(f)
        self.organization = self._raw["organization"]
        self.project = self._raw["project"]
        self.base = f"https://dev.azure.com/{self.organization}"
        self.output_dir = self._raw.get("output_dir", "output")

    def get(self, clave, default=None):
        return self._raw.get(clave, default)


# ============================================================
# CLIENTE AZURE DEVOPS
# ============================================================
class ADO:
    """Cliente minimo de Azure DevOps con auth por PAT."""

    def __init__(self, cfg: Config, pat=None):
        self.cfg = cfg
        self.pat = pat or os.environ.get("AZURE_DEVOPS_PAT")
        if not self.pat:
            from getpass import getpass
            self.pat = getpass("PAT de Azure DevOps: ").strip()
        if not self.pat:
            raise SystemExit("[ERROR] PAT requerido (AZURE_DEVOPS_PAT)")

    # ---- request con reintentos ----
    def _req(self, method, url, **kwargs):
        """Reintenta hasta 3 veces ante errores de red o 5xx (backoff: 1s, 2s)."""
        ultima_exc = None
        r = None
        for intento in range(3):
            try:
                r = requests.request(method, url, **kwargs)
                if r.status_code < 500:
                    return r
            except (requests.exceptions.ConnectionError,
                    requests.exceptions.Timeout) as exc:
                ultima_exc = exc
            if intento < 2:
                time.sleep(2 ** intento)
        if ultima_exc:
            raise ultima_exc
        return r

    # ---- headers ----
    def _headers(self, patch=False, octet=False):
        token = base64.b64encode(f":{self.pat}".encode()).decode()
        h = {"Authorization": f"Basic {token}"}
        if octet:
            h["Content-Type"] = "application/octet-stream"
        elif patch:
            h["Content-Type"] = "application/json-patch+json"
        else:
            h["Content-Type"] = "application/json"
        return h

    def _wit(self, recurso):
        return f"{self.cfg.base}/{self.cfg.project}/_apis/wit/{recurso}"

    # ---- lectura ----
    def get_wi(self, wid, relations=False):
        exp = "&$expand=relations" if relations else ""
        url = self._wit(f"workitems/{wid}?api-version={API}{exp}")
        r = self._req("GET", url, headers=self._headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None

    def get_varios(self, ids, relations=True):
        if not ids:
            return []
        exp = "&$expand=relations" if relations else ""
        todos = []
        for i in range(0, len(ids), 200):
            lote = ",".join(str(x) for x in ids[i:i + 200])
            url = self._wit(f"workitems?ids={lote}{exp}&api-version={API}")
            r = self._req("GET", url, headers=self._headers(), timeout=TIMEOUT)
            if r.status_code == 200:
                todos.extend(r.json().get("value", []))
        return todos

    def get_descendientes(self, parent_id):
        """IDs de todos los descendientes (recursivo) via WIQL."""
        query = f"""
            SELECT [System.Id] FROM workitemLinks
            WHERE [Source].[System.Id] = {parent_id}
            AND [System.Links.LinkType] = 'System.LinkTypes.Hierarchy-Forward'
            MODE (Recursive)
        """
        url = self._wit(f"wiql?api-version={API_WIQL}")
        r = self._req("POST", url, headers=self._headers(), json={"query": query}, timeout=TIMEOUT)
        if r.status_code != 200:
            return []
        ids = []
        for rel in r.json().get("workItemRelations", []):
            if rel.get("target") and rel.get("rel"):
                tid = rel["target"]["id"]
                if tid != parent_id:
                    ids.append(tid)
        return ids

    # ---- escritura ----
    def set_estado(self, wid, estado):
        url = self._wit(f"workitems/{wid}?api-version={API}")
        ops = [{"op": "add", "path": "/fields/System.State", "value": estado}]
        r = self._req("PATCH", url, headers=self._headers(patch=True), json=ops, timeout=TIMEOUT)
        return r.status_code in (200, 201)

    def comentar(self, wid, texto_html):
        url = self._wit(f"workItems/{wid}/comments?api-version={API_COMMENTS}")
        r = self._req("POST", url, headers=self._headers(), json={"text": texto_html}, timeout=TIMEOUT)
        return r.status_code in (200, 201)

    def subir_attachment(self, ruta, nombre=None):
        """Sube el archivo en `ruta`. El nombre visible en ADO es `nombre` si
        se pasa (para no depender del nombre real del archivo en disco, ej.
        un tempfile), o el basename de `ruta` en caso contrario."""
        nombre = nombre or os.path.basename(ruta)
        url = self._wit(f"attachments?fileName={nombre}&api-version={API}")
        with open(ruta, "rb") as f:
            r = requests.post(url, headers=self._headers(octet=True), data=f.read(), timeout=60)
        return r.json().get("url") if r.status_code in (200, 201) else None

    def vincular_attachment(self, wid, attachment_url, nombre):
        url = self._wit(f"workitems/{wid}?api-version={API}")
        ops = [{"op": "add", "path": "/relations/-",
                "value": {"rel": "AttachedFile", "url": attachment_url,
                          "attributes": {"name": nombre, "comment": nombre}}}]
        r = self._req("PATCH", url, headers=self._headers(patch=True), json=ops, timeout=TIMEOUT)
        return r.status_code in (200, 201)


# ============================================================
# UTILIDADES COMPARTIDAS
# ============================================================
def limpiar_html(html):
    if not html:
        return ""
    t = html
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"</p>", "\n", t, flags=re.I)
    t = re.sub(r"</div>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&")
    t = t.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    return t.strip()


def es_gherkin(tc):
    desc = limpiar_html(tc.get("fields", {}).get("System.Description", "")).lower()
    return all(k in desc for k in ("feature:", "scenario:", "given", "when", "then"))


def cargar_json(path):
    """Carga JSON tolerando BOM de Windows."""
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


# ============================================================
# CATALOGO COMPARTIDO (para que los adaptadores no dependan de
# ejecutar_tcs.py y se evite el import circular)
# ============================================================
_catalogo_cache = None


def cargar_catalogo(path="tcs_catalog.json"):
    """Carga tcs_catalog.json una sola vez (cacheado) y lo comparte entre
    ejecutar_tcs.py y cualquier adaptador que lo necesite (ej. datos_prueba)."""
    global _catalogo_cache
    if _catalogo_cache is None:
        _catalogo_cache = cargar_json(path)
    return _catalogo_cache


def resolver_path_params(template, path_params, datos_prueba=None):
    """Reemplaza {variables} en un path template con valores de datos_prueba.
    Generico: no depende de ningun estado global de un script en particular."""
    datos_prueba = datos_prueba if datos_prueba is not None else {}
    resultado = template
    for var, key in (path_params or {}).items():
        valor = datos_prueba.get(key, key)
        resultado = resultado.replace("{" + var + "}", str(valor))
    return resultado


def obtener_apikey(tipo, ambiente_config):
    """Devuelve la apikey segun el tipo declarado en el TC: 'valida'/'invalida'/'vacia'."""
    if tipo == "valida":
        return os.environ.get(ambiente_config["apikey_env"])
    elif tipo == "invalida":
        return "INVALID_KEY_FOR_TESTING_ONLY"
    elif tipo == "vacia":
        return ""
    else:
        return os.environ.get(ambiente_config["apikey_env"])