---
name: ciclo-sprint-qa-framework
description: "Skills de ciclo de sprint inspiradas en qa-framework (Keber Flores): inventario, análisis, cierre e investigador; todo solo lectura; ojo con --mias e --incluir"
metadata:
  type: project
  modified: 2026-12-02
---

El 2026-12-02 Andrés pidió implementar en el repo lo que faltaba del qa-framework (imagen de Keber Flores). Así quedó cada pieza:
- `qa-inventario-modulo` → `inventario_modulo.py`: Postman y OpenAPI cruzados con la cobertura del repo. Sin red.
- `qa-analisis-sprint` → `analisis_sprint.py`: riesgo y prioridad por HT, con reglas en `PESOS`.
- `qa-cierre-sprint` → `informe_cierre_sprint.py`: reporte de ejecución e informe de resultados.
- Agente `qa-investigador`: aísla fallos y devuelve evidencia.
- No se implementaron Playwright UI ni k6: lo nuestro es API.

Hechos no obvios:
- En este ADO **no hay un campo Passed/Failed** en los TC. Los informes solo usan estado, adjunto (AttachedFile) y bugs vinculados.
- En RDA, `--mias` deja por fuera 1242640, 1242641 y 1242643 (Patient, Organization, Practitioner), porque sus TC no están a nombre de Andrés. Hay que pasar `--incluir 1242640,1242641,1242643`.
- El filtro de SaludWeb excluye por título. La HT 1309756 "envío de respuesta a SaludWeb" quedó por fuera y está pendiente de que Andrés confirme si es suya.
- "Regulatorio = Si" está en casi todas las HT, por eso pesa poco en el puntaje.

**Why:** que el ciclo inicio→cierre de sprint sea repetible sin armar a mano los informes para el PO.
**How to apply:** al iniciar un sprint, usar qa-analisis-sprint. Al cerrarlo, qa-cierre-sprint, y la conclusión la redacta QA sin inventar causas.
Publicar algo en ADO sigue requiriendo el revisor-evidencia-ado, el dry-run y el "aplica". Ver [[regla-oro-estados-hu-ht]] y [[regla-plan-pruebas-obligatorio-por-sprint]].
