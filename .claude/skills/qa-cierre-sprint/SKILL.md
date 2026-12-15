---
name: qa-cierre-sprint
description: Genera el reporte de ejecución y el informe de resultados QA de un sprint (RDA o SIIFA) desde Azure DevOps, con métricas, HT listas para el PO, riesgos y conclusión. Solo lectura. Usar cuando Andrés pida "cierre de sprint", "informe de resultados", "cómo cerramos el sprint", "reporte para el PO" o similar.
---

# Cierre de sprint QA (reporte de ejecución + informe de resultados)

Equivale a `qa-reporte-ejecucion` + `qa-informe-resultados` del qa-framework, adaptado a este ADO.

## 1. Generar el reporte (solo lectura, no requiere "aplica")

```powershell
$env:AZURE_DEVOPS_PAT=[Environment]::GetEnvironmentVariable('AZURE_DEVOPS_PAT','User')
py informe_cierre_sprint.py --frente rda --mias          # o --frente siifa
# --sprint "Sprint 3 Q4 2026"  (por defecto, el sprint vigente)
# --incluir 1242640,1242641    (HT que Andrés prueba aunque sus TC no estén asignados a él)
# --excluir 123                (HT a sacar del informe)
```

- Sin `--mias` sale todo el sprint del área, del equipo completo. Para el informe de Andrés, usar `--mias` y revisar la sección "Fuera del informe".
- En RDA se excluyen automáticamente las HT de SaludWeb (por el título) y las descartadas. Si alguna es dudosa, **preguntar** antes de incluirla o excluirla.
- Salida en `output/cierre_sprint/<sprint>_<frente>_<ts>/`: `informe_cierre.xlsx` (con colores), `datos.json` e `informe.md`.

## 2. Leer los hechos, sin inventar resultados

- En este proceso **no existe un campo Passed/Failed**. Un TC "Cerrado" no significa "aprobado". Si hay que hablar de fallidos, salen de la memoria o la evidencia (por ejemplo `handoff/memoria/coupa_siifa_proxies_estado.md`), nunca de suposiciones.
- Cruzar los riesgos con `handoff/CONTEXTO_MAESTRO.md` §2.5 y la memoria. Por ejemplo, un TC en Impedimento puede estar esperando a desarrollo: decirlo así, sin afirmar la causa.
- "HT Certificado con TC sin cerrar" y "TC cerrado sin adjunto" son hechos de ADO. Se reportan como pendientes, no como fallas de nadie.

## 3. Redactar la conclusión QA en `informe.md`

Reemplazar el placeholder con:
- **Resultado del sprint**: avance, cobertura de evidencia y HT listas para el PO, con **ID + nombre completo**.
- **Riesgos abiertos**: qué falta, quién lo destraba (equipo de desarrollo, PO o QA) y qué se espera.
- **Recomendación**: qué certifica el PO, qué pasa al siguiente sprint y qué falta para cumplir la regla de plan de pruebas por sprint.

Reglas de redacción: sin nombres de desarrolladores ("el equipo de desarrollo"), sin causas no verificadas y sin exponer fallos que Andrés no haya analizado. QA no certifica: las HT "Lista para PO" se **avisan** al PO.

## 4. Entregar

- Mostrarle a Andrés el resumen en el chat y las rutas del Excel y del `.md`.
- Si quiere publicarlo en ADO (por ejemplo, adjuntarlo al work item "Plan de pruebas" del sprint): primero pasar el informe por el agente `revisor-evidencia-ado`, luego hacer el **dry-run** y esperar su **"aplica"**. Después de escribir, verificar consultando ADO. Este script nunca escribe en ADO.
