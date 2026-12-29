# Contexto maestro QA – Andrés Contreras (Sura Colombia · Gerencia Tecnología)

> **Para quién es este documento:** para Andrés y para cualquier asistente de IA (Claude, ChatGPT, Copilot, etc.)
> que retome el trabajo en un chat o equipo nuevo. Léelo completo antes de actuar.
> **Corte:** 2026-11-11. Lo que dice "hoy" se refiere a esa fecha; verifica el estado real en Azure Boards antes de actuar.

---

## 1. Quién es el usuario y cómo trabaja

- **Andrés Felipe Contreras Muñoz**, QA Lead (Sofka, asignado a Sura). Habla español; responde siempre en español.
- **Identidad en Azure DevOps:** `afcontreras@sura.com.co` (NO su correo de Sofka). Organización `SuraColombia`, proyecto `Gerencia_Tecnologia`.
- **Frentes:**
  - **RDA Medicamentos – Direccionamiento** (frente activo).
  - **SIIFA** (vuelve en los próximos días).
- **Estilo que le funciona:**
  - Explicar "con plastilina": negocio primero, luego técnica, con analogías.
  - Tablas cortas y IDs **siempre con su nombre**, por ejemplo "HT 1242683 – Crear Proxy …", nunca solo el número.
  - Guiones de daily listos para leer, con una versión larga y una corta.

### Reglas que el usuario exige (no negociables)

1. **Dry-run antes de escribir en Azure Boards.** Primero se muestra exactamente qué se va a cambiar, y solo con su "aplica" se ejecuta. Después se verifica el resultado consultando ADO.
2. **No fabricar contenido.** Si algo no se ha verificado, se dice "por confirmar". No se inventan respuestas de devs ni datos.
3. **No exponer fallos antes de que Andrés los analice.** Los hallazgos se le presentan a él primero. No se crean bugs sin su OK, y una fila en rojo "FALLA" no se publica en ADO sin su decisión.
4. **REGLA DE ORO de estados de HU/HT** (presentación oficial del equipo):

   | Estado | Quién lo pasa |
   |---|---|
   | New, Planeado | PO o líder técnico |
   | En progreso | DEV |
   | Impedimento | Cualquiera, **dejando el motivo en la Discussion** |
   | Disponible pruebas | DEV (cuando el cambio está en LABO) |
   | **En pruebas** | **QA, al empezar a probar** |
   | Certificado | **PO** (con SOX, evidencias y comentario) |
   | Cerrado | **PO** (cuando el cambio está en producción) |

   QA **nunca** certifica ni cierra HU/HT; avisa al PO, por ejemplo en la daily. Los estados de los **Casos de prueba (TC)** sí los maneja QA.
5. **Evidencia = adjunto formal (AttachedFile) en el TC + comentario.** Un texto o una imagen pegados en la Discussion **no cuentan** para el gate de Excelencia Técnica.
   - Formato: **Excel con colores** (verde PASA, rojo FALLA, amarillo PENDIENTE / NO REPLICABLE / FUERA DE ALCANCE) más el JSON de las llamadas.
   - **Nunca** incluir apikeys, tokens ni PAT en la evidencia.
6. **No poner nombres de desarrolladores en Azure Boards.** Se escribe "el equipo de desarrollo". En mensajes privados que Andrés envía al dev sí se puede nombrar al destinatario.
7. **No afirmar causas no confirmadas.** Ejemplo: no se dice "el 400 viene de Apigee"; se dice "con las credenciales de desarrollo funciona y con las del micro no; está en revisión".
8. **En RDA, las HT de SaludWeb no son del equipo de Andrés** (son de otro equipo): no se cuentan ni se tocan.
9. **Plan de pruebas obligatorio en cada sprint** (una HU "Plan de pruebas Sprint X"), sin importar el tamaño del sprint.
10. **No copiar credenciales** en el repo, en la memoria ni en la documentación. Van en variables de entorno de usuario (sección 7).

---

## 2. RDA Medicamentos – Direccionamiento (frente activo)

### 2.1 El negocio, con plastilina

