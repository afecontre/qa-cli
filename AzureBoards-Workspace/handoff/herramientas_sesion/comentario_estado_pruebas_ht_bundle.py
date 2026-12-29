"""Adds a consolidated "Estado de pruebas QA 2026-12-04" comment to HTs 1242640, 1242643 and 1282949.
It documents the scope adjustment of 2026-12-01/02, the valid TCs with their latest evidence, the retired scenarios and the
decision of 2026-12-03 about "Bundle no disponible". Does NOT change any state.

Dry-run by default. Use --aplicar to write to ADO.
"""
import sys

sys.path.insert(0, r"C:\PROGRAMACION\qa-cli\AzureBoards-Workspace")
from qa_core import ADO, Config  # noqa: E402

BUNDLE_NO_DISP = (
    "Escenario «Bundle no disponible»: se cubrió con un paciente sin RDA (CC 9999000111), mensaje de Pub/Sub 23630268644637956 "
    "publicado el 2026-11-26 17:04 COT. La búsqueda del Composition no devolvió resultados (candidatesFound=0, "
    "documentAvailable=false), el microservicio continuó en modo desacoplado con las referencias construidas desde los datos "
    "de SaludWeb y no realizó consultas adicionales al Gobierno entre la búsqueda y el envío. Esta evidencia fue aceptada por "
    "la analista el 2026-12-03. Si más adelante se logra forzar el fallo del detalle del Composition (404, 400 o 500), el "
    "escenario se repetirá de forma literal."
)
CIERRE = (
    "Conclusión: los TC vigentes de esta HT están Cerrados, con evidencia adjunta en cada uno. Este comentario reemplaza el "
    "estado de pruebas del 2026-11-27 (casos dependientes de datos de prueba), que ya no aplica por el ajuste de alcance. "
    "La HT queda lista para revisión del PO."
)

HTS = {
    1242640: {
        "nombre": "HT - Resolver Referencias Patient desde el Bundle del RDA",
        "ajuste": [
            "El 2026-12-01 se ajustaron los criterios: se retiraron los escenarios «Patient encontrado con campos obligatorios "
            "incompletos», «Bundle no contiene recurso Patient» y «Validación de consistencia entre el Patient del Bundle y el "
            "paciente original». Quedaron vigentes 2 escenarios: Escenario 1 (Patient encontrado y extraído exitosamente) y "
            "Escenario 4 (Bundle no disponible en memoria por fallo en la HT anterior).",
            "Los casos de prueba de los escenarios retirados fueron eliminados.",
        ],
        "tcs": [
            ("1258881", "Resolución exitosa del Patient desde el Bundle del RDA en formato acoplado", "Cerrado",
             "Escenario 1. Ejecuciones QA del 2026-11-25, 11-26 y 11-27, con evidencia adjunta (Excel y JSON)."),
            ("1337761", "Bundle del RDA no disponible: el Patient se construye desacoplado", "Cerrado",
             "Escenario 4. Ejecución QA del 2026-11-26 con evidencia adjunta; decisión del 2026-12-03 en el TC."),
        ],
        "salvedad": "Salvedad declarada: nombre, género y fecha de nacimiento del Patient no se registran en el log, por lo que se "
                    "validó lo que el log permite observar (Patient.id, identifier y la referencia acoplada).",
    },
    1242643: {
        "nombre": "HT - Resolver Referencias Practitioner desde el Bundle del RDA",
        "ajuste": [
            "El 2026-12-01 se ajustaron los criterios: se retiraron los escenarios «Practitioner encontrado con campos "
            "obligatorios incompletos» y «Bundle no contiene recurso Practitioner». Quedaron vigentes 2 escenarios: Escenario 1 "
            "(Practitioner encontrado y extraído exitosamente) y Escenario 4 (Bundle no disponible en memoria por fallo en la "
            "HT anterior). El 2026-12-02 se precisó que la HT anterior es la obtención del detalle del Composition.",
            "Los casos de prueba de los escenarios retirados fueron eliminados, salvo el TC 1258891, que se conserva Cerrado "
            "con su evidencia y no cuenta para la cobertura de los criterios vigentes.",
        ],
        "tcs": [
            ("1258890", "Resolución exitosa del Practitioner prescriptor desde el Bundle del RDA en formato acoplado", "Cerrado",
             "Escenario 1. Ejecuciones QA del 2026-11-25, 11-26 y 11-27, con evidencia adjunta (Excel y JSON)."),
            ("1337762", "Bundle del RDA no disponible: el Practitioner se construye desacoplado", "Cerrado",
             "Escenario 4. Ejecución QA del 2026-11-26 con evidencia adjunta; decisión del 2026-12-03 en el TC."),
            ("1258891", "Bundle sin recurso Practitioner: referencia desacoplada y continuidad del flujo", "Cerrado",
             "Escenario retirado del criterio. Se conserva por su evidencia del 2026-11-25; no cuenta para la cobertura."),
        ],
        "salvedad": None,
    },
    1282949: {
        "nombre": "* HT - Resolver Referencia al Encounter desde el Bundle del RDA",
        "ajuste": [
            "El 2026-12-01 se ajustaron los criterios: se retiraron los escenarios «Encounter encontrado con campos obligatorios "
            "incompletos» y «Bundle no contiene recurso Encounter». Quedaron vigentes 2 escenarios: Escenario 1 (Encounter "
            "encontrado y extraído exitosamente) y Escenario 2 (Bundle no disponible en memoria por fallo en la HT anterior). "
            "El 2026-12-02 se precisó que la HT anterior es la obtención del detalle del Composition.",
            "Los casos de prueba de los escenarios retirados fueron eliminados.",
        ],
        "tcs": [
            ("1303658", "Resolución de la referencia Encounter en formato acoplado desde el Bundle del RDA", "Cerrado",
             "Escenario 1. Ejecuciones QA del 2026-11-25, 11-26 y 11-27, con evidencia adjunta (Excel y JSON)."),
            ("1303660", "Omisión de la resolución del Encounter cuando el Bundle no está disponible en memoria", "Cerrado",
             "Escenario 2. Ejecución QA del 2026-11-26 con evidencia adjunta; decisión del 2026-12-03 en el TC."),
        ],
        "salvedad": "Salvedad declarada: el tipo, el periodo, el sujeto y el prestador del Encounter no se registran en el log, por "
                    "lo que se validó lo que el log permite observar (Encounter.id y la referencia acoplada).",
    },
}


