---
name: alcance-qa-rda-sin-saludweb
description: "En RDA Medicamentos, el alcance QA de Andrés excluye lo de SaludWeb (HT [Saludweb], equipo Leonardo Castilla / Rafael Huertas); no contarlas ni tocarlas"
metadata:
  node_type: memory
  type: feedback
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-05T21:11:50.952Z
---

En el área `t-regulat_crossf-iniciativa_normativa_rda_medicamentos_direccion`, las HT de **SaludWeb** no son del equipo de Andrés (ej. 1257355 tabla trazabilidad, 1242662, 1267592, 1294581, 1316969, y las descartadas 1242670/1242675). Andrés lo aclaró el 2026-11-05.

**Why:** son de otro equipo (Leonardo Castilla, Rafael Huertas); reportarlas o modificarlas mezcla responsabilidades. El 2026-11-05 se vincularon por error adjuntos + comentario en TCs 1307900/03/05 de 1257355 antes de que Andrés aclarara; se revirtió ese mismo día (vínculos y comentarios eliminados, capturas originales intactas).

**How to apply:** en reportes de sprint, daily o certificación de RDA, contar solo las HT del equipo de Andrés (las asignadas a él: Pub/Sub, ms RDA-Medication, proxies, referencias). No escribir en work items de SaludWeb salvo pedido explícito. Si una HT [Microservicio] de Leonardo/Rafael es dudosa, preguntar.

Relacionado: [[pubsub-rda-medication-routing]]
