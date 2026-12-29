---
name: ig-minsalud-medicationrequestaddressing
description: "Oráculo oficial del perfil MedicationRequestAddressing (MinSalud IG RDA v1.0.3): JSON oficial y FSH de Sura guardados localmente; 0..0, fijos, invariantes y diferencias reasonCode Sura/ms vs Ministerio"
metadata:
  node_type: memory
  type: reference
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-05T22:34:45.879Z
---

Fuente compartida por Andrés el 2026-11-05: https://vulcano.ihcecol.gov.co/StructureDefinition-MedicationRequestAddressing-mappings. La página de mappings solo trae mapeos FHIR genéricos (RIM, HL7 v2…), no MIPRES/RIPS; el valor está en el perfil.

**Copias locales (output/ está en .gitignore):**
- `output/referencias_ig/MinSalud_MedicationRequestAddressing_1.0.3.json`: StructureDefinition oficial, descargable directo de `https://vulcano.ihcecol.gov.co/StructureDefinition-MedicationRequestAddressing.json` (package.tgz del sitio NO existe, devuelve HTML).
- `output/referencias_ig/Sura_MedicationRequestAddressingRDA.fsh`: espejo de Sura, repo `1102-interoperabilidad_salud_guia_implementacion_rda-conf` rama **develop**, `sura-rda/input/fsh/Profiles/`.

**Reglas oficiales (del JSON):** canonical `https://fhir.minsalud.gov.co/rda/StructureDefinition/MedicationRequestAddressing`. Los elementos 0..0 son contained, priority, recorder, instantiatesCanonical, instantiatesUri, courseOfTherapyType, insurance e identifier.use/type/period/assigner, y coinciden exactamente con ProhibitedElementsNormalizer + IdentifierNormalizer del ms. intent fijo order; category system ColombianHealthTechnologyCategory; supportingInformation 2..* con slices de id fijo ReferenceRDA/PrescriberPractitioner (RETHUS)/CareDeliveryOrganization (REPS)/CareDeliveryLocation (REPS); requester EAPBS; subject RNEC, use official, id "NationalPersonIdentifier-0"; basedOn 1..1; groupIdentifier 1..1. Invariantes de authoredOn: `$this <= now()` y `$this.toDate() >= today() - 1 year`.

**Diferencia detectada:** el Ministerio define `reasonCode 0..1`, pero el FSH de Sura lo pone en 1..1 y el ms (ReasonCodeNormalizer) lo trata como **mandatory** → un direccionamiento sin reasonCode, válido para el Ministerio, iría a -failed. Pendiente que Andrés lo valide con el equipo.

Relacionado: [[normalizacion-rda-1242638]], [[documentacion-plataforma-rda]], [[e2e-fhir-direccionamiento-rda]]
