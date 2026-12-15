---
name: gate-planpruebas-iteraciones-equipo
description: "Validar PlanPruebas falla con 'NO se encontraron iteraciones configuradas y posteriores a la fecha' cuando el equipo SIIFA no tiene suscritos los sprints nuevos en Team Settings > Iterations"
metadata:
  node_type: memory
  type: project
  originSessionId: e107c4e0-6b6d-4a3d-84a3-2366a1e768b5
  modified: 2026-10-20T21:00:36.720Z
---

El gate `Validar PlanPruebas` (EP-001) no busca los planes por su IterationPath directo: lee las **iteraciones suscritas al equipo** `t-regulat_crossf-Iniciativa Normativa SIIFA` (teamsettings/iterations, filtros past/current/future) y solo evalúa los sprints **finalizados después de la fecha inicial de captura** (2026-07-14 en la corrida del 2026-10-14).

Caso real 2026-10-14: el equipo solo tenía suscritos los sprints hasta Sprint 5 Q2 2026 (eso era "current"); los 3 "future" eran las carpetas raíz de año, sin fechas. Los sprints Sprint 1 Q3 a Sprint 5 Q4 2026 sí existen con fechas en el árbol, pero no estaban suscritos. El log decía `[ERROR] NO se encontraron iteraciones configuradas y posteriores a la fecha '2026-07-14'` → "últimos 0 sprint" → `no_cumple` sobre el proyecto 1225182 / Feature 1235251, aunque había planes Cerrados en Sprint 2 Q3.

**Why:** el no_cumple no tenía nada que ver con el contenido de los planes; corregir planes no lo arregla.
**How to apply:** si aparece ese mensaje de error, revisar `{org}/{proj}/{team}/_apis/work/teamsettings/iterations` (nombre del equipo URL-encoded) y pedir a un admin del equipo que suscriba los sprints faltantes en Project Settings > Team configuration > Iterations. Es configuración compartida: no cambiarla vía API sin confirmación. Relacionado: [[gate-alm-excelencia-tecnica]], [[regla-plan-pruebas-obligatorio-por-sprint]]

**Seguimiento 2026-10-15:** sigue igual (current = Sprint 5 Q2 2026, sin sprints Q3/Q4 suscritos). Ojo adicional: en la contingencia por Build Id el gate solo cuenta estado `Cerrado`; los planes en `Certificado` (1231276, 1233036) NO pasaron ese filtro.
**Seguimiento 2026-10-20:** suscribieron Sprint 1 Q4 2026 (current) pero NO los de Q3 (Sprint 1–5 Q3 2026). Último past = Sprint 5 Q2 (fin 2026-07-16) < fecha captura 2026-07-20 → sigue "0 sprints" y no_cumple. Faltan exactamente Sprint 1..5 Q3 2026. Planes Cerrados que contarían: 1231671, 1233020, 1232927 (Sprint 2 Q3), 1231276 (Sprint 3 Q3). Reintento API ese día con PAT nuevo → mismo TF400491; sigue dependiendo de los admins. No hay atajo moviendo planes: el único sprint suscrito posterior a la fecha es el current, que no cuenta hasta terminar. Plan B creado 2026-10-20: plan #1302963 (Sprint 1 Q4 2026, hijo de 1235251, 9 HU/HT, TCs del plan 1302964/66/67) en New — debe quedar Cerrado antes del 30/10 para que el gate lo cuente cuando el sprint termine.
**Actualización 2026-10-20 tarde:** un admin YA suscribió Q3 (gate ve Sprint 1–5 Q3). Nueva regla observada en el log: el gate solo procesa el/los plan(es) del **sprint (actual − 1)** — hoy Sprint 5 Q3 → solo #1286292. Ese plan pasa todo (aprobación PO Luis Rendon, alcance, estrategia) salvo Estado: está en Impedimento (lo puso Hamilton Tabares 2026-10-20 13:57, alineado con sus HT 1236962/63/64 en Impedimento) y se espera Cerrado. Los planes Cerrados de Sprint 2/3 Q3 NO cuentan. Después del 30/10 el actual−1 será Sprint 1 Q4 → plan #1302963.
Intento de suscribir por API (2026-10-15) con el PAT de Andrés → `TF400491: User has no team write permissions`. Andrés NO es admin del equipo. Admins: Andres Ricardo Bolivar Zamudio (andrboza@suramericana.com.co) y Andrea Echeverri Garcia (aecheverrig@sura.com) — pedirles a ellos.
**Seguimiento 2026-12-14:** el gate dio `Sin ningún Plan prueba OK en: 1235251` (proyecto 1225182). Sprint actual = Sprint 4 Q4 (04-12 → 21-12), así que evalúa Sprint 3 Q4, cuyo único plan es #1302963, que estaba en `En pruebas` (lo movió el equipo de desarrollo hoy). Sus 9 HT/HU Related ya están Cerradas. Para que cumpla, el PO tiene que pasarlo a Cerrado (regla de oro: QA no lo cierra). Ojo: el título y el ALCANCE dicen "Sprint 1 Q4" pero la iteración es Sprint 3 Q4.
