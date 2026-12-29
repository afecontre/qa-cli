---
name: feedback-evidencia-bd-visual
description: "Andrés quiere la evidencia de BD de los TCs como Excel con formato visual (no CSV/JSON crudo), validando pago y notificación por separado"
metadata:
  type: feedback
---

La evidencia de base de datos que se adjunta a los Casos de prueba debe ser **legible para un usuario**: Excel (.xlsx) con hoja Resumen (resultado PASSED en verde, qué se validó, jobId, consulta SQL para reproducir) + una hoja por tabla con encabezados de color, columnas clave resaltadas y estado coloreado (verde COMPLETED/200, rojo FAILED_REPORTED/4xx, amarillo PENDING). JSON dentro de .txt o CSV plano no le basta ("resáltalo bonito, buena visibilidad para un usuario", 2026-10-05).

**Why:** quien revisa la evidencia (PO, gate, auditoría) no es técnico; tiene que ver el resultado de un vistazo.

**How to apply:** en flujos de pagos SIIFA, el pago (`process=payment`, tabla `payments`) y la notificación de estado (`process=paymentstatus`, tabla `payment_status`, enlazada por `payment_id`) se validan por separado — en los TCs de notificación mostrar ambas filas. No adjuntar evidencia que deje ver casos fallidos que Andrés aún no ha analizado (él revisa los fallos antes de subir). Generador usado: scratchpad `extracto_xlsx.py` (openpyxl; fechas con tz → isoformat).

Relacionado: [[e2e-pagos-arl-sap]], [[gate-alm-excelencia-tecnica]]
