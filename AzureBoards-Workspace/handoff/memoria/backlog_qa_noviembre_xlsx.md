---
name: backlog-qa-noviembre-xlsx
description: "Backlog QA Noviembre 2026.xlsx" de Andrés — editar EN el original con Excel COM (tiene checkboxes nativos), mejorar columnas existentes, no crear hojas/archivos nuevos
metadata:
  type: feedback
---

Andrés rechazó un tablero nuevo (hojas Resumen/Detalle/Proyección y copia aparte): quiere que se mejore **su archivo original usando lo que ya existe**, sin rehacer nada.

**Why:** "utilizando lo que existe y mejorando, no hacer de nuevo nada" (2026-10-20).
**How to apply:**
- Hojas: SIIFA, RDA y ARL (B..M: ID Feature, WIT, ID HU/HT, Estado H, Estimación I, Nombre J, **K = TÍTULOS de los TCs** (uno por fila del bloque; si hay más TCs que filas se reparten parejo entre las filas, con salto de línea — NO la cantidad, Andrés lo corrigió 2026-10-21), **L = checkbox nativo** por fila (marcado si los TCs de esa fila están Cerrados), **M = nota** ("Probado", "x/y cerrados · z en impedimento", "Se puede probar")), totales fila 68 / 61 (K = SUM). Plan - SIIFA / Plan - RDA y ARL = calendario con celdas coloreadas por día; no tocar.
- L usa checkboxes nativos (xl/featurePropertyBag): **openpyxl los destruye al guardar** → escribir solo vía Excel COM (PowerShell), respaldo previo en scratchpad.
- Estados H desactualizados se refrescan desde ADO y se resaltan con relleno amarillo claro.
Relacionado: [[feedback-evidencia-bd-visual]]