- **RDA (Resumen Digital de Atención):** el resumen FHIR de cada cita médica, guardado en la plataforma de interoperabilidad (IHCE) del Ministerio de Salud. Es "la carpeta de la cita".
- **Composition:** la **portada** de esa carpeta. Tiene un índice que apunta a sus hojas: Patient, Practitioner, Encounter, Organization, MedicationRequest…
- **Prescripción:** la receta (qué medicamento).
- **Direccionamiento (`MedicationRequestAddressing`):** el "vale" de la EPS que dice **a qué farmacia** va el paciente, cuánto le entregan y hasta cuándo. La norma obliga a reportarlo al Ministerio, enlazado al RDA.
- **Acoplado** = el vale lleva las referencias oficiales del Gobierno (`Patient/<id>`, `Organization/<id>`).
  **Desacoplado** = el vale lleva solo identificadores de SaludWeb (`#CC-…`, `#EPS010`, `#0500104259`, `#GFA-860007336`).

### 2.2 El flujo técnico (estaciones)

```
SaludWeb (autoriza) ─► Microintegrador SaludWeb ─► Proxy Apigee "Direccionamiento" (recepción)
   ─► Healthcare API (FHIR store RDAMedicamentos-R4) ─► Pub/Sub rda-fhir-medication-routing
   ─► rda-medications-ms (GKE): normaliza → extrae criterios → consulta Composition al Gobierno
      → GET Composition/{id}/$document (Bundle) → resuelve Patient/Practitioner/Encounter/Organization
      → construye acoplado/desacoplado → envía al Ministerio ($enviar-direccionamiento) → notifica a SaludWeb
```

- **Micro:** `rda-medications-ms`.
  - Repo ADO `1102-interoperabilidad_salud_rda_medications-ms` (id `4e48135a-fc26-405b-ac1e-59ff2c1a0dd8`).
  - QA corre la imagen `Beta-Estable-4f438d5…` (rama develop).
- **Orden del flujo en el código** (`ProcessMedicationRequestEventUseCaseImpl`):
  1. validar
  2. normalizar
  3. extraer criterios
  4. **consultar Composition**
  5. resolver referencias (`referenceWriter`)
  6. enviar (`dispatchGateway`)

  Un error técnico (`WebInvokingException`, por ejemplo un 400) **corta el flujo** antes de los pasos 5 y 6. Solo `BusinessException` se captura y va a `-failed`.
- **Deduplicación:** el micro deduplica por `resourceId + versionId`. Cada prueba necesita un `id` uuid y un `meta.versionId` nuevos.
- **Normalización:**
  - Las reglas **opcionales** (intent, status, reportedBoolean, perfil, elementos 0..0) registran WARN y el flujo sigue.
  - Las **obligatorias** (category sin homologar, authoredOn, identifier, groupIdentifier, reasonCode, código del medicamento, dispenseRequest) registran ERROR y publican en `-failed`.
  - `category` de SaludWeb (`http://fhir.sura.com.co/CodeSystem/categoria-saludweb`) solo homologa **02/03/04/05**.

### 2.3 Infraestructura y accesos (QA)

| Recurso | Dato |
|---|---|
| Proyecto GCP | `gcp-relevant-ws1-interoper-qa` |
| GKE | contexto `gke_gcp-relevant-ws1-interoper-qa_us-east1_gke-interoperabilidad-qa`, namespace `interoperabilidad`, deployment `rda-medications-ms`, contenedor `relevant-microservices` |
| Logs | `kubectl logs deployment/rda-medications-ms -n interoperabilidad -c relevant-microservices --timestamps --since=1h` (Cloud Logging **no** tiene permiso) |
| FHIR store | `https://healthcare.googleapis.com/v1/projects/gcp-relevant-ws1-interoper-qa/locations/us-east1/datasets/gcp-relevant-ws1-dataproviders-de-qa-ok/fhirStores/gcp-relevant-ws1-RDAMedicamentos-R4/fhir` |
| Pub/Sub | tópico `rda-fhir-medication-routing`, suscripción `rda-fhir-medication-routing-sub`, fallidos `rda-fhir-medication-routing-failed`. **El store NO publica** a Pub/Sub; el dev confirmó que por ahora se publica directo |
| Proxies Apigee QA | base `https://api.labsura.com/interoperability/v1`, header `x-apikey` |
| Token GCP | `& "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" auth print-access-token`. **La sesión se vence seguido:** pedirle a Andrés que corra `gcloud auth login` |
| PATH para kubectl | refrescar antes: `$env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')` |

**Proxies (Feature 1242540 "3. Apigee"):**

