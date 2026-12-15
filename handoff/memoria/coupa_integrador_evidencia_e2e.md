---
name: coupa-integrador-evidencia-e2e
description: "Feature 1312395 componente integrador COUPA: evidencia E2E 2026-12-03 es con contratos de ARIBA; falta repetir con contratos COUPA EPS y ARL; 7 TC En progreso"
metadata:
  type: project
---

Feature 1312395 "Componente integrador" (migración ARIBA→COUPA del integrador SIIFA; distinta de los proxies Apigee de [[coupa-siifa-proxies-estado]]).
Andrés corrió el E2E el 2026-12-03 **con contratos creados en ARIBA (sitio de prueba), NO en COUPA** (`POST /v1/jobs/start-process?process=ariba` → 202) con CW2240223 (EPS), CW2240225 (ARL) y CW2239503 (otrosí, renovación),
y pegó 13 imágenes en el comentario del TC 1326941. Con `handoff/herramientas_sesion/organizar_evidencia_1326941.py --aplicar` se vincularon como AttachedFile
(mismos blobs, sin volver a subirlos) y se dejó un comentario HTML en: 1326941 (13), 1326935 (5), 1326938 (4), 1326929 (5), 1326923 (2), 1326950 (4), 1326952 (1). Corrección aplicada el mismo día: los comentarios dicen ARIBA y llevan el pendiente "repetir con contratos creados en COUPA, tanto para EPS como para ARL", y los adjuntos 01, 05 y 10 se renombraron a ARIBA_.
Estados: los 7 TC quedaron En progreso (el 1326941 lo reabrió Andrés). Las HT 1312654 y 1312659 pasaron a En pruebas. Ningún TC se cierra hasta tener la corrida con COUPA.
Lección: en ADO no se puede editar el nombre de un adjunto (replace da TF401349). Hay que quitar la relación (con op test sobre la url) y volver a vincular el mismo blob, de a uno y releyendo el work item cada vez.

Observaciones que analiza Andrés (no se publicaron en ADO):
- CW2240225: el área solicitante es 10-9-1 ARL Salud en ARIBA y 10-9-2 ARL Operaciones en OHI.
- CW2239503: en ARIBA la terminación es 31/03/2028, pero en SIIFA solo está el otrosí 13589 (07-ago, fin 2028-02-27), aunque el log dice "finalizado exitosamente". Además, en ARIBA el contrato es ARL y en SIIFA el contratante es EPS SURA. Por eso no se asignó al TC 1326932.
- Línea ERROR de ResolveRegimenUseCase (20:52:52.291Z) sin revisar.
- SIIFA responde 400 al pasar a 'En verificación contratista' si el contrato no tiene servicio, procedimiento o medicamento (regla nueva de SIIFA, según el análisis de Andrés).

**Why:** el gate solo cuenta adjuntos formales; las capturas pegadas en un comentario no cuentan.
**How to apply:** al retomar, preguntar si ya hay contratos creados en COUPA (EPS y ARL) para repetir el E2E y cerrar los TC, y qué decide Andrés sobre las observaciones.
