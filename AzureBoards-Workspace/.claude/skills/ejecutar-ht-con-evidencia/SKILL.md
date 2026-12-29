---
name: ejecutar-ht-con-evidencia
description: Ejecuta los casos de prueba de una HT (RDA o SIIFA), genera evidencia Excel+JSON y la carga en Azure Boards con dry-run. Usar cuando Andrés diga "ejecutemos la HT X", "sube la evidencia" o "cierra los casos".
---

# Ejecutar una HT y cargar evidencia

## Antes de ejecutar
- Lee en ADO el criterio de aceptación de la HT y el Gherkin de cada TC (`System.Description`).
  - Si el TC no refleja el criterio vigente, propón refinarlo primero (skill `refinar-casos-gherkin`).
- Confirma que Andrés pasó la HT a **En pruebas**. QA solo hace ese movimiento; nunca certifica ni cierra la HT.
- Carga las credenciales en la sesión desde variables de usuario (`AZURE_DEVOPS_PAT`, `RDA_APIKEY_*`, `SURA_APIKEY_*`).
  - Para Healthcare, Pub/Sub o kubectl hace falta un token de gcloud vigente. Si falla, pide `gcloud auth login`.

## Ejecutar
- Usa el script e2e del frente:
  - Apigee RDA: `e2e_apigee_rda.py --ht <id>`
  - Normalización: `e2e_normalizacion_rda.py --tc <id>`
  - Pagos SIIFA: `e2e_pagos_arl.py`
  - Si no existe, créalo siguiendo el patrón de esos scripts.
- Usa datos nuevos en cada corrida: uuid/versionId nuevos (dedup del micro); fechas únicas para el Ministerio (dedup por medicamento+paciente+farmacia+EAPB+authoredOn+validityPeriod.end); `bankReference` nuevo en SIIFA.
- Guarda en `output/HT_<id>/<yyyymmdd_hhmmss>/`:
  - `TC_<id>.json` con las llamadas y los resultados;
  - `Evidencia_TC_<id>.xlsx` con colores: verde PASA, rojo FALLA, amarillo PENDIENTE / NO REPLICABLE / FUERA DE ALCANCE.
- Una validación que no se pudo verificar (token vencido, error de red) **nunca** cuenta como PASA.

## Presentar resultados
- Tabla por TC: ID + nombre, validaciones, resultado.
- Si hay FALLA, preséntalo como posible hallazgo para que Andrés lo analice. No crees bugs ni publiques filas rojas sin su decisión.
- Propón el destino de cada TC:
  - **Cerrado** si pasó completo, o con una nota acordada ("5xx no replicable en QA según el equipo de desarrollo");
  - **En progreso** si queda algo pendiente.

## Cargar en ADO (siempre con dry-run)
1. Script con dry-run por defecto y `--aplicar` para escribir. Plantillas: `handoff/herramientas_sesion/cargar_evidencia_apigee.py` y `cerrar_errores_y_token.py`.
2. Por cada TC:
   - `subir_attachment` + `vincular_attachment` (Excel + JSON);
   - comentario HTML con la tabla de validaciones, las llamadas (método, URL, HTTP) y las notas;
   - `set_estado`.
3. En los comentarios no pongas nombres de desarrolladores ("el equipo de desarrollo") ni apikeys.
4. Muestra el dry-run, espera "aplica", aplica y **verifica** consultando ADO (estado + número de adjuntos).
5. Si la HT quedó con todos sus TC cerrados, dile a Andrés que la puede reportar al PO.
