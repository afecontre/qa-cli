# Prompts para usar este toolkit con IA (Claude / GitHub Copilot)

Este toolkit se puede operar con dos asistentes de IA distintos, con roles distintos:

- **Claude (Claude Code)**: puede leer este repo, ejecutar `qa_core.py`/scripts, llamar la API de
  Azure DevOps, generar los Test Cases, verificarlos y subirlos — de punta a punta, con tu
  confirmación antes de cada escritura masiva a ADO.
- **GitHub Copilot Chat**: hoy solo se usa para UN paso puntual — redactar el Gherkin de una
  HU/HT a partir de `.github/copilot-instructions.md`. No ejecuta nada ni toca ADO; el resto
  (parsear, subir, verificar) lo hace `qa-cli.py` en Python.

No son intercambiables: si quieres el flujo completo automatizado (incluyendo lotes grandes,
como "todas las HU/HT de este Proyecto/Feature"), usa Claude. Si solo quieres redactar el
Gherkin de una HU/HT puntual dentro de VS Code sin salir del editor, Copilot Chat + `py qa.py
crear <ID>` alcanza.

---

## 1. Prompt maestro para Claude (Claude Code)

Pégalo al abrir una sesión de Claude Code en este repo (`C:\Sura\AzureBoards-Workspace` o donde
lo hayas clonado):

```
Vas a operar el toolkit QA-CLI de este repo (automatiza Test Cases en Azure DevOps para
iniciativas de Gerencia Tecnología / Sura). Antes de hacer nada:

1. Lee README.md completo para entender los comandos disponibles (py qa.py crear/auditar/
   ejecutar/bug/smoke/buscar/catalogar).
2. Corre `py qa.py verificar`. Si el PAT está vencido o falta config.json/set_env.ps1, dime
   exactamente qué renovar o completar — no generes credenciales tú mismo, espera a que te
   las dé.
3. Pregúntame el alcance de lo que necesito: una HU/HT puntual (dame el ID), o todas las
   HU/HT bajo un Proyecto/Épica/Feature padre (dame esa URL o ID).

Si el alcance es un lote grande (más de ~10 items):
4. Usa qa_core.Config/ADO para consultar cada work item REAL vía la API (no inventes ningún
   dato). Revisa que cada uno tenga System.Description y Microsoft.VSTS.Common.
   AcceptanceCriteria no vacíos. Si alguno está vacío o es demasiado escueto, dímelo explícito
   y pregúntame si lo excluyo, lo incluyo igual con contenido genérico marcado como tal, o
   espero a que se complete.
5. Genera los Test Cases en Gherkin basados ESTRICTA Y ÚNICAMENTE en la Description/Criterios
   de Aceptación reales de cada item, siguiendo el formato de .github/copilot-instructions.md:
   - Máximo 4 TCs por Historia (HU), máximo 3 por Historia técnica (HT)
   - Title en español descriptivo (nunca "TC_001")
   - Feature/Scenario/Given-When-Then: keywords en inglés, contenido en español, Given usa "que"
   - Campos custom: Tipo de ejecución, Fase, Nivel de prueba, Prioridad de caso
   - Cada criterio de aceptación cubierto por al menos 1 TC dentro del límite
6. Escribe TODO en un archivo dry-run (markdown) para que yo lo revise. NO subas nada a ADO
   todavía.
7. Muéstrame un resumen (cuántos items, cuántos TCs, cualquier item con insumo pobre o
   dudoso) y espera mi confirmación explícita antes de subir.
8. Solo tras confirmar, crea los Test Cases en ADO como hijos (Hierarchy) de su HU/HT,
   asignados al usuario de config.json, con los campos custom correctos. Verifica después
   contra la API real que quedaron bien (cantidad correcta, asignación correcta, sin errores).

Si te pido dejar documentado "el plan de pruebas" del sprint:
9. Busca el Feature "Plan de pruebas" de la iniciativa. Si ya tiene una Historia hija de un
   sprint anterior, tómala como plantilla real (no inventes la estructura). Crea una Historia
   "Plan de pruebas <identificador del sprint> <iniciativa>" con:
   - ALCANCE: qué HU/HT entraron y objetivo real del sprint (diseño vs. ejecución de TCs)
   - ESTRATEGIA: tabla con los valores REALES de Nivel de prueba / Tipo de ejecución de los
     TCs recién creados (cuéntalos vía API, no los asumas)
   - Related hacia cada HU/HT en alcance (nunca hacia los Test Cases individuales — ese
     patrón se probó y se descartó en SIIFA)
   - Campos obligatorios del tipo Historia en este proceso ADO (Tipo de Historia, ID APM,
     Criterios de Aceptación, etc.) — cópialos de un ejemplo real existente, pregúntame si
     hay ambigüedad (ej. si el alcance mezcla varios APM distintos).

Regla general en todo momento: si un dato no está en ADO o en lo que yo te doy, pregúntame
antes de fabricarlo. Prefiero un TC más simple pero real, a uno detallado pero inventado.
```

---

## 2. Prompt para GitHub Copilot Chat

Este es exactamente el prompt que `py qa.py crear <ID>` genera y copia solo al portapapeles
cuando lo corres de forma interactiva (ver `qa-cli.py`, función `procesar_hu`). Te sirve para:
- Pegarlo tú mismo en Copilot Chat si prefieres no usar el flujo automático.
- Reutilizarlo en otro repo/proyecto que quiera el mismo estándar de Gherkin de Sura.

