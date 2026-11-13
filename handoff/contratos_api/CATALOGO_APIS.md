# Catálogo de APIs y contratos (RDA y SIIFA)

> Todas las llaves están reemplazadas por el **nombre de la variable de entorno** (`$RDA_APIKEY_MINSALUD`, `{{x-apikey}}`…).
> Los valores reales se piden a sus dueños (ver la tabla del final) y se cargan como variables de usuario.

## Archivos de esta carpeta

| Archivo | Qué es | Origen |
|---|---|---|
| `openapi_proxies_rda.yaml` | Swagger OpenAPI 3.0.4 de los proxies RDA: request, respuestas y **todos los 4xx/5xx** con el formato de error | Lo compartió el equipo de desarrollo de Apigee (10-nov) |
| `respuesta_dev_sobre_5xx_y_token.txt` | La respuesta del equipo de desarrollo: el 201 es del Ministerio, los 5xx no se replican en QA y el token lo resuelve Apigee internamente | Chat del 10-nov |
| `curls_proxies_apigee_rda.txt` | Los curls oficiales de las HT 1242680, 1242681, 1242682 y 1242683, con bodies completos | Equipo de desarrollo de Apigee (10-nov) |
| `medicationrequest_referencia_dev.json` | MedicationRequest de referencia "que siempre funcionó" en dev/lab; se usó para descartar que el 400 del Composition fuera por datos | Equipo de desarrollo del micro (06-nov) |
| `minsalud_sandbox.postman_collection.json` | Colección del **sandbox del Ministerio** (IHCE): token Entra ID y todas las operaciones FHIR | Equipo de Interoperabilidad |
| `siifa_integrador.postman_collection.json` | Colección del Integrador SIIFA (contratos, facturas, glosas, devoluciones, pagos) | `docs/postman/` del repo |
| `ejemplos_reales/HT_<id>/*.json` | **Llamadas reales ejecutadas** (request + response + validaciones) de cada TC: la mejor referencia de la firma que funciona hoy | `output/` de las corridas finales |

## RDA – Proxies Apigee QA

Base: `https://api.labsura.com/interoperability/v1` · Header obligatorio: `x-apikey` · `Content-Type: application/json`
(En el OpenAPI, el server de producción es `https://api.sura.co/interoperability/v1/medication`).

| HT | Método y ruta | Llave | Body | Respuesta OK | Ejemplo real |
|---|---|---|---|---|---|
| 1242680 Recepción | `POST /addressing/medications` | `RDA_APIKEY_RECEPCION` | **Bundle** `collection` con el MedicationRequestAddressing y sus referencias (un recurso suelto da 400) | 201; queda como recurso Bundle en el store FHIR | `ejemplos_reales/HT_1242680/` |
| 1242681 Envío al Ministerio | `POST /medication/addressing` | `RDA_APIKEY_MINSALUD` | MedicationRequest perfil `MedicationRequestAddressing` (plantilla `data/rda_direccionamiento_desacoplado.json`) | 201 con el id del Ministerio; un duplicado da 409 | `ejemplos_reales/HT_1242681/` |
| 1242682 Consultar RDA | `POST /composition/prescripcion` | `RDA_APIKEY_MINSALUD` | `Parameters`: eapb, authoredOn, identifier, lastUpdated, reason | 200 con un Bundle searchset | `ejemplos_reales/HT_1242682/` |
| 1242683 Detalle RDA | `GET /composition/{id}/document` | `RDA_APIKEY_MINSALUD` | — | 200 con un Bundle document (Composition, Patient, Practitioner, Organization…) | `ejemplos_reales/HT_1242683/` |
| 1242690 Token Entra ID | (sin servicio expuesto) | — | — | Apigee lo resuelve; un `Authorization: Bearer` falso igual da 200 | `ejemplos_reales/HT_1242690/` |

**Contrato de errores** (OpenAPI): 400, 401 (`Authentication-001`), 404, 405 (`FORMAT-003`), 415 (`FORMAT-004`), 429, 500, 503, 504.
Formato: `{"errors":[{"id","type","message","detail","fields"}]}`. El proxy valida **primero el Content-Type (415) y luego el método (405)**.

**Reglas de los datos:**
- El Ministerio detecta duplicados por medicamento + paciente + farmacia + EAPB + `authoredOn` + `validityPeriod.end` (409). Hay que cambiar las fechas en cada corrida.
- El micro deduplica por `id` + `meta.versionId`. Hay que usar uuid nuevos.

## RDA – Ministerio (sandbox IHCE), detrás de los proxies

Base `https://sandbox.ihcecol.gov.co/ihce` · Headers `Ocp-Apim-Subscription-Key` + `Authorization: Bearer` (token Entra ID con `client_credentials`, scope `api://ca9a5155-…/.default`).

