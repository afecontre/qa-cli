"""Marks TCs whose scenario was removed from the refined acceptance criteria (2026-12-01) with "[NO APLICA]" in the title.
State is not changed. A note is added to the history.

Dry-run by default. Use --aplicar to write to ADO.
"""
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

PREFIJO = "[NO APLICA] "
TCS = {  # tc -> HT whose current criteria no longer include its scenario
    1258882: 1242640, 1258883: 1242640, 1337760: 1242640,
    1258885: 1242641, 1324030: 1242641,
    1258892: 1242643,
    1303659: 1282949,
    1303662: 1283001,
}


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for tc, ht in TCS.items():
        f = ado.get_wi(tc)["fields"]
        titulo = f["System.Title"]
        nuevo = titulo if titulo.startswith(PREFIJO) else PREFIJO + titulo
        print(f"TC #{tc} [{f['System.State']}] (HT #{ht})\n  actual: {titulo}\n  nuevo:  {nuevo}")
        if not aplicar or nuevo == titulo:
            continue
        nota = (f"<div>Escenario retirado de los criterios de aceptación vigentes de la HT #{ht} (refinamiento del 2026-12-01). "
                "El caso no se ejecuta ni cuenta para el avance.</div>")
        ops = [{"op": "replace", "path": "/fields/System.Title", "value": nuevo},
               {"op": "add", "path": "/fields/System.History", "value": nota}]
        r = ado._req("PATCH", ado._wit(f"workitems/{tc}?api-version=7.1"),
                     headers=ado._headers(patch=True), json=ops, timeout=30)
        print("  ->", r.status_code)
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito. Use --aplicar.")


if __name__ == "__main__":
    main()