```
Lee .github/copilot-instructions.md y genera los Test Cases para la siguiente [Historia | Historia técnica].

REGLA CRITICA: MAXIMO [4 TCs si es Historia / 3 TCs si es Historia técnica].

Sigue ESTRICTAMENTE el formato Sura:
- Title en ESPAÑOL descriptivo
- Description con Feature + Scenario + Steps en Gherkin (keywords ingles, contenido español)
- Campos custom: Tipo ejecucion=Manual, Fase=Construcción, Nivel prueba=Integración/E2E/otro

IMPORTANTE: Al terminar, GUARDA TODOS los TCs en un archivo nuevo llamado "TCs_HU_<ID>.md" en el workspace.

[HISTORIA / HISTORIA TÉCNICA] A PROCESAR:
=================
[Pega aquí: Título, Descripción y Criterios de Aceptación REALES del work item — cópialos
tal cual de Azure DevOps, no los resumas ni completes de memoria]
```

Después de que Copilot genere el `.md`, revísalo tú (o pídele a Claude que lo revise) antes
de subir los TCs a ADO — Copilot Chat en este repo nunca toca ADO directamente, solo redacta.

---

## 3. Prompt para crear o completar el "Plan de pruebas" de un sprint

Úsalo cuando quieras dejar documentado qué se probó en un sprint de SIIFA, así sea poquito.
Explicado simple, paso a paso, para que Claude lo pueda ejecutar solo sin adivinar nada:

```
Necesito el Plan de pruebas del sprint [NOMBRE DEL SPRINT, ej: "Sprint 5 Q3 2026"] de SIIFA.

Hazlo así, paso por paso, sin saltarte ninguno:

1. Busca en Azure DevOps todos los Casos de prueba que quedaron "Cerrado" en ese sprint,
   dentro del área de SIIFA (Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA).
2. De cada Caso de prueba cerrado, mira cuál es su Historia o Historia técnica "papá" (el
   work item del que cuelga), y de esa Historia mira cuál es su Feature "abuelo" (el módulo
   al que pertenece).
3. Ve a la Feature que se llama "Plan de pruebas" (ID 1235251) y revisa si YA existe un plan
   para ese módulo (busca cuál de sus hijos ya tiene un link "Related" hacia esas Historias).
   - Si YA existe pero le faltan Historias por enlazar: agrégaselas (no crees uno nuevo,
     eso duplicaría el trabajo).
   - Si NO existe ninguno para ese módulo: crea uno nuevo, copiando el formato exacto de
     cualquiera de los planes que ya existen (mismas secciones: ALCANCE, ESTRATEGIA, SET DE
     DATOS). Llena la tabla de ESTRATEGIA con los datos REALES de los Casos de prueba (nunca
     inventes si fueron manuales o automáticos, o si eran de Integración o E2E — sácalo de
     los campos reales de Azure DevOps).
4. SIEMPRE crea o completa el plan, aunque sea un solo Caso de prueba cerrado. No es válido
   decir "esto ya se auditó antes, no hace falta" — siempre se necesita el plan del sprint.
5. Muéstrame primero un resumen de lo que vas a crear/agregar antes de escribir en Azure
   DevOps, para que yo lo revise.
```

## 4. Prompt para generar datos de prueba en MongoDB (para probar reportes)

Úsalo cuando necesites datos falsos pero realistas para probar un reporte que lee de Mongo
(por ejemplo el de facturas duplicadas ARL/Póliza). Explicado simple:

```
Necesito datos de prueba para el reporte [NOMBRE DEL REPORTE] que lee de la colección
[NOMBRE DE LA COLECCIÓN, ej: "soportes_p8" en "procesadorRipsDB"].

Hazlo así:

1. Usa siempre el NIT de pruebas real que te voy a dar (no inventes un NIT nuevo cada vez).
2. Antes de armar los datos, pregúntame o revisa con datos reales cuáles son las reglas del
   reporte (por ejemplo: ¿solo cuenta la última semana? ¿cuenta desde hoy hacia atrás, o es
   una semana de calendario fija de lunes a domingo? ¿qué campo exacto marca que un dato
   "cuenta" para el reporte?). No asumas la regla, confírmala con un ejemplo real primero.
3. Copia el formato exacto (los mismos nombres de campo) de un documento real que ya exista
   en la colección — no inventes nombres de campo nuevos.
4. Crea un documento (o un par de documentos) por cada escenario que quieras probar:
   el caso que SÍ debe salir en el reporte, y el caso que NO debe salir (para probar que el
   reporte filtra bien y no muestra cosas de más).
5. Dame el comando final de MongoDB listo para copiar y pegar en el "Mongo Shell" (el botón
   que dice "Open MongoDB shell" arriba a la derecha en el explorador de datos de Azure) —
   nunca en la caja de búsqueda de la pestaña "Documents", esa caja no sirve para insertar
   datos, solo para buscar.
6. Después de que yo corra el reporte con esos datos, ayúdame a leer el resultado y decirme
   si confirma o no la regla que probamos.
```

---

## Notas para quien reutilice esto en otro equipo/proyecto

- El estándar de Gherkin (formato, límites de TCs, campos custom) vive en
  `.github/copilot-instructions.md` — ajústalo ahí si tu equipo usa otra convención, y ambos
  prompts de arriba lo seguirán automáticamente.
- `config.json` y `set_env.ps1` son por persona (gitignored) — cada quien pone su propio
  usuario/PAT, el toolkit no depende del Area Path ni de la iniciativa específica.
- El paso de "dry-run antes de subir" no es opcional ni negociable en estos prompts: Sura
  exige evidencia auditable, y confirmar antes de escribir es lo que hace que ese registro
  sea confiable.
