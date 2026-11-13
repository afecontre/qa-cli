---
name: e2e-fhir-direccionamiento-rda
description: "Cómo ejecutar los TCs de HT 1242635 (MedicationRequestAddressing) contra el FHIR Store QA de GCP, token gcloud local, y hallazgos de la corrida 2026-10-29"
metadata:
  node_type: memory
  type: project
  originSessionId: f97f023d-8af4-492a-9407-461d96a73121
  modified: 2026-10-29T19:54:47.914Z
---

HT 1242635 (RDA medicamentos, Feature 1242538) se prueba con `e2e_fhir_direccionamiento.py` (raíz del repo). gcloud quedó instalado local (2026-10-29) en `%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd`, logueado como afcontreras@sura.com.co, proyecto gcp-relevant-ws1-interoper-qa. Token: `$env:GCP_TOKEN = (& <gcloud.cmd> auth print-access-token)` — ya no hay que pedírselo a Andrés.

El payload válido se clona de un recurso real del store (`--plantilla c13496a6-6a37-43f3-9569-39c276801cdb`), no se arma a mano: el perfil oficial (vulcano) exige requester=EAPB, supportingInformation PrescriberPractitioner/CareDeliveryOrganization, groupIdentifier, validityPeriod solo end ≤48h, performer con NIT DIAN.

Corrida 2026-10-29 (output/HT_1242635/20261029_142627):
- `$enviar-direccionamiento` → 404 en el store; se usa POST /MedicationRequest. Válido → 201 (criterio dice 200).
- Errores de parser → 400 con diagnostics claros; errores de perfil → 412 con diagnostics que solo dicen "in <URL perfil>" (sin descripción); sin authoredOn el error apunta a `MedicationRequest` raíz, no al campo.
- statusReason con código fuera del ValueSet (ND99) se acepta con 201 → binding required no se valida. Recurso basura creado: c7164c54-fe97-45d3-bc4c-944756f853b8.

Registrado en ADO 2026-10-29: Evidencia_TC_<id>.xlsx + comentario en TCs 1258866/67/68 (PASA con desviación de código), Bug #1312184 (ND99, asignado cmorenop@sura.com, APM 1102) hijo de TC 1258868 — ELIMINADO 2026-11-03 por andrboza (está en la papelera de ADO, motivo desconocido; el comentario del TC 1258868 aún lo menciona), comentario resumen en HT. Pendiente: validar con el equipo 201/412 y endpoint $enviar-direccionamiento.

**Why:** Andrés valida desviaciones de código HTTP con el equipo antes de marcar fallas. **How to apply:** no actualizar ADO ni crear bugs sin su OK; ver [[feedback-evidencia-bd-visual]].
