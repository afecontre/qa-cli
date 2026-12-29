---
name: datos-prueba-mongo-siifa-facturas-duplicadas
description: "Cómo generar y validar datos de prueba en MongoDB (Cosmos DB) para el reporte de facturas radicadas cruzadas ARL/Póliza de SIIFA — NIT de pruebas real, schema real de soportes_p8, y las 2 reglas de negocio confirmadas (filtro esDuplicadoOtroNegocio y ventana de semana calendario)."
metadata: 
  node_type: memory
  type: project
  originSessionId: ab13d27f-504f-40ab-92c9-c393e7383624
  modified: 2026-09-25T14:49:21.702Z
---

Trabajo real de la HU #1257457 / HT #1257471 ("Reporte/Informe facturas radicadas ARL y Póliza"), sesión 2026-09-17/18.

**Entorno real**: Cosmos DB for MongoDB `cosmos-procesarips-lab-eus-33d4.mongo.cosmos.azure.com:10255`, base `procesadorRipsDB`, colección `soportes_p8` (clase Java `sura.procrips.mongodb.soportes.SoportesData`). Se edita desde el Data Explorer de Azure Portal — **usar el botón "Open MongoDB shell" (arriba a la derecha)**, NO la caja de filtro de la pestaña "Documents" (esa caja solo acepta filtros `find`, no comandos de escritura como `insertMany`/`bulkWrite`). En el shell, las fechas se escriben `ISODate("...")`; en el editor de "ADD DATA"/BULK de la UI se usa Extended JSON `{"$date": "..."}`.

**NIT de pruebas real, siempre usar este**: `dniPrestador: "811007832"` (confirmado explícitamente por el usuario, no inventar otro NIT). `nitDv` real no se conoce el algoritmo de verificación — se usó `"8110078325"` (mismo patrón visto en datos reales) como placeholder, no es un checksum validado.

**Schema real de un documento** (campos vistos en producción, todos con datos reales del NIT de pruebas):
```
partitionKey, tipoCarga, nombreArchivo, estado, dsEstado, idCarga, acuseRecibido,
dniPrestador, tipoDniPrestador, lineaNegocioDoc, tipoDocumental, referenciaDoc,
alfaFactura, numeroFactura, nitDv, lineaNegocio, esDuplicadoOtroNegocio (bool),
version, fechaCarga (ISODate), _class
```
Nota: para `lineaNegocio: "EPS"` el schema real trae además `idDocumento` (no aparece en ARL/POLIZA).

**Regla de negocio #1 — filtro real del reporte "FACTURAS_DUPLICADAS_ARL_POLIZA"**: el reporte SOLO lista los registros con `esDuplicadoOtroNegocio: true`. El primer registro que radica la factura (en cualquiera de los dos negocios) siempre queda `false` y NUNCA aparece en el reporte — solo aparecen los registros posteriores que detectan el cruce. Confirmado con datos reales (factura 268531: 1 ARL false + 2 Póliza true → el reporte mostró solo las 2 true) y con fixtures propios (300100, 300101, 300200 con 3 ocurrencias true → las 3 salieron, la false no).

**Regla de negocio #2 — ventana de tiempo real**: el reporte consulta la **semana calendario anterior completa (lunes a domingo)**, con un rezago de una semana — NO es una ventana rodante de "últimos 7 días desde ahora". Confirmado por el usuario explícitamente y validado empíricamente: datos fechados en la semana en curso (aún no cerrada) no aparecen hasta que esa semana termine y se corra el reporte el lunes siguiente. Para generar evidencia el mismo día, la `fechaCarga` de los fixtures debe caer dentro de la semana calendario que el reporte SÍ está consultando en ese momento (ej. si hoy es viernes de la semana lun14-dom20, el reporte todavía consulta lun07-dom13).

