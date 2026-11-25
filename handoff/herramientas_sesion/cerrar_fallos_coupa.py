"""Cierra los TC COUPA que fallaron por validación del Swagger, con la explicación del equipo de desarrollo.
Uso: python cerrar_fallos_coupa.py            (dry-run)
     python cerrar_fallos_coupa.py --aplicar"""
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

FIRMA = "<div>— Andrés Contreras, QA</div>"
DEV = ("{MENCION} revisó el resultado e indicó que las respuestas que fallaron corresponden a la "
       "<b>validación del Swagger (especificación OpenAPI) del proxy</b>, que rechaza la solicitud antes de consultar a COUPA.")
PLAN = {
    1326915: ("Rechazo de la solicitud cuando el parámetro checkpoint es inválido o está ausente",
              "Cerrado",
              f"{DEV}<br>El proxy rechaza con HTTP 400 el checkpoint ausente o inválido sin consultar a COUPA. "
              "El mensaje de formato inválido lo genera la validación del Swagger y no detalla el formato esperado; "
              "se acepta como comportamiento del proxy."),
    1326918: ("Rechazo de solicitud con contract_id inválido y renovación de token vencido",
              "Cerrado",
              f"{DEV}<br>El contract_id con formato inválido se rechaza con HTTP 400 sin consultar a COUPA. "
              "Sin contract_id (GET /contratos/detalles/?filter=contract) el proxy responde 404 FORMAT-002, "
              "respuesta de la validación del Swagger según el equipo de desarrollo; se acepta como comportamiento del proxy. La renovación del token ante un 401 "
              "no es replicable desde QA."),
    1326917: ("Obtención exitosa del detalle de un contrato en COUPA reenviando parámetros variables",
              "Cerrado",
              f"{DEV}<br>El detalle con filter=contract funciona para contratos de distintos tipos y conserva la estructura de COUPA. "
              "<b>Observación para el PO:</b> por la validación del Swagger, el proxy rechaza los parámetros adicionales "
              "(HTTP 400) y la consulta sin parámetros (HTTP 401). Esto difiere del escenario 2 del criterio de aceptación "
              "de la HT 1312673 (\"reenviar exactamente los parámetros recibidos, sin exigir una lista fija\" y "
              "\"funcionar igual sin filter\"). La aceptación de esta diferencia, o el ajuste del criterio, queda a "
              "decisión del PO en la certificación de la HT."),
}


MENCION = None


def comentario(tc, titulo, nota):
    nota = nota.replace("{MENCION}", MENCION or "El equipo de desarrollo")
    return (f"<div><b>Cierre QA – TC {tc}</b>: {titulo}</div><br><div>{nota}</div><br>"
            "<div>La evidencia de la ejecución del 23-nov-2026 sigue adjunta a este caso.</div>" + FIRMA)


def main():
    global MENCION
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    dev = ado.get_wi(1312673)["fields"].get("System.AssignedTo") or {}
    print("Mención:", dev.get("displayName"), "|", dev.get("uniqueName"))
    if "esnemeji" not in (dev.get("uniqueName") or "").lower():
        raise SystemExit("[ABORTA] la persona asignada a la HT 1312673 no es esnemeji; no se menciona a nadie")
    MENCION = (f'<a href="#" data-vss-mention="version:2.0,{dev["id"]}">@{dev["displayName"]}</a>')
    for tc, (titulo, destino, nota) in PLAN.items():
        actual = ado.get_wi(tc)["fields"]["System.State"]
        print(f"TC {tc} {titulo} | {actual} -> {destino}")
        if aplicar:
            print("   comentario", ado.comentar(tc, comentario(tc, titulo, nota)), "| estado", ado.set_estado(tc, destino))
        else:
            print("   ", comentario(tc, titulo, nota).replace("<br>", "\n    ").replace("<div>", "").replace("</div>", " ")
                  .replace("<b>", "").replace("</b>", ""), "\n")
    if aplicar:
        for w in ado.get_varios(list(PLAN), relations=False):
            print(w["id"], w["fields"]["System.State"])


if __name__ == "__main__":
    main()
