---
name: regla-oro-estados-hu-ht
description: "REGLA DE ORO (Sura/Mantu): quién pasa cada estado de HU/HT en ADO — QA solo pasa a 'En pruebas'; certificar y cerrar es del PO"
metadata:
  node_type: memory
  type: feedback
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-05T21:52:51.511Z
---

Flujo oficial de estados de HU/HT (presentación Mantu, compartida por Andrés el 2026-11-05 como **regla de oro**):

| Estado | Quién lo pasa | Condición |
|---|---|---|
| New | PO o Líder técnico | Lo crea |
| Planeado | PO o Líder técnico | Con estimación en Azure |
| En progreso | DEV que va a desarrollar | |
| Impedimento | Cualquier persona | Siempre dejando en Discussion la razón del impedimento |
| Disponible pruebas | DEV | Cuando el cambio ya está en LABO y listo para probar |
| **En pruebas** | **QA** | Cuando empieza a probar, después de que el DEV indicó que está en LABO |
| Certificado | PO | Con SOX diligenciada de pruebas de aceptación, evidencias y comentario en Discussion |
| Cerrado | PO | Después de que el cambio esté en producción |

**Why:** es el proceso formal del equipo; mover estados que no le tocan a QA rompe la trazabilidad y la responsabilidad del PO/DEV.

**How to apply:** el único movimiento de HU/HT que hace QA (Andrés) es Disponible pruebas → **En pruebas** al iniciar la ejecución. Nunca pasar una HU/HT a Certificado ni Cerrado; para eso se avisa al PO (ej. en la daily) con evidencias adjuntas y comentario en Discussion listos. No pasar a "En pruebas" algo que siga en En progreso sin que el DEV lo haya puesto en Disponible pruebas. (Los estados de los Casos de prueba sí los gestiona QA.)

Relacionado: [[workitem-historia-sin-transicion-estado]], [[gate-alm-excelencia-tecnica]]
