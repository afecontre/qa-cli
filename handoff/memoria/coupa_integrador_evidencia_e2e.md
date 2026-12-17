---
name: coupa-integrador-evidencia-e2e
description: "Feature 1312395 integrador COUPA: E2E 03-dic con ARIBA; E2E 17-dic con COUPA (458 EPS, 461 ARL) cargado; 1326950/41/35 Cerrados; 1326938/29 En progreso"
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

**Corrida con COUPA 2026-12-17** (comentario 24394535 del TC 1326941, `process=procurement`): EPS SIIFA-COUPA-5 N.º 458 (SIIFA 338144) y ARL SIIFA-COUPA-ARL-2 N.º 461 (SIIFA 338145).
Se cargó con `handoff/herramientas_sesion/organizar_evidencia_coupa_1217.py`: adjuntos COUPA_xx en 1326941, 1326935, 1326950, 1326938 y 1326929.
- **1326950 Cerrado**, y el mismo día también **1326941 y 1326935 Cerrados** con el OK de Andrés. 1326938 y 1326929 siguen En progreso. Las HT 1312655, 1312656 y 1312658 pasaron a En pruebas.
- Las capturas de Postman traían el x-apikey de LAB en claro. Se reemplazaron en el comentario por versiones tapadas, pero el blob original sigue accesible por su URL: hay que rotar la llave.
- La captura 04 del comentario es el log del contrato 439, no del 458. Quedó marcada con una nota.

Observaciones que no se publicaron (Andrés aprobó cerrar sin tratarlas como bloqueo; el área sigue abierta en 1326929):
- el 461 se ve en "Borrador" en COUPA;
- en OHI, el 461 y el 441 (ARL) tienen el área "10-1, Salud", cuando con ARIBA era 10-9-x;
- el 461 tiene la divisa en USD.

Regla del flujo (según Andrés, 2026-12-17): si un contrato EPS no está en Convenios, o uno ARL no está en OHI, no llega a SIIFA. Por eso el 458 aparece en Convenios (15:54:38) antes de la llamada que lo lleva a SIIFA (15:56:08), y eso es lo esperado.

**Why:** el gate solo cuenta adjuntos formales; las capturas pegadas en un comentario no cuentan.
**How to apply:** al retomar, preguntar si ya hay contratos creados en COUPA (EPS y ARL) para repetir el E2E y cerrar los TC, y qué decide Andrés sobre las observaciones.
