"""Revierte en los TCs de HT 1257355 (SaludWeb, Leonardo) los vinculos AttachedFile y el comentario agregados por QA."""
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, API, Config, TIMEOUT  # noqa: E402

aplicar = "--aplicar" in sys.argv
ado = ADO(Config())

for tc in (1307900, 1307903, 1307905):
    w = ado.get_wi(tc, relations=True)
    idx = [i for i, r in enumerate(w.get("relations", []))
           if r["rel"] == "AttachedFile" and r["attributes"].get("name", "").startswith(f"Evidencia_TC_{tc}_")]
    url = ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4")
    mios = [c["id"] for c in ado._req("GET", url, headers=ado._headers(), timeout=TIMEOUT).json().get("comments", [])
            if "Evidencia formal (gate ALM)" in c["text"]]
    print(tc, "vinculos a quitar:", len(idx), "| comentarios a borrar:", mios)
    if not aplicar:
        continue
    if idx:
        ops = [{"op": "test", "path": "/rev", "value": w["rev"]}] + \
              [{"op": "remove", "path": f"/relations/{i}"} for i in sorted(idx, reverse=True)]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc}?api-version={API}"), headers=ado._headers(patch=True), json=ops, timeout=TIMEOUT)
        print("   vinculos", r.status_code)
    for cid in mios:
        r = ado._req("DELETE", ado._wit(f"workItems/{tc}/comments/{cid}?api-version=7.1-preview.4"), headers=ado._headers(), timeout=TIMEOUT)
        print("   comentario", cid, r.status_code)

if aplicar:
    for w in ado.get_varios([1307900, 1307903, 1307905]):
        print(w["id"], sum(1 for r in w.get("relations", []) if r["rel"] == "AttachedFile"), "adjuntos")
