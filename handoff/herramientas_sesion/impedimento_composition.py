"""Pasa a Impedimento las HT del Componente Integrador bloqueadas por el 400 TECH-001 del Composition, con el motivo en Discussion."""
import sys

sys.path.insert(0, r"C:\Sura\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

HTS = {
    1242640: "la resolución de Patient depende del Bundle del RDA que se obtiene del Composition",
    1242643: "la resolución de Practitioner depende del Bundle del RDA que se obtiene del Composition",
    1282949: "la resolución del Encounter depende del Bundle del RDA que se obtiene del Composition",
    1242646: "el flujo se detiene en la consulta del Composition y no llega a construir ni enviar el direccionamiento",
}


def comentario(motivo):
    return (
        "<div><b>Impedimento QA:</b> la consulta del Composition al Gobierno responde "
        "<b>400 TECH-001</b> (\"Error de validación en la solicitud\", <code>fields</code> vacío) en todas las ejecuciones, "
        f"por lo que no es posible probar esta HT: {motivo}.</div><br>"
        "<div><b>Evidencia:</b></div><ul>"
        "<li>rda-medications-ms (imagen <code>Beta-Estable-4f438d5</code>) llama "
        "<code>POST https://api.labsura.com/interoperability/v1/composition/prescripcion</code> "
        "(eapb=EPS010, CC 1037600201) y recibe 400 TECH-001.</li>"
        "<li>Reproducido el 2026-11-05 con los recursos de la HT 1242638 y el 2026-11-06 con el request de referencia "
        "entregado por desarrollo (fechas 2026-07-22 a 2026-09-29), que funcionaba en dev y lab: mismo error.</li>"
        "<li>Descartado como causa: fechas futuras y estructura del recurso.</li></ul>"
        "<div><b>Responsable de la revisión:</b> Luis Rafael Vicent (HT 1242639 – Resolver Referencias a Recursos del "
        "Gobierno: Composition) se llevó la tarea de determinar la causa.</div>"
        "<div><b>Para retomar:</b> cuando la consulta del Composition responda 200 en QA, la HT vuelve a Disponible pruebas.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for ht, motivo in HTS.items():
        f = ado.get_wi(ht)["fields"]
        print(ht, "|", f["System.State"], "-> Impedimento |", f["System.Title"])
        if aplicar:
            print("   comentario", ado.comentar(ht, comentario(motivo)), "| estado", ado.set_estado(ht, "Impedimento"))
    if not aplicar:
        print("\n--- comentario (ejemplo 1242640) ---\n", comentario(HTS[1242640]))


if __name__ == "__main__":
    main()
