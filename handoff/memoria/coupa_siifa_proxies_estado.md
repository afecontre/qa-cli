---
name: coupa-siifa-proxies-estado
description: "HT 1312671/72/73 proxies Apigee COUPA (SIIFA): ejecutados 2026-11-23, 3 TC fallidos sin bug aún, pendientes de traza Apigee"
metadata:
  node_type: memory
  type: project
  originSessionId: 27cf5fc2-d5f6-4ec3-bcc2-78701507fbc1
  modified: 2026-11-24T14:52:09.909Z
---

Proxies COUPA del Integrador SIIFA (migración ARIBA→COUPA), labsura `https://api.labsura.com/coupa/v1/contratos` (desde 2026-12-17; el viejo `/siifaintegrador/v1/contratos` da 404) con `SURA_APIKEY_LAB`.
- Listado: `GET /contratos?status=published&checkpoint=<ISO>&returnObject=limited` (status y returnObject también son obligatorios). COUPA pagina de a 50; `offset` se reenvía.
- Detalle: `GET /contratos/detalles/{id}?filter=contract` (solo "contract" es un filter válido en COUPA).
- Script: `e2e_coupa_siifa.py` (enmascara el PII de contract-owner); carga: `handoff/herramientas_sesion/cargar_evidencia_coupa.py <ts> [--aplicar]`.

Estado tras el aplica del 2026-11-23 (evidencia en `output/HT_<id>/20261123_163557`): las 3 HT quedaron En pruebas; el TC 1326914 Cerrado; el resto En progreso.
- FALLIDOS (Andrés decide si abre bug):
  - 1326915: el mensaje no indica el formato esperado del checkpoint.
  - 1326917: con un parámetro extra da 400 y sin parámetros da 401.
  - 1326918: sin id da 404 en vez de 400.
- Pendientes del equipo de desarrollo (traza de Apigee o simulación): caché, TTL y renovación del token, 401→reintento, caída o rechazo de COUPA (1326916, 1326919, 1326920, 1326921, 1326922).

Actualización 2026-11-24:
- Desarrollo dijo que los fallos son respuestas de la validación del Swagger del proxy. Se cerraron 1326915, 1326917 y 1326918 con `cerrar_fallos_coupa.py`; en el 1326917 quedó una observación para el PO (escenario 2 de la HT 1312673). Andrés pidió mencionar al dev con @ (excepción a la regla, solo en esos 3).
- La cuenta de Andrés NO tiene acceso a Apigee: organizations da `{}` y sus 5 proyectos dan 403. Para cerrar los 5 pendientes: llamada con el dev para que exporte el trace, y en paralelo pedir el rol de debug.

Actualización 2026-12-17 (cambio de basePath al estándar Apigee, Feature 1312396 APIGEE, HT Certificadas):
- Se re-ejecutó todo con `e2e_coupa_siifa.py` (carpeta `20261217_174341`) y se cargó con `cargar_evidencia_coupa_basepath.py` en 8 TC, sin cambiar estados.
- **El TC 1326915 quedó fuera:** sin checkpoint, la ruta nueva pasa a COUPA y responde 200 (antes Apigee daba 400). Andrés decide si es un hallazgo.
- El TC 1326917 mejoró: sin parámetros ahora responde 200 (antes 401).
- Lección: el detalle completo de COUPA trae `custom-fields/nmero-de-documento` de los usuarios. El JSON se publicó sin enmascarar y se corrigió con `corregir_evidencia_coupa_basepath.py`. `enmascarar()` ahora tapa cualquier clave que contenga "documento". El blob viejo sigue accesible por su URL. Antes de publicar, revisar también documentos, no solo correos y tokens.

**Why:** el usuario va a decidir después qué bugs crear; no hay que volver a ejecutar desde cero.
**How to apply:** al retomar COUPA, preguntar por la decisión de los bugs y por la traza de Apigee; no crear bugs sin su OK. Ver [[regla-oro-estados-hu-ht]].