| HT | Ruta | Apikey | Notas |
|---|---|---|---|
| 1242680 Recepción | `POST /addressing/medications` | `RDA_APIKEY_RECEPCION` | Espera un **Bundle** (un MedicationRequest suelto da 400). Responde 201 y guarda el Bundle como recurso Bundle en el store |
| 1242681 Envío al Ministerio | `POST /medication/addressing` | `RDA_APIKEY_MINSALUD` | 201 con el id del Ministerio. El Ministerio detecta duplicados por medicamento+paciente+farmacia+EAPB+authoredOn+validityPeriod.end (devuelve 409) |
| 1242682 Consultar RDA | `POST /composition/prescripcion` | `RDA_APIKEY_MINSALUD` | Body `Parameters` (eapb, authoredOn, identifier, lastUpdated, reason) |
| 1242683 Detalle RDA | `GET /composition/{id}/document` | `RDA_APIKEY_MINSALUD` | Bundle con Composition, Patient, Practitioner, Organization… |
| 1242690 Token Entra ID | sin servicio expuesto | — | Apigee resuelve el token internamente. Se valida de forma indirecta: un Bearer falso igual da 200 |

Errores del contrato (OpenAPI): 400, 401 (Authentication-001), 404, 405 (FORMAT-003), 415 (FORMAT-004), 429, 500/503/504, con el formato `{"errors":[{"id","type","message","detail","fields"}]}`. El proxy valida **primero el Content-Type (415) y después el método (405)**.

**Datos de prueba reales (sandbox):**

| Dato | Valor |
|---|---|
| Paciente | CC `1037600201` (Diana Marcela Gutiérrez Pareja) |
| EAPB | `EPS010` |
| Prescriptor | RETHUS CC `71391945` |
| IPS | REPS `0500104259` |
| Farmacia | NIT `860007336` |
| Medicamento | IUM `1L102552` |
| Composition del paciente | `35761e99-3134-4f1d-9c82-de8440518040` |
| Otro Composition | `283d9755-736e-4a43-b235-e594a5ae009c` |

**Oráculo oficial del perfil:** `https://vulcano.ihcecol.gov.co/StructureDefinition-MedicationRequestAddressing.json` (MinSalud IG 1.0.3).
- Diferencia conocida: `reasonCode` es **0..1** en MinSalud, pero 1..1 y obligatorio en Sura y en el micro (pendiente de confirmar).
- Elementos 0..0: contained, priority, recorder, instantiates*, courseOfTherapyType, insurance, identifier.use/type/period/assigner.

### 2.4 Estado al 2026-11-11

**Feature 3. Apigee: todas las HT tienen sus casos cerrados con evidencia → avisar al PO para certificar**

| HT | Nombre | TC |
|---|---|---|
| 1242683 | Crear Proxy para Recuperar el detalle completo de un Composition (RDA)… GET /Composition/{id}/$document | 1258981, 1258982, 1258983 cerrados |
| 1242682 | Crear Proxy POST /Composition/$consultar-rda-con-prescripcion-eapb | 1258978, 1258979, 1258980 cerrados |
| 1242681 | Crear Proxy POST /MedicationRequest/$enviar-direccionamiento. | 1258975 (obs. 201 vs 200), 1258976, 1258977 cerrados |
| 1242690 | Crear Proxy Obtener el token de autenticación (bearer token) | 1259002, 1259003, 1259004 cerrados. Validación indirecta; credenciales inválidas y 5xx no replicables. **HT asignada a Bolívar** |
| 1242680 | Crear Proxy RDA-Direccionamiento para Recibir el Objeto FHIR MedicationRequestAddressing | 1258972, 1258973, 1258974, 1313863 cerrados. La persistencia como MedicationRequest y el evento Pub/Sub quedaron "fuera del alcance del proxy", según desarrollo |

Acuerdos con desarrollo:
- El 201 se acepta.
- Los 5xx los origina el Ministerio o Entra ID y no se pueden replicar en QA.
- El alcance del proxy de recepción es "recibir de SaludWeb y enviar a Healthcare".

**Feature 2. Componente Integrador**

| HT | Nombre | Estado |
|---|---|---|
| 1242635, 1242636, 1242637, 1242638 | Perfil FHIR, Microservicio con arquetipo, Desencolamiento Pub/Sub, Normalización | **Certificadas** por el PO |
| 1242640 | Resolver Referencias Patient desde el Bundle del RDA | Disponible pruebas (la movió Bolívar el 09-nov) pero **sigue bloqueada por el 400**. No pasarla a En pruebas |
| 1242643 | Resolver Referencias Practitioner desde el Bundle del RDA | Igual que la 1242640 |
| 1282949 | Resolver Referencia al Encounter desde el Bundle del RDA | Igual que la 1242640 |
| 1242641 | Resolver Referencias Organization desde el Bundle del RDA | Igual. **TC refinados el 2026-11-11:** 1258884, 1258886, 1258885 y los nuevos 1324030 y 1324031 |
| 1242646 | Construir y Enviar MedicationRequestAddressing desacoplado | **Impedimento** (motivo en la Discussion) |
| 1242639 | Resolver Referencias a Recursos del Gobierno: Composition | En progreso (desarrollo) |
| 1281924 | Resolver Referencia al Composition: Obtención del Detalle del RDA | Planeado |

