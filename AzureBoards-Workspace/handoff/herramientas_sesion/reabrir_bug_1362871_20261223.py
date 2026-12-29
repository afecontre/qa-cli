"""Reabre el Bug 1362871 (Solucionado -> Reabierto) con un comentario que explica por que la validacion de QA sigue incompleta.

Dry-run por defecto. Con --aplicar publica el comentario y cambia el estado. Solo actua si el bug esta en Solucionado.
Uso (desde la raiz del repo):  py handoff\\herramientas_sesion\\reabrir_bug_1362871_20261223.py [--aplicar]
"""
import html
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)
from qa_core import ADO, Config  # noqa: E402

MARCA = "Reapertura QA 2026-12-23"
BUG = 1362871
IMG_1 = "Beta-Estable-43ff1f5b6c2e8545753498b9f2f71a6d7d20c499"
IMG_2 = "Beta-Estable-cff47292488f4a1c6ca3cce1f1d32642a1694fce"

VALIDADO = [
    "Sin bucle: ante un rechazo de negocio (HTTP 400) y ante un error técnico (HTTP 503 con los reintentos agotados) el mensaje se recibe "
    "una sola vez, no hay NACK y se hace ACK. Imagen <b>" + IMG_1 + "</b>: casos 400 y 503. Imagen <b>" + IMG_2 + "</b>: caso 400 "
    "contra el servicio real (messageId 23882702187717797).",
    "El micro envía el comando <i>errores.recibidos</i> a la app <i>gestor-errores</i>.",
    "En la prueba con la imagen " + IMG_1 + ", el gestor registró el error usando el id del MedicationRequest como bundleId "
    "(ErrorRetryControl en PENDING, retry_count 0).",
]

FALTA = [
    "Repetir el error técnico (5xx y timeout) con la imagen " + IMG_2 + ". Con esa imagen solo se probó el HTTP 400.",
    "Confirmar en el gestor de errores que llegan <i>bundleId</i> y <i>resourceType = MedicationRequest</i>. En los logs del micro no se ve "
    "el contenido del comando. En los logs del gestor de la prueba del 2026-12-22 aparece: no fue posible parsear errorPayload a "
    "CompleteErrorDto (entryPointInfo), se asume TECHNICAL por defecto, con step y component en null.",
    "Verificar el destino final del mensaje (Dead Letter / bucket). Hasta ahora solo se observó el registro en PENDING; no se ha visto "
    "el bucket ni un reintento posterior.",
]


def comentario():
    li = lambda xs: "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
    return (f"<div><b>{MARCA}</b></div><br>"
            "<div>El bug pasa de Solucionado a Reabierto porque la validación de QA todavía no está completa. Se reconoce el avance "
            "del ajuste: se reabre para dejar trazabilidad de lo que falta confirmar, no porque el ajuste esté fallando.</div><br>"
            "<div><b>Lo que sí se validó en QA el 2026-12-22:</b></div>" + li(VALIDADO) +
            "<div><b>Lo que falta para darlo por solucionado:</b></div>" + li(FALTA) +
            "<div>Cuando se complete lo anterior, QA actualiza el bug con la evidencia de la validación.</div>")


def main():
    aplicar = "--aplicar" in sys.argv
    ado = ADO(Config())
    f = ado.get_wi(BUG)["fields"]
    print(f"[{'APLICANDO' if aplicar else 'DRY-RUN - no se escribe en ADO'}]\n")
    print(f"Bug {BUG} [{f['System.State']}] {f['System.Title']}")
    if f["System.State"] != "Solucionado":
        print("   OMITIDO: el bug no está en Solucionado.")
        return
    if aplicar:
        ok = ado.comentar(BUG, comentario())
        ado.set_estado(BUG, "Reabierto")
        print(f"   comentario: {'OK' if ok else 'NO PUBLICADO'} · estado: {ado.get_wi(BUG)['fields']['System.State']}")
    else:
        print("   (dry-run) estado Solucionado -> Reabierto y comentario.")
        print("\nTexto del comentario (sin etiquetas HTML):")
        print(html.unescape(comentario().replace("</li>", "\n").replace("<li>", "  - ").replace("<br>", "\n")
                            .replace("</div>", "\n").replace("</ul>", "").replace("<ul>", "")
                            .replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "")
                            .replace("<div>", "")))
        print("Para escribir en ADO: agregar --aplicar.")


if __name__ == "__main__":
    main()
