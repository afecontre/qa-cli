"""Corrige lo publicado con cargar_evidencia_coupa_basepath.py el 2026-12-17:
1. TC 1326917: el JSON de llamadas traía el número de documento de usuarios de COUPA sin enmascarar. Se desvincula ese adjunto,
   se sube la versión enmascarada con el mismo nombre y se actualiza el enlace en el comentario QA.
   (El blob anterior deja de estar vinculado al TC; ADO no permite borrarlo por API.)
2. TC 1326914: la nota decía "mismo resultado"; el veredicto es igual pero cambiaron los datos del ambiente.
Uso: python corregir_evidencia_coupa_basepath.py            (dry-run)
     python corregir_evidencia_coupa_basepath.py --aplicar"""
import json
import re
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
sys.stdout.reconfigure(encoding="utf-8")
from qa_core import ADO, Config  # noqa: E402

RUTA = r"C:\Sura\AzureBoards-Workspace\output\HT_1312673\20261217_174341\TC_1326917.json"
NOMBRE = "Llamadas_TC_1326917_HT1312673_basePath_coupa_20261217.json"
DOC_SIN_MASCARA = re.compile(r'"[^"]*documento[^"]*":\s*"(?!\*\*\*)[^"]+"')  # campo documento con valor distinto de ***
MARCA = "Re-ejecución QA por cambio de basePath"
NOTA_VIEJA = "<b>Notas:</b> Mismo resultado que la ejecución del 2026-11-23 con el basePath anterior.</div>"
NOTA_NUEVA = ("<b>Notas:</b> Mismo veredicto que la ejecución del 2026-11-23. Cambian los datos del ambiente: el listado empieza "
              "en el id 43 (antes 209) y con offset=50 llegan 50 ids (antes 19).</div>")


def comentarios(ado, tc):
    H = ado._headers()
    return [c for c in ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=H, timeout=60).json()["comments"]
            if MARCA in c["text"]]


def patch_comentario(ado, tc, cid, texto):
    r = ado._req("PATCH", ado._wit(f"workItems/{tc}/comments/{cid}?api-version=7.1-preview.4"), headers=ado._headers(),
                 json={"text": texto}, timeout=60)
    return r.status_code


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    assert not DOC_SIN_MASCARA.search(open(RUTA, encoding="utf-8").read()), "el JSON local sigue sin enmascarar"
    print("MODO:", "APLICAR" if aplicar else "DRY-RUN", "\n")

    # 1. TC 1326917
    wi = ado.get_wi(1326917, relations=True)
    rels = wi.get("relations", [])
    idx = [i for i, r in enumerate(rels) if r["rel"] == "AttachedFile" and r["attributes"].get("name") == NOMBRE]
    com = comentarios(ado, 1326917)
    print(f"TC 1326917: desvincular {len(idx)} adjunto(s) '{NOMBRE}', subir versión enmascarada, actualizar enlace en {len(com)} comentario(s)")
    if aplicar and len(idx) == 1:
        i = idx[0]; vieja = rels[i]["url"]
        ops = [{"op": "test", "path": f"/relations/{i}/url", "value": vieja}, {"op": "remove", "path": f"/relations/{i}"}]
        r = ado._req("PATCH", ado._wit(f"workitems/1326917?api-version=7.1"), headers=ado._headers(patch=True), json=ops, timeout=60)
        print("   desvincular", r.status_code)
        nueva = ado.subir_attachment(RUTA, NOMBRE)
        print("   subir", "OK" if nueva else "ERROR", "| vincular", ado.vincular_attachment(1326917, nueva, NOMBRE))
        for c in com:
            if vieja in c["text"]:
                print("   comentario", patch_comentario(ado, 1326917, c["id"], c["text"].replace(vieja, nueva)))

    # 2. TC 1326914
    com = [c for c in comentarios(ado, 1326914) if NOTA_VIEJA in c["text"]]
    print(f"\nTC 1326914: corregir la nota en {len(com)} comentario(s)")
    if aplicar:
        for c in com:
            print("   comentario", patch_comentario(ado, 1326914, c["id"], c["text"].replace(NOTA_VIEJA, NOTA_NUEVA)))

    if aplicar:
        print("\nVERIFICACIÓN")
        wi = ado.get_wi(1326917, relations=True)
        urls = [r["url"] for r in wi["relations"] if r["rel"] == "AttachedFile" and r["attributes"].get("name") == NOMBRE]
        print(f"   TC 1326917: {len(urls)} adjunto '{NOMBRE}'")
        for u in urls:
            txt = ado._req("GET", u, headers=ado._headers(), timeout=60).text
            print(f"   contenido vinculado con documento sin enmascarar: {bool(DOC_SIN_MASCARA.search(txt))}")
        c = comentarios(ado, 1326917)
        print(f"   enlace del comentario apunta al nuevo: {all(u in c[0]['text'] for u in urls) if c else 'sin comentario'}")
        print(f"   TC 1326914 nota corregida: {any('Mismo veredicto' in x['text'] for x in comentarios(ado, 1326914))}")


if __name__ == "__main__":
    main()