### 2.5 ⏰ Pendientes (recordárselos a Andrés al retomar)

1. **⭐ IMPORTANTE – TC 1258876** (Enviar a cola de mensajes fallidos cuando un elemento obligatorio no puede ser normalizado, HT 1242638, que ya está certificada).
   - Con `category` = `categoria-saludweb|99`, el micro publica en `-failed`, **pero continúa**: extrae los datos y consulta el Composition 260 ms después.
   - El criterio dice "sin proceder al enriquecimiento". La causa probable es `normalize(...).thenReturn(resource)`.
   - El TC está **En progreso**. Se espera la respuesta de desarrollo (¿bug o comportamiento esperado?). Si es bug: borrador, dry-run y OK de Andrés antes de crearlo.
2. **El 400 TECH-001 al consultar el Composition desde el micro.**
   - Con el apikey de consumo de desarrollo (`RDA_APIKEY_MINSALUD`) y **el mismo body del micro**, la consulta da **200**.
   - Con el apikey montado en el pod (`/var/secrets/medications_apikey`) da 400. Esa llave **es válida** (no da 401); parece pertenecer a otra app o configuración de Apigee.
   - Re-prueba del 11-nov: sigue en 400 y la imagen no cambió. Andrés le avisa a Bolívar.
   - Para re-probar: `probar_recurso_luis.py` en `handoff/herramientas_sesion/`.
3. **Refinar los TC de la 1242640** (1258881, 1258882, 1258883) **y de la 1242643** (1258890, 1258891, 1258892). Tienen el mismo desfase de "caché" frente al criterio actual del Bundle. Seguir el patrón de `refinar_tcs_1242641.py`.
4. **Datos para los escenarios 2 a 4 de Organization:** un RDA con el Bundle incompleto. Hay que pedirlo a desarrollo.
5. **Secundarios para desarrollo:**
   - reasonCode 0..1 vs obligatorio.
   - TC 1258874: el resourceType incorrecto se registra como INFO, sin `-failed` ni notificación.
   - El micro envía `lastUpdated` vacío y sin `humanuser` al consultar el Composition (no es la causa del 400).
6. **HU 1259473 – Plan de pruebas Sprint 2 Q4 2026** (Planeado): completarla. Es obligatoria.
7. **Avisar al PO** que las 5 HT de Apigee están listas para certificar.
8. En el sandbox del Ministerio quedaron 2 direccionamientos extra (`726a16bb…` y `07bb31bd…`) de corridas con un bug del script.

### 2.6 Personas (solo para contexto; **no nombrarlas en ADO**)

| Persona | Rol |
|---|---|
| Luis Rafael Vicent | Dev del micro rda-medications-ms (HT 1242639) |
| José Daniel Bernal | Dev de los 5 proxies Apigee |
| Jose Johuar Mosquera | HT 1281924 |
| Andrés Ricardo Bolívar Zamudio | Líder técnico: crea y mueve HT |
| Diana Marcela Gutiérrez Pareja | Probablemente PO (pasa HT a Planeado) |
| Liced Rodríguez | Líder técnica (tiene la colección Postman del sandbox del Ministerio) |
| Leonardo, Rafael | Equipo SaludWeb: no es del alcance de Andrés |

---

## 3. SIIFA (frente al que vuelve Andrés)

### 3.1 Negocio
SIIFA es la plataforma del Ministerio para trazar cada factura de salud: contrato, radicación (FEV + RIPS), glosa, devolución, pago y estado del pago. Sura reporta como EPS y como ARL a través del **Integrador SIIFA**. El id APM es **1270**. *(El nombre exacto de la sigla y la resolución están por confirmar.)*

