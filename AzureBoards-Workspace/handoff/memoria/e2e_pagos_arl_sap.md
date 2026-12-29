---
name: e2e-pagos-arl-sap
description: "Cómo se ejecutan de punta a punta los TCs de pagos SAP ARL (HT 1236964/1236962/1236963) con e2e_pagos_arl.py, y resultados/hallazgos de la corrida del 2026-10-05"
metadata:
  type: project
---

**Script:** `e2e_pagos_arl.py` en el repo (`--fase pagos`, `--tc <ids>`, `--factura`). Evidencia por TC en `output/ejecuciones/ARL_pagos_<ts>/TC_<id>.txt` + `evidencia.json`.

**Cómo funciona el ambiente (QA, 2026-10-05):**
- Disparar job: `POST .../integradores-facturas-pagos/facturas/pagos?process=payment&segment=ARL` → 202 `{status: RUNNING, jobId}` (asíncrono). Para estados: `process=paymentstatus` (valores válidos: payment | paymentstatus). El 500 de EPS del 2026-10-01 probablemente fue por no enviar `segment`.
- Ciclo: fila en `payments` PENDING → resuelve siifa_invoice_id y cuentas → COMPLETED (con `payment_tracking_siifa_id` = IdSeguimientoFacturaPago) o FAILED_REPORTED. ~60 s.
- Evento en `payment.response.arl.queue` (0 consumers, se acumula): `{result:{code,message,status_invoice,siifaInvoicePaymentId}, bankReference, billingNumber, nitContractor, nitContracting}`.
- Factura con saldo: 1364674697 (emisión 2026-09-23). 1364674698 SIN saldo (400 "excede el saldo disponible"). `/v1/facturas` ignora `Pagina`. Usar amount=1.

**Resultados 2026-10-05 (run B8332D):** PASSED 1286204/06/24/25 (pago OK, id 4530), 1286226 (ids 4529/4530/4531 distintos), 1286211, 1286212, 1286214, 1286215, 1286218, 1286219 ("Valor fuera de rango permitido"), 1286235 (duplicado: misma fila, mismo id 4530, attempt concatenado "Pago duplicado..."), lote mixto 1286233.

**Hallazgos vs criterios de aceptación (pendientes de decisión con dev/PO):**
1. Valor 0 / negativo: el integrador los rechaza antes de SIIFA → van a `payment.arl.queue.DLQ` (x-death reason=rejected), sin fila ni evento de error en la cola de respuesta. AC pide evento de error.
2. Factura sin radicar / inexistente / NIT contratante distinto: quedan PENDING "Factura no radicada en SIIFA, pendiente de reintento" — se reintentan a diario (job ~03:00), sin evento de error. AC 1236964 esc.3 los lista como error de negocio sin reintentos infinitos.
3. Sin forma de probar desde la cola: IdContratoAnticipo (el mensaje no tiene ese campo; 1286207/1286208), token 401 y rol SIIFA_Admin (1286221/1286223/1286229), SIIFA 5xx (1286234), fecha igual a radicación (1286213, la API no expone fecha de radicación).

Relacionado: [[topologia-rabbitmq-pagos-siifa]], [[regla-plan-pruebas-obligatorio-por-sprint]]

**Fase estados 2026-10-05 (run C584ED, `--fase estados`, tabla `payment_status`, 1 fila por bank_reference):**
- PASSED: 1286237 (1402→1404, QSFD691402, id 4527), 1286238 (1402→1405, QSFD691404, id 4524), 1286242 (1403 → 400 de SIIFA "debe ser 1402, 1404 o 1405").
- BUG probable 1286239: sin `observacion` → SIIFA 400 "Tipo de dato inválido" (AC: observación opcional).
- BUG probable 1286240: observación de 1000 chars → rechazada a `payment.state.arl.queue.DLQ` (AC permite hasta 1000). 1001 también va a DLQ (rechazo OK, pero sin evento de error).
- Transición no permitida 1286244 (1404→1405 sobre QSFD691402): el integrador SOBREESCRIBE la fila (invoice_status pasa a 1405, status PENDING, response sigue con el 200 viejo) y queda "No se encontro un pago consignado coincidente en SIIFA, pendiente de reintento" → reintento diario, no error de negocio.
- Pago inexistente 1286243 → PENDING mismo mensaje (reintento). NIT distinto 1286246 → PENDING "Factura no radicada" (reintento).
- Mensaje sin bankReference/invoiceStatus 1286249: desaparece sin fila, sin DLQ y sin evento.
- Otro tester publicó estados a la misma cola ese día (refs '4999', '337950'...): correlacionar siempre por bank_reference propio.

**Subido a ADO 2026-10-05 (Cerrado + adjunto `evidencia_TC_<id>_20261005.txt` + comentario PASS):** 1286204, 1286206, 1286211, 1286212, 1286214, 1286215, 1286218, 1286219, 1286224, 1286225, 1286226, 1286227, 1286231, 1286233, 1286235, 1286237, 1286238, 1286242 (18). Archivos en `output/ejecuciones/ARL_subida_ADO_20261005/`.
Andrés pidió explícitamente: subir SOLO los exitosos; los fallidos/hallazgos los analiza él antes de subir evidencia — no tocarlos en ADO sin su OK.
Pendientes en New: hallazgos 1286209, 1286210, 1286216, 1286217, 1286222, 1286228, 1286230, 1286239, 1286240, 1286241, 1286243, 1286244, 1286246, 1286249; no probables desde cola 1286205, 1286207, 1286208, 1286213, 1286221, 1286223, 1286229, 1286234, 1286247, 1286248; reintentos (validar tras job nocturno) 1286232, 1286250; topología 1286203, 1286236 (automatizables vía API Rabbit, no ejecutados aún).

**CIERRE 2026-10-05 — 48/48 TCs clasificados en ADO** (convención: Passed=Cerrado; Failed=Impedimento+tag `QA-Failed`; Bloqueado=Impedimento+tag `QA-Bloqueado`; evidencia xlsx `evidencia_BD_TC_<id>_20261005.xlsx` en `output/ejecuciones/ARL_subida_ADO_20261005/`, generador scratchpad `evidencia_final.py`):
- Passed 23: + 1286203/1286236 (topología, verificada por API Rabbit), 1286213 (radicación de 1364674697 = 2026-09-29: 28/09 rechazado, 29/09 aceptado id 6104), 1286232/1286250 (FAILED_REPORTED no se reintentan tras 2 jobs extra), 1286233. Cadena completa pago→1404 (QC6015FE04, id 6096) adjunta como complemento a 1286237.
- Failed 16: 1286209, 10, 16, 17, 20, 22, 28, 30, 39, 40, 41, 43, 44, 46, 49, 51 (1286251: evento de error de estados no trae CodigoEstado y siifaInvoicePaymentId=null). NO se abrieron Bugs: Andrés decide con dev/PO.
- Bloqueados 9: 1286205, 07, 08, 21, 23, 29, 34, 47, 48 (motivo y desbloqueo en comentario).
- Pendiente: el job nocturno debería reintentar los PENDING (D09, D10, D13, QAB8332D02, QEC584EDNOEXISTE, QSFD691402) — revisar attempt_message el 2026-10-06 como evidencia extra del hallazgo de reintentos.
