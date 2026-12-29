---
name: datos-prueba-siifa-pagos-bankreference-upsert
description: "bankReference debe ser único por caso de \"pago nuevo\" en el integrador de pagos SIIFA; reenviar el mismo valor dispara upsert (UPDATE), no INSERT"
metadata: 
  node_type: memory
  type: project
  originSessionId: 097dfeda-0220-4cda-b2c8-41fb194d74d0
  modified: 2026-09-22T22:42:24.834Z
---

En el Integrador de Pagos SIIFA (endpoint `POST https://api.labsura.com/siifaintegrador/v1/integradores-facturas-pagos/facturas/pagos?process=payment`, cola RabbitMQ `sura.siifa.invoice.payment.eps.queue`), el campo `bankReference` del payload actúa como identificador único del pago en la tabla `payments` (schema `sc_siifa_payment_integrador`, BD `db-siifa-integrador`).

**Comportamiento (por diseño, HT [[gate_alm_excelencia_tecnica|#1270427]] "Unificación de registros de pago con trazabilidad concatenada"):**
- Si el `bankReference` NO existe en `payments` → INSERT de un registro nuevo.
- Si el `bankReference` YA existe → se bloquea el INSERT y se hace UPDATE del registro existente, concatenando el nuevo mensaje en `attempt_message` con formato `[YYYY-MM-DDTHH:MM] mensaje` y actualizando `status` al resultado del último intento.

**Por qué importa:** si estás probando el caso "pago nuevo" y reusas un `bankReference` ya usado en una prueba anterior, no se crea un registro nuevo — se actualiza el viejo. Esto puede confundirse con un bug (referencia "no coincide" con lo esperado) cuando en realidad es el upsert funcionando correctamente.

**Cómo aplicar:**
- Para probar el flujo de "pago nuevo" (TC #1275470 en ADO): usar un `bankReference` que nunca se haya usado (ej. incrementar el sufijo, `REF-BBVA-125`, `-126`, ...).
- Para probar el flujo de "actualización/concatenación" (TC #1275471 en ADO): reenviar deliberadamente el mismo `bankReference` de un pago ya existente y verificar en DBeaver (tabla `payments`) que `attempt_message` concatenó el nuevo intento en el mismo `payment_id`, sin crear una fila nueva.
- Validado end-to-end el 2026-09-22 por Andrés: ambos caminos confirmados con evidencia en DBeaver.
