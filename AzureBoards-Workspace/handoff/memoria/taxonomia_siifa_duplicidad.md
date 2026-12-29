---
name: taxonomia-siifa-duplicidad
description: "Duplicidad estructural encontrada y corregida (agosto 2026) entre el árbol viejo \"Entregables transversales\" y el vigente \"Pilar Estrategia de pruebas\" en el tablero SIIFA - Excelencia técnica."
metadata: 
  node_type: memory
  type: project
  originSessionId: 823d4de5-1031-4d4b-84b3-93d09270486a
  modified: 2026-08-14T20:45:21.426Z
---

En agosto 2026 se encontró que el tablero de Azure Boards del proyecto SIIFA (Gerencia_Tecnologia, iniciativa `t-regulat_crossf-Iniciativa Normativa SIIFA`) tenía dos intentos paralelos y sin terminar de la misma capa "transversal" del lineamiento de Excelencia Técnica:

- Viejo: Épica "Entregables transversales" [1096652] → Features "Planes de Prueba" [1234568] y "Regresiones" [1234569] (con contenido real: 6 Historias de regresión por dominio FC) + Épica hija vacía "Flujos Críticos de Negocio" [1096655].
- Vigente: Épica "Pilar Estrategia de pruebas" [1225183] (la que agrupa ARL/EPS MOD1-4, la que el equipo mira día a día) → Features nuevas "Plan de pruebas SIIFA" [1234616], "Regresión SIIFA" [1234615], "Flujos criticos" [1234617], creadas el mismo día que el patrón por-módulo (ARL MOD2, EPS MOD1-4) que ya sigue el naming estándar `<Actividad> - <MÓDULO> - <FASE>` como Historia.

Se determinó (con criterio del asistente, delegado por el usuario) que el árbol vigente es "Pilar Estrategia de pruebas" porque es donde vive el trabajo activo real del día a día. Se migró el contenido (Plan de sprint, ítems de regresión marcados como duplicados) y se cerraron los contenedores viejos vacíos. El trabajo real de "Flujos Críticos de Negocio" vive aparte, como Épica hermana "Flujos Críticos de Negocio SIIFA" [1233090] (7 Features, ~90 Casos de prueba) — las Features/Épicas vacías con nombre casi idéntico eran solo cascarones duplicados.

**Cómo aplicar**: si en el futuro se ve de nuevo contenido "SIIFA" duplicado en dos ramas del árbol, sospechar del mismo patrón (intento viejo vs. vigente) antes de asumir que es contenido distinto. El script usado (`fix_taxonomia_siifa.py`, en la raíz del repo) es un buen molde: siempre dry-run primero, nunca borra, solo re-parenta/renombra/cierra con nota explicativa.

Relacionado: [[workitem-historia-sin-transicion-estado]], [[gate-alm-excelencia-tecnica]]