### 3.2 Técnica
```
Origen (ARIBA/OHI/Convenios/Masivo/COUPA · SAP ZFI606 · FEV+RIPS)
 → RabbitMQ CloudAMQP QA vhost "siifa": sura.siifa.invoice.<tema>.exchange → <tema>.queue (+ .DLQ)
 → Integrador SIIFA (se dispara con POST de drenado, asíncrono, devuelve jobId)
 → Postgres db-siifa-integrador · sc_siifa_payment_integrator.payments / payment_status
 → Apigee api.labsura.com/siifaintegrador/v1 (x-apikey) → SIIFA → <tema>.response.queue
```
- **EPS ≠ ARL:** `payment.state.queue` es de **EPS** y la de ARL es `payment.state.arl.queue`. Confundirlas obligó a corregir 34 TC.
- **Drenado:** `POST …/integradores-facturas-pagos/facturas/pagos?process=payment|paymentstatus&segment=ARL`. Un job nocturno, cerca de las 03:00, reintenta lo que quedó PENDING.
- **`bankReference` es la llave del pago:** si se repite, hace UPDATE y concatena `attempt_message`. Para probar un pago nuevo hay que usar una referencia nueva.
- **Estados de pago válidos:** 1402, 1404 y 1405.
- **Datos de prueba:**
  - NIT contratista 811007832, NIT contratante ARL 890903790, factura con saldo 1364674697. Usar `amount=1`.
  - Mongo Cosmos `procesadorRipsDB.soportes_p8` para el informe de duplicadas ARL/Póliza: solo `esDuplicadoOtroNegocio=true`, en la **semana calendario anterior**.
- **Scripts:** `e2e_pagos_arl.py` (y `--fase estados`), `e2e_devoluciones.py`.

### 3.3 Gates y estructura del board
- **Excelencia Técnica (Test Design and Execution):** Gherkin y adjunto formal en cada TC, más un plan de pruebas por sprint.
  - El aviso "no se encontraron iteraciones" significa que faltan sprints suscritos al equipo.
- **Patrón espejo:** los casos del Feature "1270-Flujos críticos SIIFA" (1234617) **quedan en New, sin evidencia**. La ejecución y la evidencia van en la copia bajo "Regresión 2026" (1234615). La épica es "Pilar Estrategia de pruebas" (1225183).
- **Automatización:** 4 repos Serenity `1270-siifa_pruebas_*-pa`.
  - El pipeline de pagos-ms falla cuando el e2e de OHI no encuentra `CC_` en Definición. Es un problema de datos de OHI UAT, no de código.
- **Estado conocido (Sprint 2 Q4 2026):**
  - HT certificadas: 1270427, 1284559 y 1296351.
  - Listas para el PO: 1163338, 1163339, 1236979, 1236992, 1278276, 1284036 y 1304469.
  - Impedimento: las HT SAP 1236961 a 1236964.
  - 13 HT nuevas de COUPA (1312654 a 1312673), con COUPA como nuevo origen de contratos.
- **Hallazgos de pagos ARL pendientes de decidir** (5-oct): monto 0 o negativo va a la DLQ sin evento; factura no radicada se reintenta sin límite; observación ausente da 400; observación de 1000 caracteres va a la DLQ.
- **Mapa visual:** `handoff/mapas/mapa_siifa.html`.

---

## 4. Toolkit (repo `C:\Sura\AzureBoards-Workspace`)

- **`qa_core.py`:** cliente de ADO, con estos métodos:
  - `ADO(Config())`
  - `get_wi(id, relations=True)`
  - `get_varios(ids)`
  - `set_estado(id, estado)`
  - `comentar(id, html)`
  - `subir_attachment(ruta, nombre)` + `vincular_attachment(id, url, nombre)` (las dos forman el adjunto formal)
  - Internos útiles: `_req`, `_headers(patch=True)` y `_wit(recurso)`. Con ellos se hacen PATCH json-patch y llamadas a la API de comentarios (`workItems/{id}/comments?api-version=7.1-preview.4`, que admite PATCH para editar).
  - Para quitar adjuntos: ops `test /rev` + `remove /relations/{i}`, en orden descendente.
  - Crear un TC: `POST workitems/$Caso%20de%20prueba` con los campos `Custom.886da9bd-…` = "Manual", `Custom.Fase`, `Custom.Niveldeprueba`, `Custom.Prioridaddecaso` y la relación `Hierarchy-Reverse` hacia la HT.
