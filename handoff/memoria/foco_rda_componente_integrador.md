---
name: foco-rda-componente-integrador
description: "Foco QA RDA: desde 2026-11-09 PRIORIDAD = Feature 1242540 '3. Apigee' (proxies, presión del facilitador); Componente Integrador 1242538 queda en espera por el 400 del Composition"
metadata:
  node_type: memory
  type: project
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-10T17:30:02.778Z
---

Jerarquía: Proyecto 1242529 "RDA - EPS Direccionamiento" > Épica 1242534 > Features 1242537 Onboarding, 1242538 Componente Integrador, **1242540 Apigee**, 1242539 Salud Web (no nuestra: [[alcance-qa-rda-sin-saludweb]]).

**Cambio 2026-11-09:** a Andrés le "jalaron las orejas"; el facilitador le pasó el backlog y la orden es **avanzar rápido con las HT de Apigee** y no perder tiempo con las 4 del integrador en Impedimento (1242640/43, 1282949, 1242646).

HT Apigee a ejecutar (todas Disponible pruebas, asignadas a Andrés, TCs en New):
- 1242680 Proxy RDA-Direccionamiento (recibe MRA → Healthcare API → Pub/Sub): TC 1258972, 1258973, 1258974, 1313863
- 1242690 Proxy token Entra ID: TC 1259002, 1259003, 1259004
- 1242681 Proxy $enviar-direccionamiento (micro usa `/interoperability/v1/medication/addressing`): TC 1258975, 1258976, 1258977
- 1242682 Proxy $consultar-rda-con-prescripcion-eapb (`/interoperability/v1/composition/prescripcion`, hoy 400 TECH-001 siempre): TC 1258978, 1258979, 1258980
- 1242683 Proxy Composition $document (`/interoperability/v1/composition/{id}/document`): TC 1258981, 1258982, 1258983

**Estado 2026-11-10** (script `e2e_apigee_rda.py --ht <id>`; apikeys en env User `RDA_APIKEY_MINSALUD` (proxies Ministerio) y `RDA_APIKEY_RECEPCION` (proxy recepción `POST /interoperability/v1/addressing/medications`, espera **Bundle**); carga ADO con scratchpad `cargar_evidencia_apigee.py`):
- Cerrados con evidencia: 1258981, 1258983, 1258978, 1258979, 1258975 (obs. 201 vs 200), 1258977, 1258973.
- Cerrados 2026-11-10 con nota "5xx no replicable (José)" + 405/415: 1258982, 1258980, 1258976. Cerrados token (indirecto por headers): 1259002, 1259003, 1259004 (scratchpad `cerrar_errores_y_token.py`). → **1242683, 1242682, 1242681, 1242690 con todos sus TC cerrados: listas para avisar al PO.**
- **Sin cargar a ADO** (decisión Andrés "A"): 1258972, 1258974, 1313863 → proxy recepción guarda el Bundle collection como recurso Bundle en el store, no crea MedicationRequest ni evento; validar con José (¿Bundle transaction?). Evidencia en `output/HT_1242680/20261110_113132`.
  José (2026-11-10): la persistencia en HealthCare **no es del alcance del proxy**; validarlo con **Luis** antes de decidir esos 3 TC.
- José: 201 viene del Ministerio, se acepta. 5xx (500/503/504) los origina el Ministerio, no replicables en QA (contrato OpenAPI lista 400/401/404/405/415/429/500/503/504 con ErrorResponse).
- 1242690 token: sin servicio expuesto, Apigee resuelve el token internamente → prueba indirecta por headers (`e2e_apigee_token_contrato.py`: Bearer falso → 200; 405/415 del contrato), evidencia `output/HT_1242690/20261110_122451`. Asignada a Bolívar.
- Ministerio detecta duplicado por medicamento+paciente+farmacia+EAPB+authoredOn+validityPeriod.end. Quedaron 2 direccionamientos extra en sandbox (726a16bb, 07bb31bd) de corridas con bug del script.

**Why:** prioridad del facilitador/sprint.
**How to apply:** proponer siempre Apigee primero; ejecutar rápido con evidencia formal. Base host `https://api.labsura.com`, header `x-apikey`.

Relacionado: [[pendientes-rda-abiertos]]
