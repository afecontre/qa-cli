---
name: documentacion-plataforma-rda
description: "Resumen del PDF 'Documentacion RDA' (plataforma RDA clínico de Sura): componentes, repos, proxies, reglas de IDs para el Gobierno; sirve de patrón y oráculo para RDA Medicamentos-Direccionamiento"
metadata:
  node_type: memory
  type: reference
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-05T17:54:21.215Z
---

PDF compartido por Andrés el 2026-11-05. Cubre el RDA **clínico** (Sura como IPS que reporta atenciones), no el direccionamiento de medicamentos (Sura como EPS), pero es la plataforma hermana y la arquitectura se repite.

Flujo: Prestación arma Bundle FHIR R4 → Proxy 1 `1102-sys-Rda-v1` (signed URL para el PDF de epicrisis + POST Bundle) → FHIR store `gcp-relevant-ws1-RDA-R4` (valida con la IG de Sura) → **notifica automáticamente** a Pub/Sub (`fhir-rda-bundle-topic` → `storefhir-to-rda-sub`) → `rda-manager-ms` (Java 21, Spring Boot WebFlux, HAPI FHIR 7.6.1) → Proxy 2 `1102-sys-GobiernoRda-v1` (token OAuth2 Microsoft por IPS vía KVM con código de habilitación, header `x-codigo-habilitacion`) → IHCE Ministerio.

Repos (dev.azure.com/SuraColombia/Gerencia_Tecnologia/_git/): `1102-interoperabilidad_salud_guia_implementacion_rda-conf` (IG, FSH/SUSHI), `1102-interoperabilidad_salud_rda_manager-ms`, `1102-relevant_healthcareapi_front_interoperabilidad-fr` (Visor RDA en PHC). Guía oficial del Gobierno: vulcano.ihcecol.gov.co/guia.

Reglas de ID hacia el Gobierno (oráculo útil para las HT de "resolver referencias" 1242640/43/41): Patient y Practitioner = `{TipoId}-{valor}` (CC-13993913); Organization = código de habilitación; demás = `{ResourceType}-{numérico derivado del UUID}`.

Proxy 2 expone `$consultar-rda-paciente`, `$consultar-rda-encuentros-clinicos`, `{compositionId}/$document`, `{resourceType}/{id}` en api.labsura.com/interoperability/v1/government/rda.

Inconsistencias del PDF: el Proxy 2 se describe como si recibiera de prestación y enrutara a Healthcare API (copia del Proxy 1); el código de habilitación sale de Organization según rda-manager pero de Location según el KVM del Proxy 2.

Relacionado: [[pubsub-rda-medication-routing]], [[e2e-fhir-direccionamiento-rda]]
