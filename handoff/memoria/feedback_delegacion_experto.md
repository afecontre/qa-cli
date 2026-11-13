---
name: feedback-delegacion-experto
description: "El usuario delega decisiones de estructura/criterio en Azure Boards al asistente (\"tú eres el experto\") en vez de elegir entre opciones — pero sigue esperando dry-run antes de escribir en producción."
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 823d4de5-1031-4d4b-84b3-93d09270486a
  modified: 2026-08-14T20:45:44.859Z
---

Cuando se le presentan decisiones de juicio sobre la estructura del tablero de Azure Boards (ej. "¿cuál épica debe quedar como oficial?", "¿ejecuto esto en real?"), el usuario responde delegando ("tú eres el experto", "realiza la mejor acción que tú consideres") en vez de elegir una opción concreta.

**Por qué**: es QA/Quality Engineering Lead, confía en el análisis técnico hecho con datos reales (no solo la captura de pantalla) y prefiere que se avance en vez de que se le pida elegir entre alternativas ya analizadas.

**Cómo aplicar**: no insistir con una segunda pregunta de opción múltiple si ya delegó una vez — tomar la decisión mejor fundamentada, explicar el razonamiento por escrito, y seguir. Pero esto no es autorización para saltarse el paso de mostrar un dry-run antes de escribir contra Azure Boards de producción: la secuencia esperada sigue siendo diagnóstico → dry-run visible → aplicar. Tampoco es autorización para fabricar contenido/evidencia que no existe (ver [[gate-alm-excelencia-tecnica]]) — ahí sí corresponde frenar y pedir insumo real, incluso si ya delegó "haz lo que consideres mejor".

Relacionado: [[taxonomia-siifa-duplicidad]], [[gate-alm-excelencia-tecnica]]
