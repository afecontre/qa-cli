---
name: refinar-casos-gherkin
description: Compara el criterio de aceptación vigente de una HT con el Gherkin de sus casos de prueba en ADO, y refina o crea TCs para cubrir todos los escenarios. Usar cuando los TC estén desactualizados o falten escenarios.
---

# Refinar casos de prueba a Gherkin

1. Trae de ADO:
   - `System.Description` y `Microsoft.VSTS.Common.AcceptanceCriteria` de la HT;
   - `System.Title` y `System.Description` de cada TC hijo (relación `Hierarchy-Forward`, tipo "Caso de prueba").
2. Arma una tabla escenario del criterio → TC que lo cubre. Marca:
   - los TC con un diseño viejo (por ejemplo, "caché local" cuando el criterio actual habla del "Bundle");
   - los escenarios sin TC.
3. Reescribe en Gherkin 100% en español, incluidas las palabras clave (`Característica`, `Escenario`/`Esquema del escenario`, `Dado`/`Y`/`Cuando`/`Entonces`, `Ejemplos`). Regla vigente desde 2026-12-10 para todo TC nuevo o refinado:
   - datos de prueba reales del contexto (paciente CC 1037600201, EPS010, REPS 0500104259, NIT 860007336 en RDA);
   - verificaciones observables (HTTP, recurso en el store, líneas de log, estado);
   - sin inventar reglas que no estén en el criterio.
4. Script con dry-run (plantilla: `handoff/herramientas_sesion/refinar_tcs_1242641.py`):
   - TC existentes: `replace` de `System.Title` y `System.Description` (HTML con `<div>` por línea) + nota en `System.History`;
   - TC nuevos: `POST workitems/$Caso%20de%20prueba` con AreaPath/Iteration del TC de referencia, AssignedTo,
     `Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390`="Manual", `Custom.Fase`="Construcción",
     `Custom.Niveldeprueba`, `Custom.Prioridaddecaso` y la relación `Hierarchy-Reverse` a la HT.
5. Muestra el dry-run (título actual → nuevo y un Gherkin completo de ejemplo), espera "aplica" y verifica en ADO.
6. Avisa qué escenarios necesitan datos especiales que solo puede dar desarrollo.
