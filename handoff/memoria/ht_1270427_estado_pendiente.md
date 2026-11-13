---
name: ht-1270427-estado-pendiente
description: "Estado a mitad de camino de la validación de la HT #1270427 (unificación pagos SIIFA) al 2026-09-22 — qué quedó cerrado, qué está pendiente de decisión del usuario"
metadata: 
  node_type: memory
  type: project
  originSessionId: 097dfeda-0220-4cda-b2c8-41fb194d74d0
  modified: 2026-09-24T17:12:05.924Z
---

**Contexto:** HT #1270427 "Unificación de registros de pago con trazabilidad concatenada de intentos en el Integrador SIIFA" (subtarea 1275203 "Pruebas de aceptación", estado New). Ver [[datos_prueba_siifa_pagos_bankreference_upsert]] para el comportamiento esperado (upsert por `bankReference`).

**Hecho el 2026-09-22:**
- Creados 2 Test Cases hijos de la HT: **#1275470** (pago nuevo) y **#1275471** (upsert/concatenación), vía `qa-cli.py` (le corregí un bug real: el subproceso `code` se comía el stdin del `input()` de confirmación — fix con `stdin=subprocess.DEVNULL`, sin commitear).
- **TC #1275470 cerrado como Passed** con evidencia real adjunta (RabbitMQ + Postman + DBeaver).
- **TC #1275471 sin cerrar.** Se encontró evidencia real en Postgres (host correcto `35.185.27.40`, esquema real `sc_siifa_payment_integrator`, NO "integrador" — cuidado con ese typo) consultando `sc_siifa_payment_integrator.payments`:
  - `bank_reference='REF-BBVA-124'` (payment_id=3): 1 sola fila, actualizada 3 veces, `attempt_message` concatenado con separador `||` — evidencia CORRECTA del upsert/concatenación.
  - `bank_reference='REF-BBVA-123'`: **DOS filas** (payment_id=1 y 2), creadas con 1 segundo de diferencia (21:15:15 y 21:15:16 UTC) — duplicidad real, probable condición de carrera (dos mensajes casi simultáneos ambos hacen el check-then-act de "¿existe?" antes de que el primero inserte).

**Pendiente de decisión del usuario (a 2026-09-22):**
1. Cómo cerrar TC #1275471: con evidencia de REF-BBVA-124 (Passed) + Bug aparte por la condición de carrera de REF-BBVA-123 — o marcarlo Failed directamente porque el criterio de aceptación no distingue timing.
2. Confirmar si REF-BBVA-123 es un dato viejo (de antes del despliegue del fix) o un bug vigente — no se investigó a fondo, solo se observó el dato crudo.
3. Credenciales de conexión reutilizables para próximas sesiones: Postgres `db-siifa-integrador` en host `35.185.27.40:5432`, usuario `postgres`, password en `BD_PASS` (env). El host `34.23.227.177` (el que usa `data/tcs_devoluciones.json` para devoluciones) dio timeout para esto — no asumir que es el mismo host para todos los módulos SIIFA.

**Actualización 2026-09-24:**
- El PAT de ADO en `set_env.ps1` había expirado (401); Andrés dio uno nuevo y quedó actualizado en el archivo.
- Se crearon 3 Test Cases nuevos hijos de la HT (estado New, sin ejecutar aún, mismo area/iteration path que #1275470/#1275471 — `Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA`, Sprint 4 Q2 2026):
  - **#1277762** Rechazo de un pago con monto inválido (amount negativo, bankReference REF-BBVA-201)
  - **#1277763** Rechazo de un pago con cuenta bancaria destino inválida (destinationBankAccount "123", bankReference REF-BBVA-202)
  - **#1277764** Reenvío del mismo pago 3 veces consecutivas, mismo bankReference REF-BBVA-203 — valida que attempt_message concatene 3 intentos en 1 sola fila (extiende la investigación de la condición de carrera de REF-BBVA-123)
- **Hallazgo bloqueante para ejecutar cualquiera de estos (y para reintentar #1275471):** la cola RabbitMQ `sura.siifa.invoice.payment.eps.queue` (CloudAMQP `exotic-cobalt-camel.rmq2.cloudamqp.com`, vhost `siifa`, mismo user `qa_usr`/`RABBIT_PASS`) tenía **261 mensajes acumulados, 0 consumers**, y el endpoint de drenado `POST https://api.labsura.com/siifaintegrador/v1/integradores-facturas-pagos/facturas/pagos?process=payment` (sin body — el body va en el mensaje de la cola, no en este POST) devolvía **409 Conflict de forma persistente** (reintentado con espera, mismo resultado). No se determinó la causa raíz (posible job atascado o servicio caído) — pendiente de que backend/soporte lo revise antes de poder cerrar evidencia real de estos 3 TCs.
- Nota técnica importante: a diferencia de lo que parecía, el POST a `?process=payment` NO lleva el payload del pago en el body — solo dispara el drenado de lo que ya esté publicado en la cola (mismo patrón que `drenar()` en `e2e_devoluciones.py` para devoluciones). El payload va publicado directo a la cola vía la Management API de RabbitMQ (`publicar()` en `e2e_devoluciones.py`, reutilizable tal cual para pagos).

Relacionado: [[datos_prueba_siifa_pagos_bankreference_upsert]], [[regla_plan_pruebas_obligatorio_por_sprint]]

**Actualización 2026-10-01:**
- Cola `payment.eps.queue` amaneció en 0 (el bloqueo de 261 msgs se liberó). Hay un job nocturno (~03:00 hora Col / 08:00 UTC) que reprocesa pagos PENDING (se ve en el attempt_message de REF-BBVA-200).
- El duplicado de REF-BBVA-123 (payment_id=2) ya no existe: alguien lo borró. Nuevo caso: REF-BBVA-301 tiene 2 filas (id 9 amount 55, id 10 amount 56) — con monto distinto crea fila nueva, así que la llave de upsert parece ser bankReference + datos, no solo bankReference. Confirmar con dev si es por diseño.
- Se publicaron 5 msgs (REF-BBVA-201, -202, 3x -203) para TCs 1277762/63/64; el drenado `?process=payment` devolvió **500 Internal Server Error**; los 5 msgs quedaron en la cola sin procesar. Evidencia en `output/ejecuciones/HT1270427_20261001_080909/evidencia.json`.
- El shell de VS Code tiene un AZURE_DEVOPS_PAT viejo en env que tapa el de set_env.ps1 (cargar_credenciales_ps1 usa setdefault) — hacer pop antes de cargar.
