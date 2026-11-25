---
name: ht-1322587-facturas-infinito
description: "HT 1322587 Apigee endpoints Infinito (facturas por cursor y fechas de cargue), proyecto 1309159 (no COUPA); 6 TC cerrados 2026-11-25, HT lista para el PO"
metadata:
  node_type: memory
  type: project
  originSessionId: 6d0b94cb-e832-48d4-b714-b8014a15abd3
  modified: 2026-11-25T17:00:36.567Z
---

HT 1322587 "(Apigee) HT - Endpoints nuevos consulta facturas infinito y fecha cargue" pertenece al Proyecto 1309159 "Mejoras de valor agregado" (Feature 1309166), NO a SIIFA+COUPA.

Cerrada por QA el 2026-11-25 (HT en En pruebas, lista para que el PO certifique): TCs QA 1337829/30/31/32 y TCs creados en paralelo por el equipo de desarrollo 1338117/1338118 (cerrados con la evidencia de QA), todos Cerrados.
- NitAdquiriente no filtra: el equipo de desarrollo confirmó que es comportamiento del servicio de Gobierno; Apigee no valida el NIT (evidencia de ellos en comentario de 1337830).
- Formato de error en parámetros inválidos: corregido por el equipo de desarrollo y re-probado OK (errors[] estándar). Detalle menor: ids no uniformes ("400" vs TECH-001).
- Business-Line solo acepta 800088702 (EPS).

**Why:** retomar o hacer regresión sin re-explorar. **How to apply:** `e2e_facturas_infinito_siifa.py --tcs E1=1337829,E2=1337830,E3=1337831,E4=1337832`; carga `handoff/herramientas_sesion/cargar_evidencia_1322587.py <ts> [--cierre]`. Los cuerpos de error de un validador de Apigee pueden no ser JSON válido: extraer id con regex. Relacionado [[coupa-siifa-proxies-estado]].