- **WIQL:** `CONTAINS` no funciona sobre AreaPath (hay que filtrar en Python), y las rutas con `\` van en raw string.
- **Git items:** usar el nombre de la rama (`develop`), no un SHA corto.
- **`qa.py`:** CLI guiada (crear, auditar, ejecutar, bug, smoke, buscar, catalogar). Ver el README.
- **Scripts e2e:**

  | Script | HT |
  |---|---|
  | `e2e_fhir_direccionamiento.py` | 1242635 |
  | `e2e_pubsub_rda.py` | 1242637 |
  | `e2e_normalizacion_rda.py` (`--tc`, `--espera`) | 1242638 |
  | `e2e_apigee_rda.py --ht <1242680/81/82/83>` | Apigee |
  | `e2e_apigee_token_contrato.py` | 1242690 y contrato de errores |
  | `e2e_pagos_arl.py`, `e2e_devoluciones.py` | SIIFA |

- **`handoff/herramientas_sesion/`:** los scripts de carga de evidencia, cierre, refinamiento e impedimento que se crearon en el chat. Todos siguen el patrón **dry-run por defecto y `--aplicar` para escribir**. Son plantillas para reutilizar.
- **Evidencias** en `output/` (está en .gitignore, no se sube).

---

## 5. Cómo hacer las tareas típicas (receta)

1. **Ejecutar una HT:**
   1. Leer el criterio y los TC en ADO.
   2. Confirmar que Andrés pasó la HT a En pruebas.
   3. Correr el script e2e.
   4. Generar el Excel y el JSON en `output/HT_<id>/<fecha>/`.
   5. Mostrar los resultados.
   6. Hacer el dry-run de la carga.
   7. Con su "aplica", adjuntar, comentar y cambiar el estado del TC.
   8. Verificar en ADO.
2. **Daily:** ayer / hoy / bloqueos / listas para el PO, con el ID y el nombre de cada HT y TC, más una versión corta.
3. **Refinar TC:** comparar el criterio vigente contra el Gherkin del TC. Si hay desfase, reescribir y crear los TC que falten (patrón `refinar_tcs_1242641.py`).
4. **Impedimento:** pasarlo a Impedimento con el motivo en la Discussion. Se devuelve cuando se resuelve.

---

## 6. Contratos de las APIs (firmas, swagger, curls, Postman)

**`handoff/contratos_api/CATALOGO_APIS.md`** es el índice. Contiene:
- el OpenAPI de los proxies RDA;
- los curls oficiales de cada HT Apigee;
- la colección Postman del sandbox del Ministerio y la del Integrador SIIFA;
- el MedicationRequest de referencia del equipo de desarrollo;
- `ejemplos_reales/`: el request y response real de cada TC ejecutado.

Las llaves están reemplazadas por los nombres de las variables.

## 6b. Artefactos visuales
- `handoff/mapas/mapa_rda_direccionamiento.html`: mapa del negocio y del flujo de RDA (versión del 4-nov).
- `handoff/mapas/mapa_siifa.html`: mapa de SIIFA.

(Se publicaron como artifacts de claude.ai en la cuenta original. En otra cuenta se pueden volver a publicar desde estos HTML.)

---

## 7. Credenciales necesarias (solo los NOMBRES; los valores no se documentan)

| Variable de usuario | Para qué | Dónde se consigue |
|---|---|---|
| `AZURE_DEVOPS_PAT` | ADO (scopes: Work Items RW, Test Management RW, Build Read, Code Read) | dev.azure.com/SuraColombia → User settings → PAT |
| `RDA_APIKEY_MINSALUD` | Proxies Apigee del Ministerio (1242681/82/83) | Desarrollo de los proxies |
| `RDA_APIKEY_RECEPCION` | Proxy de recepción (1242680) | Desarrollo de los proxies |
| `SURA_APIKEY_LAB` / `SURA_APIKEY_DEV` | SIIFA integrador (lab / dev con VPN) | Equipo SIIFA |
| `SIIFA_OHI_USER` / `SIIFA_OHI_PASS` | UI de OHI para el e2e | Equipo SIIFA |
| `BD_PASS` / `RABBIT_PASS` | Postgres `db-siifa-integrador` y RabbitMQ CloudAMQP (usuario `qa_usr`) | Equipo SIIFA |
| `clientid`, `clientsecret`, `tenantid`, `APIMsubsKey` (variables de Postman) | Sandbox del Ministerio directo, sin Apigee | Equipo de Interoperabilidad |
| `GCP_TOKEN` (temporal) | Healthcare / Pub/Sub | `gcloud auth print-access-token` (dura unos 60 minutos) |

Cómo cargarlas: `[Environment]::SetEnvironmentVariable('NOMBRE','valor','User')`, o con `set_env.ps1` (está en .gitignore).
