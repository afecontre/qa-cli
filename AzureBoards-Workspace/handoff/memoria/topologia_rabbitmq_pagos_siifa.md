---
name: topologia-rabbitmq-pagos-siifa
description: "Nombres reales de exchanges/colas RabbitMQ de pagos SIIFA (EPS vs ARL) entregados por desarrollo — ojo, la cola de cambio de estado EPS NO lleva sufijo .eps"
metadata:
  type: reference
---

Patrón (vhost `siifa`, CloudAMQP QA, todos `direct`): `sura.siifa.invoice.<topic>.exchange` → routing `<topic>.routing` → `<topic>.queue`, DLQ `<topic>.queue.DLQ` (routing `<topic>.DLQ`).

| Flujo | EPS (`<topic>`) | ARL / SAP (`<topic>`) |
|---|---|---|
| Pago (entrada) | payment.eps | payment.arl |
| Respuesta pago | payment.response.eps | payment.response.arl |
| Cambio de estado (entrada) | payment.state (sin .eps!) | payment.state.arl |
| Respuesta cambio estado | payment.state.response (sin .eps!) | payment.state.response.arl |

Error real cometido 2026-10-02: en los TCs de HT 1236963 (SAP = ARL) usé `payment.state.queue` asumiendo que era genérica; es la de EPS. Corregido en 34 TCs. Todas las ARL verificadas existentes en QA el 2026-10-02; `payment.arl.queue` y `payment.state.arl.queue` tenían 500 msgs y 0 consumers ese día.

Relacionado: [[ht-1270427-estado-pendiente]], [[regla-plan-pruebas-obligatorio-por-sprint]]

**Script del desarrollador `scriptPagos.py` (recibido 2026-10-05):** carga masiva vía pika (AMQP 5672) que publica N pagos a `payment.<seg>.exchange` y, en el MISMO loop, una confirmación de estado por pago a `payment.state.<seg>.exchange` (invoiceStatus 1404). De ahí salieron los 500+500 msgs vistos el 2026-10-02. Formato real de mensajes:
- Pago: nitContracting(890903790 ARL), nitContractor(811007832), billingNumber, originBankAccount, originBankCode, destinationBankAccount, destinationBankCode, sourceCode 111002, subSourceCode 112005, amount, issueDate, bankReference, observation.
- Estado: nitContractor, nitContracting, billingNumber, invoiceStatus (string), amount, bankReference, observacion (en español). NO lleva IdSeguimientoFacturaPago: el pago se ubica por billingNumber+bankReference.
- Facturas radicadas para datos de prueba: GET `https://api.labsura.com/siifaintegrador/v1/facturas?NitEmisor=811007832&NitAdquiriente=890903790&TieneRadicado=true` con x-apikey (SIIFA_APIKEY sirve) + header `Business-Line: 890903790` → 115 facturas el 2026-10-05.
- Trae credenciales en claro como defaults: no copiarlo al repo así.
- BD: tabla `sc_siifa_payment_integrator.payment_status` guarda los cambios de estado (columna segment). El 2026-10-05 `payments` y `payment_status` estaban VACÍAS (alguien limpió la BD; se perdió la evidencia de REF-BBVA-124 del TC #1275471).
