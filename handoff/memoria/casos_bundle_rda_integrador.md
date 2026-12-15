---
name: casos-bundle-rda-integrador
description: "Paquete RDA para ejecutar con log kubectl (00_preparar → 01_flujo_completo → 04_casos_bundle → 03_empaquetar, + 02/e2e_organizacion y analizar_log_rda): qué HT/TC cubre cada script, datos de pacientes, dedup del Ministerio y pendientes que necesitan datos de desarrollo"
metadata:
  node_type: memory
  type: project
  originSessionId: f5b510f9-b67b-4f26-9309-99d1fd8b4729
  modified: 2026-11-26T22:05:13.222Z
---

Paquete del Componente Integrador RDA (rda-medications-ms), recibido de Andrés 2026-11-26, en la raíz del repo. Guía: `LEEME_VICENT.md` (para quien lo ejecute con acceso a GCP/kubectl). Orden: **0 → 1 → 4 → 3**; el 2 NO por ahora.

- `00_preparar.ps1` (con punto: `. .\00_preparar.ps1`): PATH, pip requests/openpyxl, gcloud, `GCP_TOKEN` solo en la ventana, credenciales GKE `gke-interoperabilidad-qa` us-east1, verifica deployment y pods. No imprime el token.
- `01_flujo_completo.py`: 1 mensaje de referencia (`recurso_luis.json`, id/versionId nuevos) → log como evidencia de HT 1242639 Composition, 1242640 Patient, 1242643 Practitioner, 1282949 Encounter, 1242646 Construir y enviar desacoplado.
- `02_organizacion_1242641.py` → envoltorio de `e2e_organizacion_rda.py` (HT 1242641): TC 1258884 exitoso, 1258886 faltan_gestor / faltan_ips_gestor (emulado). **No correr aún:** con el paciente CC 1037600201 solo acopla la EAPB, el «exitoso» daría falla por datos. Pendientes en ese script: 1258885, 1324030, 1324031. Si el flujo se corta por el 400 TECH-001 del Composition → PENDIENTE, no FALLA.
- `04_casos_bundle.py` (versión del repo, 4 casos; Andrés también compartió una de 3 casos, la del repo es la más nueva):
  - `cedula_mala` CC 9999000111 → sin Bundle, todo DECOUPLED (TC 1303660, 1337761/62, 1324031, 1258882/85, 1258892, 1303659, 1258900).
  - `sin_practitioner` TC 1258891 (HT 1242643): CC 1037594346, authoredOn 2026-01-02, IPS 0500111628 → aviso y `#CC-71391945`, el flujo sigue.
  - `ips_encontrada` TC 1258886 ej. 1: 1037600201, IPS 9100100196 (en Bundle), gestor NIT 860007336 (no) → EAPB e IPS COUPLED, gestor DECOUPLED.
  - `sin_referencias` TC 1258881, 1258890, 1303658: sin refs gubernamentales → el ms las rellena.
- `03_empaquetar.ps1`: ZIP `resultados_rda_<fecha>.zip` de `output\`.
- `analizar_log_rda.py`: resume un log exportado por messageId (observado / NO APARECE por paso y HT, slices de Organization). No decide PASA/FALLA.

Reglas aprendidas:
- Ministerio: 409 si se repite medicamento+paciente+farmacia+EAPB+fechas → `validityPeriod.end` nuevo por corrida (set `USADAS`; ya usadas 2026-09-29 y 2026-10-11). 400 err-000 si authoredOn..fin > 90 días.
- El ms deduplica por id+versionId. Si el Gobierno responde 400 por el id que garantiza SaludWeb → fuera del alcance de estas HT ([[alcance-qa-rda-sin-saludweb]]).
- Varios pods: `deployment/...` lee solo uno; si el log sale vacío, sacar el log del otro pod con el messageId.
- Línea clave Organization: `Organization references resolved: [ReferenceResolution[slice=EAPB|CARE_DELIVERY_ORGANIZATION|PHARMACY, status=COUPLED|DECOUPLED, reference=...]], bundleAvailable=`.

Pendientes que necesitan RDA preparado por desarrollo (se revisaron 41 pacientes EPS010 ene–jun 2026 sin encontrar estas formas): Bundle sin Patient/Encounter/Organizations (1258882, 1303659, 1258885); con las 3 Organizations incl. gestor con NIT (1258884, 1258886 ej. 2); campo obligatorio vacío (1258883, 1258892, 1324030); detalle no obtenido (1324031, 1337761, 1337762, 1303660); Patient con otro identificador (1337760).

Relacionado: [[foco-rda-componente-integrador]], [[pendientes-rda-abiertos]], [[pubsub-rda-medication-routing]], [[kubectl-gke-interoperabilidad-qa]]