**Duplicidad puede repetirse N veces**: una misma factura puede radicarse más de 2 veces entre ambos negocios (ej. Póliza x2 + ARL x1), y el reporte debe listar cada ocurrencia marcada `true` sin deduplicar — confirmado con fixture DMEX300200 (4 inserts, 1 false + 3 true → salieron las 3).

**Los 8 Casos de prueba creados y cerrados con esta evidencia** (todos Cerrados, 2026-09-18): #1270911, #1270912, #1270913 (hijos de HU #1257457) + #1272209 (4to TC de la HU, múltiples radicaciones sin deduplicar) + #1270914, #1270915, #1271861 (hijos de HT #1257471). Cada uno tiene comentario de evidencia en ADO citando el fixture real usado. Pendiente: adjuntar el Excel exportado (`FACTURAS_DUPLICADAS_ARL_POLIZA_...`) como attachment real a #1271861 y #1270914 — el asistente no tiene acceso al archivo en disco, solo lo vio como captura de pantalla en el chat.

**Actualización 2026-09-25:** se agregó un nuevo criterio de aceptación a la HU #1257457: *"el informe debe contener la fecha del primer envío exitoso y la fecha y línea de negocio que intentó enviarlas por segunda vez"*. Ninguno de los 4 TCs existentes lo cubría explícitamente (solo validaban que la factura apareciera y el número/prestador). Se creó el TC **#1278747** (5° hijo de la HU, mismo estilo Gherkin/campos que sus hermanos: Integración/Manual/Prioridad 1) para cubrirlo — mapea directo a `fechaCarga` del registro `esDuplicadoOtroNegocio=false` (primer envío) vs. `fechaCarga`+`lineaNegocio` del registro `esDuplicadoOtroNegocio=true` (segundo intento). No se encontraron capturas del Excel exportado con nombres de columna reales (esa evidencia seguía pendiente de adjuntar), así que el TC quedó redactado en el mismo lenguaje de la HU en vez de inventar nombres de columna — al ejecutarlo, confirmar los nombres reales de columna del Excel y, si difieren, ajustar la redacción.

**Actualización 2026-09-25 (continuación) — acceso directo a Mongo:** el usuario compartió el connection string real de `cosmos-procesarips-lab-eus-33d4` (Cosmos DB for MongoDB, host `cosmos-procesarips-lab-eus-33d4.mongo.cosmos.azure.com:10255`, db `procesadorRipsDB`). Con `pymongo` (instalado en esta sesión, no estaba disponible antes) se pudo insertar y consultar directo, sin pasar por el Mongo shell del portal. Fixtures cargados (facturas nuevas, NIT 811007832, semana lun14-dom20 sep 2026 — la que el reporte consultaba ese día):
- **300300**: cruce simple ARL(false 09-15)→POLIZA(true 09-17), para TC #1278747. Quedó con 4 docs en vez de 2 (duplicado sin querer: el usuario ya lo había cargado manual antes de pasar el connection string) — no rompe la lógica, solo duplica la fila esperada.
- **300400**: cruce múltiple 3 veces true (no debe deduplicar).
- **300401**: control, un solo envío, NO debe salir.
- **300402**: control, cruce real pero con fechas fuera de la ventana de la semana consultada — NO debe salir esa semana (valida la regla de ventana de tiempo con un falso negativo esperado).
- **300403**: bordes exactos de la ventana (lunes 00:00:01 / domingo 23:59) — SÍ debe salir.
- **300404**: igual que 300300 pero con orden invertido (POLIZA primero, ARL segundo) — valida que "primer envío" se determina por fecha real, no asumiendo que ARL siempre va primero.

Se generó evidencia real (consulta a Mongo de las 6 facturas, formateada en .txt) y se subió como `AttachedFile` formal al TC #1278747 (con comentario explicando origen) — cubre el paso Given (estado de datos de prueba). **Pendiente:** correr el reporte real y adjuntar esa evidencia (paso Then) para poder cerrar el TC.

Relacionado: [[regla-plan-pruebas-obligatorio-por-sprint]], [[gate-alm-excelencia-tecnica]]
