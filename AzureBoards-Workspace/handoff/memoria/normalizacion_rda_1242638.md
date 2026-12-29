---
name: normalizacion-rda-1242638
description: "HT 1242638 (normalización rda-medications-ms): reglas reales del código, cómo se probó, TCs 1258875/77 cerrados y hallazgo en 1258876 (sigue al enriquecimiento tras fallo mandatory)"
metadata:
  node_type: memory
  type: project
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-05T21:38:22.036Z
---

Ejecutado 2026-11-05 con `e2e_normalizacion_rda.py` (evidencia output/HT_1242638/20261105_162556).

- Código del ms: repo ADO `1102-interoperabilidad_salud_rda_medications-ms`; QA corre la imagen de develop @ 4f438d5. Reglas en `medications-domain/usecase/.../normalization/impl` (Intent, Status, Reported, Category, Profile, ProhibitedElements = optional/WARN; Category sin homologar, AuthoredOn, Identifier, GroupIdentifier, ReasonCode, MedicationCoding, DispenseRequest = mandatory/ERROR). Config `medications.normalization` en application.yaml (category 02/03/04/05).
- Logs: `Normalization warning (optional): path=…, rule=…, originalValue=…` / `Normalization error (mandatory): …`. El ms usa el payload del mensaje (no consulta el store) y deduplica por resourceId+versionId → usar id/versionId nuevos por caso.
- Resultado: 1258875 y 1258877 PASA → **Cerrado**. 1258876 → **En progreso** con hallazgo: tras el error mandatory publica en -failed pero **continúa** a extraer datos y consultar Composition (`normalize(...).thenReturn(resource)` en ProcessMedicationRequestEventUseCaseImpl). Criterio dice "sin proceder al enriquecimiento". Andrés debe analizarlo/validar con dev antes de crear bug.

Relacionado: [[pubsub-rda-medication-routing]], [[alcance-qa-rda-sin-saludweb]]
