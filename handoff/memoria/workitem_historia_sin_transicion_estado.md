---
name: workitem-historia-sin-transicion-estado
description: "El tipo de work item \"Historia\" en el proceso de Gerencia_Tecnologia (Azure DevOps SuraColombia) no tiene ninguna transición de estado usable — no intentar cerrarlo vía API."
metadata: 
  node_type: memory
  type: project
  originSessionId: 823d4de5-1031-4d4b-84b3-93d09270486a
  modified: 2026-10-21T16:48:05.536Z
---

Verificado en agosto 2026: en el proyecto `Gerencia_Tecnologia` de la organización `SuraColombia`, el tipo de work item **"Historia"** tiene 0 ítems en todo el proyecto con `System.State` distinto de `New` (consulta WIQL exhaustiva). El endpoint `/_apis/wit/workitemtypes/Historia/states` sí lista estados como "Cerrado", "Certificado", etc., pero cualquier PATCH que intente moverlos falla con `RuleValidationException` / `invalidListValue` sobre `System.State`, incluso probando cada estado de la lista oficial uno por uno. Además, cerrar exige un campo custom requerido `Custom.2d56f0ee-ac95-4e05-893f-1b44cea1352d` ("Estado Resolución") cuyos valores permitidos no están expuestos por ninguna API REST probada (field metadata, workitemtypes/fields, ni el documento completo del tipo).

Conclusión práctica: **no intentar cerrar una Historia vía API en este proceso.** Si se necesita marcar una Historia como obsoleta/duplicada, usar en su lugar: prefijo `[DUPLICADO]` en el título + tag `duplicado` + comentario (`System.History`) explicando por qué. Esto SÍ funciona sin bloqueos. Feature, Épica, Riesgo y Bug en este mismo proceso sí transicionan a "Cerrado" sin problema — el bloqueo es específico del tipo "Historia".

**Reconfirmado 2026-10-21 con el plan #1286292 (en "En pruebas"):** PATCH a "Certificado" y directo a "Cerrado" + Estado Resolución="Implementado" → 400 "not in the list of supported values". El camino real que siguieron los planes cerrados (1231276, 1232927) en la UI fue `Disponible pruebas → En pruebas → Certificado → Cerrado [Estado Resolución: Implementado]` — hacerlo a mano en ADO (posible regla por rol para Certificado).

Relacionado: [[taxonomia-siifa-duplicidad]]
