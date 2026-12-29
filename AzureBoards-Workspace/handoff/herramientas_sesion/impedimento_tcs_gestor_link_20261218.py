"""Reemplaza, en la Discussion de los 4 TC en Impedimento, el texto 'HT madre: ...' por un enlace a la HT.

Edita el comentario ya publicado (no crea uno nuevo). Dry-run por defecto. Con --aplicar edita.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\impedimento_tcs_gestor_link_20261218.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Impedimento QA 2026-12-18"
BUG = 1362871
TCS = {1258906: 1242648, 1258904: 1242647, 1259023: 1242767, 1259024: 1242767}


def comentario(base, ht, ht_titulo):
    url_ht = f"{base}/_workitems/edit/{ht}"
    url_bug = f"{base}/_workitems/edit/{BUG}"
    return (f"<div><b>{MARCA}</b></div><br>"
            f"<div>Historia técnica: <a href=\"{url_ht}\">{ht} - {html.escape(ht_titulo)}</a>, que también quedó en Impedimento.</div><br>"
            f"<div>Motivo: el Bug <a href=\"{url_bug}\">{BUG}</a> (el mensaje se reentrega en bucle cuando falla el envío al gestor de errores, "
            "porque se exige un Bundle id persistido y el mensaje es un MedicationRequest). Para validar este caso hace falta que se desplieguen "
            "el ajuste del equipo de desarrollo del lado del microservicio y el ajuste del equipo de interoperabilidad.</div><br>"
            "<div>Cuando estén desplegados se reejecuta este caso y se levanta el impedimento.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    base = ado._wit("").rsplit("/_apis", 1)[0]
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    for tc, ht in TCS.items():
        titulo_ht = ado.get_wi(ht)["fields"]["System.Title"]
        r = ado._req("GET", ado._wit(f"workItems/{tc}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30)
        mios = [c for c in r.json().get("comments", []) if MARCA in c.get("text", "")]
        print(f"TC {tc} -> HT {ht} · comentarios con la marca: {[c['id'] for c in mios]}")
        if len(mios) != 1:
            print("   OMITIDO: se esperaba exactamente 1 comentario con la marca.\n")
            continue
        if "_workitems/edit/%d" % ht in mios[0]["text"]:
            print("   OMITIDO: ya tiene el enlace.\n")
            continue
        if aplicar:
            p = ado._req("PATCH", ado._wit(f"workItems/{tc}/comments/{mios[0]['id']}?api-version=7.1-preview.4"),
                         headers={**ado._headers(), "Content-Type": "application/json"},
                         json={"text": comentario(base, ht, titulo_ht)}, timeout=30)
            print(f"   edición: HTTP {p.status_code}\n")
        else:
            print(f"   (dry-run) se editaría el comentario {mios[0]['id']}.\n")
    print("Texto nuevo (ejemplo TC 1259023):")
    print("  Historia técnica: [1242767 - HT - Ajuste a envio de errores a Gestor de errores para DeadLetter](enlace), que también quedó en Impedimento.")
    print("  Motivo: el Bug [1362871](enlace) (...)")
    if not aplicar:
        print("\nPara escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
