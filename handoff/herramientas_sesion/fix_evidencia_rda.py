"""Evidencia formal para el gate (HT 1242636 y 1257355): las capturas ya pegadas en la Discusion existen como blob
en ADO pero no como relacion AttachedFile; aqui solo se vinculan, sin modificar contenido."""
import html
import re
import sys
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config, TIMEOUT  # noqa: E402

TCS = {1242636: (1258869, 1258870, 1258871), 1257355: (1307900, 1307903, 1307905)}
aplicar = "--aplicar" in sys.argv
ado = ADO(Config())

for ht, tcs in TCS.items():
    for tc in tcs:
        r = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=TIMEOUT)
        urls = []
        for c in r.json().get("comments", []):
            urls += re.findall(r'<img[^>]+src="([^"]+)"', c["text"]) + re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", c["text"])
        urls = list(dict.fromkeys(html.unescape(u) for u in urls if "/_apis/wit/attachments/" in u))
        for i, u in enumerate(urls, 1):
            nombre = f"Evidencia_TC_{tc}_{i}_" + parse_qs(urlparse(u).query).get("fileName", ["captura.png"])[0]
            print(f"[{ht}] {tc}: {nombre}")
            if aplicar:
                ado.vincular_attachment(tc, u.split("?")[0], nombre)
        if aplicar and urls:
            ado.comentar(tc, f"<div><b>Evidencia formal (gate ALM)</b>: se vinculan como adjunto formal las {len(urls)} captura(s) "
                             "ya pegadas en la Discusión de este caso (mismo archivo, sin modificaciones).</div>")

if aplicar:
    for w in ado.get_varios([t for v in TCS.values() for t in v]):
        print(w["id"], sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
