---
name: identidad-ado-andres
description: El UPN real de Andrés en Azure DevOps SuraColombia (afcontreras@sura.com.co) es distinto de su email corporativo de contratista (andres.contreras@sofka.com.co); usar el primero para System.AssignedTo y cualquier búsqueda de identidad en ADO.
metadata: 
  node_type: memory
  type: user
  originSessionId: b5da0a24-1b73-4329-8621-de55ac45e653
  modified: 2026-09-08T19:16:02.677Z
---

Andrés Felipe Contreras se identifica en este chat/correo como `andres.contreras@sofka.com.co` (Sofka, contratista), pero esa dirección **no es una identidad reconocida en el tenant de Azure DevOps `SuraColombia`** — un intento de usarla en `System.AssignedTo` falla con `WorkItemFieldInvalidException: unknown identity`.

Su UPN real en Azure DevOps es **`afcontreras@sura.com.co`**. Confirmado dos veces: (1) el propio usuario lo indicó explícitamente al fallar la asignación, (2) la cabecera `X-VSS-UserData` de las respuestas de la API REST (usando su PAT personal) trae `afcontreras@sura.com.co` como identidad del token.

**Cómo aplicar**: en `config.json` de `qa-cli`/`qa.py`, `user_email` debe ser `afcontreras@sura.com.co` (no el de Sofka) para que `System.AssignedTo` funcione al crear Casos de prueba/Bugs. Si `config.json` trae otro email (p.ej. quedó configurado para otro miembro del equipo como Hamilton Tabares Villada), hay que corregirlo antes de subir work items, o los TCs quedarán mal asignados o la creación fallará.

Relacionado: [[permiso_area_path_sostenibilidad_plataformadigital]]
