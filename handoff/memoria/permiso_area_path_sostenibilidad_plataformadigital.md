---
name: permiso-area-path-sostenibilidad-plataformadigital
description: Andrés (afcontreras@sura.com.co) no tiene permiso de escritura en el Area Path Gerencia_Tecnologia\do-transf_digital-Sostenibilidad PlataformaDigitalSura — bloquea crear/editar work items ahí hasta que se le otorgue Contributor.
metadata: 
  node_type: memory
  type: project
  originSessionId: b5da0a24-1b73-4329-8621-de55ac45e653
  modified: 2026-09-08T19:19:25.620Z
---

Al intentar crear 2 Casos de prueba como hijos de la Historia técnica **#1251233** ("RAIZAL - BMC INCIDENTE 695628 ... microintegrador Facturación a Siifa"), la API de Azure DevOps devolvió `TF237111: PermissionDeniedException — The current user does not have permissions to save work items under the specified area path` para el Area Path `Gerencia_Tecnologia\do-transf_digital-Sostenibilidad PlataformaDigitalSura` (2026-09-08), usando la identidad correcta `afcontreras@sura.com.co` ([[identidad-ado-andres]]).

**Por qué importa**: no es un bug de script ni de PAT (el PAT autentica bien, incluso pudo leer la HT completa) — es un permiso de Contributor faltante específico de esa Area Path/equipo (Sostenibilidad PlataformaDigitalSura), que aparentemente no es el equipo habitual de Andrés (a diferencia de SIIFA, donde sí ha creado TCs antes sin problema).

**Resuelto 2026-09-08**: el usuario gestionó el permiso de Contributor en esa Area Path con el admin de ADO; con eso se creó exitosamente #1257139 y #1257140 (Casos de prueba hijos de la HT #1251233) usando el mismo contenido aprobado en el dry-run. Si aparece el mismo `TF237111` en otra HT bajo `do-transf_digital-Sostenibilidad PlataformaDigitalSura` (o cualquier Area Path nueva para Andrés), es la misma causa: falta Contributor ahí — pedirlo, no es un problema de PAT/script.

Relacionado: [[feedback-delegacion-experto]], [[identidad-ado-andres]]
