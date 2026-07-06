# -*- coding: utf-8 -*-
"""qa_core.py - Modulo comun del toolkit qa-cli."""
import base64, json, os, re
import requests

TIMEOUT = 30
API = "7.1"
API_COMMENTS = "7.1-preview.4"
API_WIQL = "7.1"


class Config:
    def __init__(self, path="config.json"):
        if not os.path.exists(path):
            raise SystemExit(f"[ERROR] No se encontro {path}")
        with open(path, encoding="utf-8-sig") as f:
            self._raw = json.load(f)
        self.organization = self._raw["organization"]
        self.project = self._raw["project"]
        self.base = f"https://dev.azure.com/{self.organization}"
        self.output_dir = self._raw.get("output_dir", "output")

    def get(self, clave, default=None):
        return self._raw.get(clave, default)


class ADO:
    def __init__(self, cfg: Config, pat=None):
        self.cfg = cfg
        self.pat = pat or os.environ.get("AZURE_DEVOPS_PAT")
        if not self.pat:
            from getpass import getpass
            self.pat = getpass("PAT de Azure DevOps: ").strip()
        if not self.pat:
            raise SystemExit("[ERROR] PAT requerido (AZURE_DEVOPS_PAT)")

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

    def get_wi(self, wid, relations=False):
        exp = "&$expand=relations" if relations else ""
        url = self._wit(f"workitems/{wid}?api-version={API}{exp}")
        r = requests.get(url, headers=self._headers(), timeout=TIMEOUT)
        return r.json() if r.status_code == 200 else None

    def get_varios(self, ids, relations=True):
        if not ids:
            return []
        exp = "&$expand=relations" if relations else ""
        todos = []
        for i in range(0, len(ids), 200):
            lote = ",".join(str(x) for x in ids[i:i + 200])
            url = self._wit(f"workitems?ids={lote}{exp}&api-version={API}")
            r = requests.get(url, headers=self._headers(), timeout=TIMEOUT)
            if r.status_code == 200:
                todos.extend(r.json().get("value", []))
        return todos

    def get_descendientes(self, parent_id):
        query = f"""
            SELECT [System.Id] FROM workitemLinks
            WHERE [Source].[System.Id] = {parent_id}
            AND [System.Links.LinkType] = 'System.LinkTypes.Hierarchy-Forward'
            MODE (Recursive)
        """
        url = self._wit(f"wiql?api-version={API_WIQL}")
        r = requests.post(url, headers=self._headers(), json={"query": query}, timeout=TIMEOUT)
        if r.status_code != 200:
            return []
        ids = []
        for rel in r.json().get("workItemRelations", []):
            if rel.get("target") and rel.get("rel"):
                tid = rel["target"]["id"]
                if tid != parent_id:
                    ids.append(tid)
        return ids

    def set_estado(self, wid, estado):
        url = self._wit(f"workitems/{wid}?api-version={API}")
        ops = [{"op": "add", "path": "/fields/System.State", "value": estado}]
        r = requests.patch(url, headers=self._headers(patch=True), json=ops, timeout=TIMEOUT)
        return r.status_code in (200, 201)

    def comentar(self, wid, texto_html):
        url = self._wit(f"workItems/{wid}/comments?api-version={API_COMMENTS}")
        r = requests.post(url, headers=self._headers(), json={"text": texto_html}, timeout=TIMEOUT)
        return r.status_code in (200, 201)

    def subir_attachment(self, ruta):
        nombre = os.path.basename(ruta)
        url = self._wit(f"attachments?fileName={nombre}&api-version={API}")
        with open(ruta, "rb") as f:
            r = requests.post(url, headers=self._headers(octet=True), data=f.read(), timeout=60)
        return r.json().get("url") if r.status_code in (200, 201) else None

    def vincular_attachment(self, wid, attachment_url, nombre):
        url = self._wit(f"workitems/{wid}?api-version={API}")
        ops = [{"op": "add", "path": "/relations/-",
                "value": {"rel": "AttachedFile", "url": attachment_url,
                          "attributes": {"comment": nombre}}}]
        r = requests.patch(url, headers=self._headers(patch=True), json=ops, timeout=TIMEOUT)
        return r.status_code in (200, 201)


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
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)