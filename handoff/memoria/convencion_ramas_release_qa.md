---
name: convencion-ramas-release-qa
description: Formato de las ramas release de QA en los repos SIIFA/RDA (release/<sprint>-<Q>-QA<tema><ID HT>), deducido de las ramas reales en ADO
metadata:
  type: reference
---

No está documentado en ningún archivo. Se dedujo el 2026-12-14 a partir de las ramas reales de ADO (repos 1270-siifa_microintegrador*, 1270-siifa_microintegrador_pagos-ms, 1102-interoperabilidad_salud_rda_manager-ms).

Formato dominante: `release/<sprint>-<Q>-QA<tema><ID HT>`
- `release/3-4-QAfacturaSiifa1312392` = Sprint 3 Q4 2026, HT 1312392 (último commit 2026-12-04)
- `release/5-3-QApagosSiifa1236962` = Sprint 5 Q3, HT 1236962
- `release/1-3-QAfacturaSiifa1208499`, `release/5-2-QAPagosSiifa-1270427`

Variantes que aparecen pero son minoría: guion antes del ID, `Q` delante (`Q5-3-...`), prefijo `ARL-`, `qa` en minúscula. El orden sprint-trimestre cuadra con las fechas en casi todos los casos; hay excepciones (por ejemplo `7-1-QAarl-variable`). Confirmar con el equipo de desarrollo si hay duda. Relacionado: [[gate-pruebas-en-pipeline-ohi-definicion]]