| Operación | Método y ruta |
|---|---|
| Token | `POST https://login.microsoftonline.com/{tenantid}/oauth2/v2.0/token` |
| Consultar prescripciones EAPB | `POST /MedicationRequest/$consultar-prescripciones-eapb` |
| Consultar RDA con prescripción | `POST /Composition/$consultar-rda-con-prescripcion-eapb` (lo que llama el proxy 1242682) |
| Documento del RDA | `GET /Composition/{id}/$document` (lo que llama el proxy 1242683) |
| Enviar direccionamiento | `POST /MedicationRequest/$enviar-direccionamiento` (acoplado y desacoplado; proxy 1242681) |
| Consultar direccionamiento GF | `POST /MedicationRequest/$consultar-direccionamiento-gf` |
| Programación | `POST /MedicationRequest/$enviar-programacion` · `$consultar-programacion-gf` |
| Dispensación | `POST /MedicationDispense/$enviar-dispensacion` · `$consultar-dispensacion-gf` / `-paciente` / `-eapb` |
| Anulaciones | `PUT /MedicationRequest/{id}/$anular-direccionamiento` · `$anular-programacion` · `PUT /MedicationDispense/{id}/$anular-dispensacion` |
| Navegación | `GET /MedicationRequest/{id}/$revinclude` · `GET /MedicationDispense/{id}/$everything` |

Oráculo del perfil: `https://vulcano.ihcecol.gov.co/StructureDefinition-MedicationRequestAddressing.json`.

## RDA – Google Cloud (QA)

| Servicio | Firma |
|---|---|
| FHIR store | `https://healthcare.googleapis.com/v1/projects/gcp-relevant-ws1-interoper-qa/locations/us-east1/datasets/gcp-relevant-ws1-dataproviders-de-qa-ok/fhirStores/gcp-relevant-ws1-RDAMedicamentos-R4/fhir/<Recurso>[/<id>]`, `Authorization: Bearer $(gcloud auth print-access-token)`, `Content-Type: application/fhir+json` |
| Pub/Sub | `POST https://pubsub.googleapis.com/v1/projects/gcp-relevant-ws1-interoper-qa/topics/rda-fhir-medication-routing:publish` con `{"messages":[{"data":"<base64>","attributes":{…}}]}` (ver `e2e_pubsub_rda.py` para los atributos exactos) |
| Logs del micro | `kubectl logs deployment/rda-medications-ms -n interoperabilidad -c relevant-microservices --since=1h` |

## SIIFA – Integrador (`api.labsura.com`, header `x-apikey` = `SURA_APIKEY_LAB`; dev con VPN = `SURA_APIKEY_DEV`)

Colección completa: `siifa_integrador.postman_collection.json` (50 operaciones). Las más usadas por QA:

| Uso | Método y ruta |
|---|---|
| Drenar pagos (asíncrono, devuelve jobId) | `POST /siifaintegrador/v1/integradores-facturas-pagos/facturas/pagos?process=payment\|paymentstatus&segment=ARL` (sin body) |
| Drenar devoluciones | `POST /siifaintegrador/v1/integradores-facturas-devoluciones/facturas/proceso?process=…` |
| Drenar glosas | `POST /siifaintegrador/v1/integradores-glosas/facturas/proceso?proceso=glosa` |
| Procesos de contratos | `POST /api/siifa-integrator/v1/jobs/start-process?process=ariba` |
| Contratos por origen | `GET /api/siifa/v1/ariba/contratos` · `/api/siifa/v1/convenios/contratos` · `/siifaintegrador/v1/ohi/contratos?dias=3` |
| Facturas y radicados | `GET /siifaintegrador/v1/facturas` · `POST/GET /siifaintegrador/v1/facturas-radicadas` |
| Pagos | `GET/POST /siifaintegrador/v1/facturas-pagos` · `POST /siifaintegrador/v1/facturas-pagos-estados` |

Además: RabbitMQ CloudAMQP (vhost `siifa`, usuario `qa_usr`, `RABBIT_PASS`), Postgres `db-siifa-integrador` (`35.185.27.40:5432`, `BD_PASS`)
y Cosmos Mongo `procesadorRipsDB`. Topología de colas en `handoff/memoria/topologia_rabbitmq_pagos_siifa.md`.

## Variables y de dónde salen

| Variable | Usada en | Dueño a quien pedirla |
|---|---|---|
| `RDA_APIKEY_RECEPCION` | Proxy 1242680 | Equipo de desarrollo de Apigee RDA |
| `RDA_APIKEY_MINSALUD` | Proxies 1242681/82/83 | Equipo de desarrollo de Apigee RDA |
| Credenciales del sandbox del Ministerio (`clientid`, `clientsecret`, `tenantid`, `APIMsubsKey`) | Colección del Ministerio (solo para pruebas directas, sin pasar por Apigee) | Equipo de Interoperabilidad |
| `SURA_APIKEY_LAB` / `SURA_APIKEY_DEV` | Integrador SIIFA | Equipo SIIFA |
| `BD_PASS`, `RABBIT_PASS` | Postgres y RabbitMQ SIIFA | Equipo SIIFA |
| `SIIFA_OHI_USER` / `SIIFA_OHI_PASS` | e2e de OHI | Equipo SIIFA |
| `AZURE_DEVOPS_PAT` | ADO | Lo creas tú |
