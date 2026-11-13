---
name: pendientes-rda-abiertos
description: "PENDIENTES RDA que Andrés pidió no olvidar (2026-11-06): 400 TECH-001 del Gobierno en Composition y TC 1258876 que consulta Composition tras fallo mandatory. Recordárselos al retomar RDA."
metadata:
  node_type: memory
  type: project
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-11T20:10:25.502Z
---

Andrés pidió explícitamente el 2026-11-06: **"no me dejes olvidar de los pendientes"**. Al retomar RDA (inicio de sesión, "qué sigue", daily), recordarle el estado de estos dos:

1. **400 TECH-001 del Gobierno al consultar el Composition**: HT 1242639 (Luis Rafael Vicent, En progreso) y HT 1281924 (Jose Johuar Mosquera, Planeado). Bloquea 1242640, 1242643, 1282949, 1242646 del Feature Componente Integrador: **pasadas a Impedimento el 2026-11-06** con motivo en Discussion (script scratchpad `impedimento_composition.py`); devolverlas a Disponible pruebas cuando el Composition responda 200 en QA. El 2026-11-06 se reprodujo con el request de referencia de Luis (fechas pasadas, perfil MinSalud, que funcionaba en dev/lab) → mismo 400 (evidencia `output/RDA_composition_datos_luis/20261106_165550/`). Descartado: fechas futuras y estructura del recurso; el micro consulta por paciente aunque el recurso traiga `ReferenceRDA` Composition. Luis se llevó la tarea de determinar la causa (probable request que arma el micro o el proxy `/interoperability/v1/composition/prescripcion`).
2. ⚠️ **IMPORTANTE para Andrés (lo recalcó 2026-11-06): TC 1258876** (HT 1242638, ya Certificada por el PO): tras error mandatory publica en -failed pero **sigue y consulta el Composition** (`normalize(...).thenReturn(resource)` en ProcessMedicationRequestEventUseCaseImpl). TC sigue En progreso. Pendiente: respuesta de Luis (¿bug o esperado?); si es bug, borrador con dry-run y OK de Andrés antes de crearlo; re-ejecutar cuando cambie la imagen (hoy `Beta-Estable-4f438d5`).

**✅ CAUSA ENCONTRADA 2026-11-10:** con el apikey que pasó José Daniel (env User `RDA_APIKEY_MINSALUD`) el MISMO body del micro (CC 1037600201, 07-22..09-29, lastUpdated vacío) da **200** y devuelve Composition 35761e99; con el apikey del pod (`medications_apikey`) da 400 TECH-001. → El 400 es por la **credencial/app Apigee configurada en el micro**, no por código ni body. Acción: que actualicen el secreto del micro; luego devolver 1242640/43, 1282949, 1242646 a Disponible pruebas.

**HT 1242641 (Organization):** también movida por Bolívar a Disponible pruebas el 09-nov; bloqueada por el mismo 400. TCs refinados 2026-11-11 al criterio vigente (Bundle, sin caché): 1258884 (esc1), 1258886 (esc2), 1258885 (esc3), nuevos 1324030 (esc4 campos incompletos) y 1324031 (esc5 sin Bundle). Esc 2-4 necesitan un RDA de prueba con Bundle incompleto (pedir a desarrollo). Pendiente revisar el mismo desfase "caché" en TCs de 1242640 (1258881/82/83) y 1242643 (1258890/91/92).

**2026-11-11:** Bolívar movió 1242640/1242643/1282949 de Impedimento a Disponible pruebas el 2026-11-09 14:25 COT (1242646 sigue en Impedimento), pero la re-prueba del 11-nov 14:43 (recurso de Luis, imagen igual 4f438d5) **sigue 400 TECH-001** → no hay cambio en el micro; no pasarlas a En pruebas. Evidencia `output/RDA_composition_datos_luis/20261111_144351`.

**2026-11-09 prueba directa al proxy** (apikey leído del pod `/var/secrets/medications_apikey` con autorización de Andrés; script scratchpad `probar_composition_proxy.py`, evidencia `output/RDA_composition_hipotesis/20261109_140143/`): POST `api.labsura.com/interoperability/v1/composition/prescripcion` da **400 TECH-001 con cualquier body** (igual al micro, con lastUpdated, con humanuser, estilo colección Liced con author). Sin apikey → 401 Authentication-001; fhir+json → 415 FORMAT-004 (formato de error estándar Sura/Apigee). Conclusión: NO es el body del micro; es el proxy/backend de QA → pedir traza Apigee QA. (El micro sí manda lastUpdated vacío y sin humanuser: mejora a reportar, no causa del 400.) La colección de Liced pega directo al sandbox MinSalud (sandbox.ihcecol.gov.co), requiere client_id/secret Azure AD.

Verificado en código (4f438d5): el 400 es WebInvokingException (no BusinessException) → GlobalErrorHandler + ACK; nunca llega a referenceWriter (Patient/Practitioner/Encounter) ni a dispatchGateway (desacoplado). La lógica de caché local de TC 1258881/1258890 no apareció en el código descargado: confirmar con Luis antes de ejecutarlos.

Secundarios: reasonCode 0..1 MinSalud vs obligatorio en ms; TC 1258874 logueado en INFO sin -failed. Reunión con Luis 2026-11-06: el 400 lo está investigando él; respuesta sobre TC 1258876, reasonCode y 1258874 aún pendiente de confirmar con Andrés.

Cerrar cada punto aquí (o borrar este archivo) cuando se resuelva.

Relacionado: [[normalizacion-rda-1242638]], [[foco-rda-componente-integrador]], [[ig-minsalud-medicationrequestaddressing]]

**Estado en ADO al 2026-11-12 (consulta en vivo):**
- 1242639 (Composition) y 1242645 (Acoplado) pasaron a Disponible pruebas el 09-nov (las movió el líder técnico). Ambas dependen del 400 o de 1281924, que sigue En progreso.
- 1242640 está en Impedimento; 1242643, 1282949 y 1242641 siguen en Disponible pruebas. Las cuatro están bloqueadas por el 400.
- El TC 1258876 está en **Impedimento** (no En progreso).
- Las 5 HT de Apigee siguen En pruebas, esperando la certificación del PO.
- La HU 1259473 (Plan de pruebas Sprint 2 Q4 2026) sigue en Planeado.
