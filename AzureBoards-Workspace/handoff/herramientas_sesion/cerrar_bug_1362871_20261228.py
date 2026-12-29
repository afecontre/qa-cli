"""Cierra el Bug 1362871 (Reabierto -> Cerrado) con un comentario que resume la verificacion de QA.

Dry-run por defecto. Con --aplicar publica el comentario y cambia el estado. Solo actua si el bug esta en Reabierto.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\cerrar_bug_1362871_20261228.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Verificación QA 2026-12-28 - cierre"
BUG = 1362871
IMG_MS = "Beta-Estable-d9bbc87ad88b93dc6377a9d21957e32ae77e4ab6"

RESULTADO = [
    ("Error de negocio (HTTP 400), servicio real, 2026-12-23", "MedicationRequest 34fa5edd-0666-467f-97bc-035ed31c5a06 (mensaje 23893736413333560)",
     "1 recepción, 1 envío, 0 NACK. El gestor de errores lo tipifica BUSINESS y guarda el objeto "
     "34fa5edd-0666-467f-97bc-035ed31c5a06_2026-12-23T21-46-54-696Z.json en el bucket de deadletter de QA."),
    ("Error técnico HTTP 503 persistente (servicio simulado), 2026-12-28", "MedicationRequest 2cab69a6-781e-4c7b-99d2-7ca297b1049e y 9fcfab03-2271-48a3-8d06-a5b4a36adbd2",
     "1 recepción, 4 envíos (1 + 3 reintentos), 0 NACK, sin notificación a SaludWeb; causa HTTP_503 e intentos=4 en el log. El gestor de errores lo "
     "tipifica TECHNICAL con bundleId = id del MedicationRequest y resourceType = MedicationRequest, y crea el registro PENDING (retry_count 0)."),
    ("Error técnico HTTP 500 persistente (servicio simulado), 2026-12-28", "MedicationRequest e8e0724b-1b9c-4b23-84f3-621f827e888e",
     "Igual que el 503 (causa HTTP_500, 4 envíos, 0 NACK). Con tres pasadas del gestor de reintentos el registro llega a FAILED con retry_count 3."),
    ("Error técnico por timeout (servicio simulado), 2026-12-28", "MedicationRequest cef755c4-9fd5-44b7-a517-3c0231e9eb87",
     "4 envíos, todos con TimeoutException, 0 NACK, causa TIMEOUT e intentos=4. Registro PENDING (retry_count 0) y primera pasada del gestor de reintentos con retry_count 1."),
    ("Reintento con el recurso presente en el store, 2026-12-28", "MedicationRequest 594c3c72-a776-4fa0-97e2-b7d2bae7ca4e",
     "El primer procesamiento agota los 4 envíos (503); el registro queda PENDING. El gestor de reintentos encuentra el recurso en el store y lo republica; "
     "el micro lo reprocesa por la suscripción de reintentos, el Ministerio responde 201 y el registro queda en SENT."),
    ("Recuperación dentro del micro (503, 503 y 201), 2026-12-28", "MedicationRequest c83a58f9-6b08-4b76-8a29-4fb28dd8c7b8",
     "El tercer envío responde 201: se recupera sin llegar al gestor de errores y no genera registro de reintento."),
]

APARTE = [
    "Con el servicio real, el Ministerio sigue respondiendo HTTP 400 err-000 («No tienen 'identifier' y/o 'display'») cuando el Composition se encuentra "
    "y llega sin Composition.identifier.value. Es un tema distinto a este defecto y lo revisa el equipo de desarrollo.",
    "Queda por confirmar con el equipo de desarrollo si un error 5xx con reintentos agotados debe terminar también en la Dead Letter o permanecer en el "
    "flujo de reintentos. Es una definición de diseño que se sigue en las historias de reintentos ({HT1242648} y {HT1242767}) y no cambia lo verificado en este bug.",
]


def comentario(n):
    filas = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td>{html.escape(c)}</td></tr>" for a, b, c in RESULTADO)
    li = "".join(f"<li>{html.escape(x.format(**n))}</li>" for x in APARTE)
    return (f"<div><b>{MARCA}</b></div><br>"
            "<div>Se valida el ajuste y el bug pasa a Cerrado. Con el micro rda-medications-ms, imagen <b>" + IMG_MS + "</b>, el mensaje ya no se reentrega "
            "en bucle: ante un error de negocio y ante errores técnicos (503, 500 y timeout) se recibe una sola vez, no hay NACK y se hace ACK. "
            "Además, el comando al gestor de errores ahora lleva <i>bundleId</i> con el id del MedicationRequest y <i>resourceType = MedicationRequest</i>, "
            "y el gestor lo registra con esos datos.</div><br>"
            '<table border="1" cellpadding="4" style="border-collapse:collapse"><tr style="background:#1F4E78;color:#FFFFFF">'
            "<th>Caso</th><th>Recurso</th><th>Resultado</th></tr>" + filas + "</table><br>"
            "<div><b>Fuera del alcance de este bug:</b></div><ul>" + li + "</ul>"
            "<div>Evidencia: registros del micro, de gestor-errores y de gestor-reintentos de cada corrida; para "
            + html.escape("{TC1259023} y {TC1258906}".format(**n)) + " ya está adjunta en cada caso de prueba.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    f = ado.get_wi(BUG)["fields"]
    nombre = lambda i, t: f"{t} {i} - {ado.get_wi(i)['fields']['System.Title']}"
    n = {"HT1242648": nombre(1242648, "HT"), "HT1242767": nombre(1242767, "HT"),
         "TC1259023": nombre(1259023, "TC"), "TC1258906": nombre(1258906, "TC")}
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    print(f"Bug {BUG} [{f['System.State']}] {f['System.Title']}")
    if f["System.State"] != "Reabierto":
        print("   OMITIDO: el bug no está en Reabierto.")
        return
    txt = html.unescape(comentario(n).replace("</tr>", "\n").replace("</td>", " | ").replace("</li>", "\n").replace("<li>", "  - ")
                        .replace("<br>", "\n").replace("</div>", "\n"))
    import re
    txt = re.sub(r"<[^>]+>", "", txt)
    if any(w in txt.lower() for w in ("apikey", "bearer", "authorization")):
        raise SystemExit("[ABORTA] el comentario contiene algo parecido a una credencial.")
    if aplicar:
        ya = MARCA in ado._req("GET", ado._wit(f"workItems/{BUG}/comments?api-version=7.1-preview.4"), headers=ado._headers(), timeout=30).text
        if ya:
            print("   OMITIDO: ya tiene el comentario de este cierre.")
            return
        ok = ado.comentar(BUG, comentario(n))
        if ok:
            ado.set_estado(BUG, "Cerrado")
        print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado: {ado.get_wi(BUG)['fields']['System.State']}")
    else:
        print("   (dry-run) estado Reabierto -> Cerrado y comentario.\n\nTexto del comentario (sin etiquetas HTML):\n")
        print(txt)
        print("Para escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
