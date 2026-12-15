---
name: qa-analisis-sprint
description: Analiza el alcance QA de un sprint (RDA o SIIFA) desde Azure DevOps. Prioriza cada HT por riesgo, detecta brechas (sin criterio, sin TC, menos TC que escenarios, TC sin Gherkin) y sugiere la acción QA. Solo lectura. Usar al iniciar o planear un sprint, o cuando Andrés pregunte "qué probamos primero", "qué falta diseñar" o "cómo viene el sprint".
---

# Análisis QA del sprint (qa-analisis + qa-plan)

Equivale a `qa-analisis` + `qa-plan` del qa-framework, adaptado a este ADO.

## 1. Generar el análisis (solo lectura)

```powershell
$env:AZURE_DEVOPS_PAT=[Environment]::GetEnvironmentVariable('AZURE_DEVOPS_PAT','User')
py analisis_sprint.py --frente rda --mias                 # sprint vigente
py analisis_sprint.py --frente siifa --mias --siguiente   # el sprint que viene (planeación)
# --incluir 1242640,1242641,1242643   HT que Andrés prueba aunque sus TC no estén a su nombre
```

Salida en `output/analisis_sprint/<sprint>_<frente>_<ts>/`: `analisis.xlsx` (hojas Priorización y Reglas de puntaje), `datos.json` y `analisis.md`.

## 2. Cómo se calcula (para explicarlo si preguntan)

- El puntaje sale de reglas explícitas definidas en `PESOS`, dentro del script. Se suman puntos por: sin criterio de aceptación, sin TC, menos TC que "Escenario N" del criterio, TC sin Gherkin, integración externa (Apigee, SAP, COUPA, Ministerio, Rabbit, Pub/Sub…), esfuerzo, regulatorio, y por estar en Disponible pruebas o en Impedimento.
- Alta ≥ 8, Media ≥ 5. Las HT Certificadas o Cerradas quedan como "Cerrada" y no se priorizan.
- Las integraciones se detectan por palabras en el título o la descripción. Es una heurística: si una no aplica, decirlo y no defender el puntaje.

## 3. Completar con criterio QA

- Cruzar con `handoff/CONTEXTO_MAESTRO.md` §2.5 y con la memoria: bloqueos conocidos, acuerdos con desarrollo (por ejemplo, los 5xx no se replican en QA, por eso un escenario puede no tener TC a propósito) y datos de prueba disponibles.
- Llenar "Notas de QA" en `analisis.md` con los riesgos de negocio y las dependencias que ADO no muestra.
- Si no hay Plan de pruebas en el sprint, recordar que es **obligatorio** (`scripts/plan_pruebas/`). Crearlo es una escritura: dry-run y "aplica".

## 4. Siguiente paso según la acción sugerida

| Acción | Herramienta |
|---|---|
| Pedir criterio al PO | Mensaje o daily (no se escribe en ADO sin "aplica") |
| Diseñar TC / Refinar TC | skill `refinar-casos-gherkin` o `qa-cli.py` (dry-run) |
| Pasar a En pruebas y ejecutar | skill `ejecutar-ht-con-evidencia` (QA solo pasa Disponible pruebas → En pruebas) |
| Avisar al PO | skill `daily-qa` o `qa-cierre-sprint` |

Se nombra siempre **ID + nombre**. No se incluyen nombres de desarrolladores.