def html_comentario(ht_id, d):
    filas = "".join(
        f"<tr><td>{i}</td><td>{n}</td><td>{e}</td><td>{ev}</td></tr>" for i, n, e, ev in d["tcs"])
    partes = [
        f"<div><b>Estado de pruebas QA 2026-12-04</b> - HT {ht_id} - {d['nombre']}</div>",
        "<div><b>1. Ajuste de alcance de los criterios</b></div>",
        *[f"<div>{x}</div>" for x in d["ajuste"]],
        "<div><b>2. Casos de prueba vigentes</b></div>",
        "<table border='1' cellpadding='3'><tr><th>TC</th><th>Nombre</th><th>Estado</th><th>Cobertura y evidencia</th></tr>"
        f"{filas}</table>",
        "<div><b>3. Escenario «Bundle no disponible»</b></div>",
        f"<div>{BUNDLE_NO_DISP}</div>",
    ]
    if d["salvedad"]:
        partes += ["<div><b>4. Salvedad</b></div>", f"<div>{d['salvedad']}</div>"]
    partes += [f"<div><b>Conclusión</b></div>", f"<div>{CIERRE}</div>"]
    return "".join(partes)


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    for ht_id, d in HTS.items():
        wi = ado.get_wi(ht_id)["fields"]
        print(f"\n===== #{ht_id} [{wi['System.State']}] {wi['System.Title']} =====")
        for x in d["ajuste"]:
            print("AJUSTE:", x)
        for i, n, e, ev in d["tcs"]:
            print(f"TC {i} [{e}] {n} | {ev}")
        if d["salvedad"]:
            print("SALVEDAD:", d["salvedad"])
    print("\nBUNDLE NO DISPONIBLE (igual en las 3):", BUNDLE_NO_DISP)
    print("\nCIERRE (igual en las 3):", CIERRE)
    if not aplicar:
        print("\n[DRY-RUN] Nada escrito (el estado de las HT no se cambia). Use --aplicar.")
        return
    for ht_id, d in HTS.items():
        print(ht_id, "comentario", "OK" if ado.comentar(ht_id, html_comentario(ht_id, d)) else "FALLO")


if __name__ == "__main__":
    main()
