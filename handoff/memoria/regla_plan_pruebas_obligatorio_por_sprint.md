---
name: regla-plan-pruebas-obligatorio-por-sprint
description: "El usuario exige explícitamente un Plan de pruebas por cada sprint donde se haya probado algo en SIIFA, sin importar qué tan mínimo sea — no es opcional ni depende de si el trabajo ya fue auditado antes."
metadata: 
  node_type: memory
  type: feedback
  originSessionId: ab13d27f-504f-40ab-92c9-c393e7383624
  modified: 2026-09-25T13:16:00.791Z
---

El usuario (QA/Quality Engineering Lead de SIIFA) aclaró explícitamente (2026-09-17) que **siempre** necesita crear un Plan de pruebas documentando lo que se probó en cada sprint, **por muy mínimo que sea** el alcance probado.

**Por qué**: es un requisito de auditoría/cumplimiento de Sura (relacionado con el gate `Validar PlanPruebas`, ver [[gate-alm-excelencia-tecnica]]) — cada sprint con trabajo probado debe quedar con su propio registro de Plan de pruebas, independientemente de si ese trabajo ya fue certificado/cerrado o auditado antes por otro motivo.

**Corrección de un error propio**: en esta misma sesión (2026-09-17), al encontrar el grupo "Armonizar Payload SIIFA ARIBA↔OHI" (HT #1033016, #1033017, #1033042, #1033043, Features "3. Integrador (GCP) ARL" y "5. OHI Convenios") cerrado en Sprint 4 Q2 2026, decidí por criterio propio **no crear un Plan de pruebas** para ese grupo, razonando que "ya fue auditado en agosto para el gate de Excelencia Técnica, no hay necesidad real". El usuario corrigió: esa lógica es incorrecta — la existencia de una auditoría previa (evidencia de gate) no reemplaza la necesidad del Plan de pruebas formal del sprint. Hay que crearlo igual.

**Cómo aplicar — runbook completo (validado 2026-09-17, usado ya para Glosas/Devoluciones #1271289, completar #1233036, y Armonización ARIBA-OHI #1271309)**:

1. Identificar los Casos de prueba **Cerrados** en el sprint objetivo (WIQL: `AreaPath UNDER 'Gerencia_Tecnologia\t-regulat_crossf-Iniciativa Normativa SIIFA' AND IterationPath = '...' AND WorkItemType = 'Caso de prueba' AND State = 'Cerrado'`). OJO con WIQL: usar raw strings de Python (`r"..."`) para las rutas con backslash — `\2026` sin raw-string se corrompe como escape octal.
2. Para cada TC, hallar su HT/HU padre real (relation `Hierarchy-Reverse`) y el Feature/módulo del que cuelga esa HT/HU (otro `Hierarchy-Reverse` un nivel arriba).
3. Verificar si ese módulo YA tiene un Plan de pruebas: buscar entre los hijos de la Feature "Plan de pruebas" [1235251] cuál tiene Related hacia esas HT/HU.
   - Si ya existe pero le faltan vínculos (HT/HU Certificadas no vinculadas) → completarlo: agregar los Related faltantes + actualizar el párrafo ALCANCE (conteo real de items) + no tocar el resto. NO crear uno nuevo (evita duplicar alcance, ver caso real #1233036).
   - Si no existe ninguno → crear una nueva Historia hija de [1235251], tipo `$Historia`, seteando explícitamente `Microsoft.VSTS.Common.AcceptanceCriteria` (campo obligatorio en este proceso ADO, error TF401320 si se omite) con el mismo boilerplate que usan los demás planes ("La presente historia debe: 1. Estar asociada a un sprint... 5. Estar aprobada por el PO").
4. Template real de Description a clonar de cualquier plan existente (ej. #1233020): parrafo ALCANCE + tabla ESTRATEGIA (18 columnas: Unitarias/Análisis estático/Integración/Revisión par/P.Humo/Funcional/Seguridad/Rendimiento/Regresión/P.Aceptación/Exploratorias/Otro/¿Cuál?/Manual/Automatizada/ID HUs ESTRATEGIA/ACTIVIDADES/ROLES ADICIONALES) + tabla SET DE DATOS (boilerplate vacío). La fila de ESTRATEGIA se llena con los valores REALES de `Custom.Niveldeprueba` y `Custom.886da9bd-0220-4a21-b0c7-1d93ecdf4390` de los Casos de prueba reales (nunca inventar la clasificación). Agregar además una tabla propia de TRAZABILIDAD (HT/HU + Casos de prueba reales agrupados) — informativa, no como Related, para no romper el gate.
5. Relations del nuevo plan: `Hierarchy-Reverse` hacia [1235251] (padre) + `Related` hacia cada HT/HU real — **nunca** Related directo a Casos de prueba (rompe `Validar PlanPruebas`, ver hallazgo 2026-08-20 en [[gate-alm-excelencia-tecnica]]).
6. Otros campos custom a copiar tal cual de un plan hermano: `Custom.TipodeHistoria="Plan de pruebas"`, `Custom.9fcf5e7b-aac8-44a0-9476-653d3ea45e14=1270.0` (Id APM), `Custom.2d56f0ee-ac95-4e05-893f-1b44cea1352d="Implementado"`, 3 campos "No" (`Custom.78e00118...`, `Custom.Lahistoriacorrespondeauncumplimientoregulatorio`, `Custom.5480ef11...`). AssignedTo = usuario real, AreaPath = SIIFA, IterationPath = la del sprint real de las HT/HU (no la del sprint donde se cerró el TC, si difieren — confirmar con el usuario cuál usar si hay ambigüedad).
7. NO usar el argumento "es trabajo histórico ya auditado/certificado" para omitir crear el plan — se crea siempre, sin importar qué tan mínimo sea el alcance.
8. Naming del título cuando el módulo no encaja en la numeración MOD1-4 existente (ARL/EPS Contratación/FEV-RIPS/Pagos): usar `Plan de pruebas Sprint N QY <ÁREA> - <nombre descriptivo real> - FASE 1 (<detalle>)`, sin inventar un número de MOD que no exista.

**Nuevo tipo de falla del gate "Plan de pruebas" (confirmado 2026-09-25, plan #1271309 Armonización ARIBA-OHI):** además de Diligenciamiento/Evidencia/Redacción, el gate también valida:
- **Estado del plan** (falla si `System.State != Cerrado`) y **Aprobación** (falla si no fue movido a `Planeado` por un rol autorizado). Ambos bloqueados para el tipo "Historia" en este proceso ADO — ver [[workitem-historia-sin-transicion-estado]]. Requiere acción MANUAL del usuario/PO en la UI, no vía API.
- **Consistencia Tipo de ejecución por fila de la tabla ESTRATEGIA**: cada fila debe tener **una sola** "X" en Manual/Automatizada. Si el alcance real mezcla ambos tipos de ejecución (o varios niveles de prueba), no se resume en 1 fila — se **separa en N filas**, una por combinación real (Nivel, Tipo de ejecución) verificada campo por campo en los Casos de prueba reales (nunca agrupar de más). Ejemplo real: 10 TCs de #1271309 se agruparon en 3 filas (Integración+Automatizado: 2 TCs; E2E+Manual: 5 TCs; E2E+Automatizado: 3 TCs), reemplazando la fila única que marcaba Manual+Automatizada a la vez. Esta corrección de tabla SÍ es segura y vía API (PATCH a `System.Description` + comentario en `System.History` explicando el cambio) — es solo re-agrupar datos ya reales, no fabricar clasificación nueva.

Relacionado: [[gate-alm-excelencia-tecnica]], [[patron-espejo-flujos-regresion]], [[feedback-delegacion-experto]], [[workitem-historia-sin-transicion-estado]]

**Plan creado 2026-10-02:** #1286292 "Plan de pruebas Sprint 5 Q3 2026 ARL - MOD 4 - FASE 1 (Seguimiento a Pagos SAP)" — Related a HT 1236962/1236963/1236964 (48 TCs #1286203–#1286251, en New, sin ejecutar). Nota técnica: la Description de los planes trae atributos `style=` en las celdas; quitarlos con regex antes de clonar la tabla. Usar `validateOnly=true` en el POST como dry-run real contra ADO.
