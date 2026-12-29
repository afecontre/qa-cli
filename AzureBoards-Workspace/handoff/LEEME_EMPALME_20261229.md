# Empalme QA RDA Medicamentos - estado al 2026-12-29

> Para: el QA que cubre las vacaciones de Juan Camilo. Rama de trabajo: `handoff/qa-vacaciones-2026-12` (sale de `main`; trabaja desde ella).
> Este documento **actualiza** los de noviembre (`CONTEXTO_MAESTRO.md`, `README_TRASPASO.md`, `PROMPT_ARRANQUE.md`). Léelos después de este: explican el negocio y la técnica; este dice dónde quedó todo.

## 1. Reglas que no se negocian

1. **Dry-run antes de escribir en Azure DevOps (ADO).** Todos los scripts de `handoff/herramientas_sesion/` corren en dry-run y solo escriben con `--aplicar`. Después de aplicar, verifica en ADO (estado + adjuntos + comentario).
2. **Estados:** QA solo pasa una HT de *Disponible pruebas* a *En pruebas*. *Certificado* y *Cerrado* los pasa el PO. Los TC sí los maneja QA.
3. **Evidencia de un TC:** adjuntos (Excel con colores + JSON) y un comentario HTML con la tabla de validaciones. TC 100 % en español (Gherkin: Dado / Cuando / Entonces / Y).
4. **Nada de claves** en ADO, en archivos, en commits ni en chats: ni apikeys, ni tokens, ni PAT. Las credenciales son variables de entorno de usuario (solo los **nombres**, abajo).
5. **Sin nombres de desarrolladores en ADO**: "el equipo de desarrollo", "el equipo de interoperabilidad". Los nombres solo en documentos internos como el txt de dudas.
6. **No afirmar lo que no se verificó.** Si no abriste el objeto o no viste el log, no marques PASA. (Nos pasó con el TC 1259023: ver §3.)
7. **No crear bugs ni exponer fallos** sin analizarlos con tu líder de QA.
8. Cada HT, HU o TC se nombra con **ID y nombre completo**. Las HT de SaludWeb no son de QA.
9. El cluster (GKE) lo usamos **solo en lectura**. El cambio de la URL del Ministerio en el Deployment del micro lo hace quien tenga permiso de despliegue.

## 2. Acceso y entorno

| Qué | Cómo |
|---|---|
| ADO | Variable de usuario `AZURE_DEVOPS_PAT`. Cliente: `qa_core.py` (`ADO(Config())`). Org SuraColombia, proyecto Gerencia_Tecnologia. |
| Credenciales (solo nombres) | `AZURE_DEVOPS_PAT`, `RDA_APIKEY_MINSALUD`, `RDA_APIKEY_RECEPCION`, `SURA_APIKEY_LAB`, `SURA_APIKEY_DEV`, `SIIFA_OHI_USER`, `SIIFA_OHI_PASS`. Pídelas por el canal seguro del equipo. |
| GCP / Pub/Sub / kubectl | `gcloud auth login` (la sesión caduca; si ves "Reauthentication failed", repítelo). Proyecto `gcp-relevant-ws1-interoper-qa`, namespace `interoperabilidad`, contenedor `relevant-microservices`. Los logs salen en **UTC** (Colombia = UTC-5). |
| Python | Python 3. Los scripts se corren desde la raíz del workspace: `py handoff\herramientas_sesion\<script>.py [--aplicar]`. |
| Evidencias locales | `output/` y `paquete_vicent/output/` están en `.gitignore`: **no están en esta rama**. La evidencia oficial son los adjuntos de cada TC en ADO. |
| Simulador del Ministerio (mock) | Repo aparte: `https://github.com/Camilo95VP/Mocks-Gobierno-SURA.git` (despliega solo en Vercel al hacer push a `main`). Escenarios y uso en su README. El token de administración **no** está en el repo: pídeselo a Juan Camilo. |
| Corredor de casos | `paquete_vicent/04_casos_bundle.py --ejecutar --caso <nombre> --espera N` (necesita `GCP_TOKEN` = `gcloud auth print-access-token`). **Antes de publicar** verifica a qué URL apunta el pod y que haya un solo pod `rda-medications` 2/2. |

**Trampas de ADO:** hay reglas ocultas de transición. `Impedimento -> En pruebas` directo da HTTP 400: el camino que funciona es `Impedimento -> Disponible pruebas -> En pruebas`. Los scripts deben revisar el booleano de `set_estado`.

## 3. Estado de las HT del frente (2026-12-29)

**En pruebas, con todos sus TC cerrados (listas para que las reporte el PO):**
- HT 1242647 - HT - Identificar y Procesar Mensajes de Error y Notificarlos Vía Rabbit
- HT 1242648 - HT - Implementar reenvío de datos para errores 5xx
- HT 1242767 - HT - Ajuste a envio de errores a Gestor de errores para DeadLetter (criterios ajustados el 29-dic: quedaron 2 escenarios; el de 5xx a la DLQ se eliminó)

**En Impedimento: esperan respuestas del equipo de desarrollo** (el Bug 1362871 ya está Cerrado y no bloquea):

| HT | Qué falta |
|---|---|
| HT 1309756 - Implementación de envío de respuesta a SaludWeb | (1) Contrato del mensaje de respuesta y forma de ver el mensaje en la cola de RabbitMQ. (2) Cómo simular RabbitMQ caído. (3) El err-000 del Ministerio real. |
| HT 1242766 - Flujo de Reporte de No Direccionamiento en el Store Intermedio FHIR | (1) Cómo se ve "enviado acoplado/desacoplado" en el mensaje a SaludWeb. (2) Dónde se verifica la persistencia en el Healthcare API. (3) Código del catálogo para "Paciente cambió de EPS". (4) Cómo se envía un No Direccionamiento por la vía que devuelve el HTTP 4XX. |

La HT 1242768 (Estabilización flujo en desarrollo) **no es de QA**.

**Por ejecutar:** HT 1242763 - Implementar un sistema de logging estructurado (estaba en Disponible pruebas con 3 TC en New; confirma su estado en ADO).

## 4. Hallazgos abiertos que debes conocer

- **Objeto de la DLQ:** el objeto del bucket de deadletter trae el error y el id del recurso (`metadata.bundleId`), pero **no el MedicationRequest original**. El TC 1259023 quedó Cerrado con un comentario de corrección del 29-dic y una pregunta pendiente al desarrollo (duda 10 a del txt).
- **TC 1363401 (HT 1309756):** con un 400 el micro publica a SaludWeb con `status=FAILED` y el `addressingId` correcto, pero el log no muestra el cuerpo del mensaje (no se puede verificar la "descripción del error"). Su ejemplo 2 (falla persistente tras agotar reintentos) contradice al TC 1258904 (no se notifica a SaludWeb): es decisión del analista o PO.
- **Servicio real:** sigue respondiendo `400 err-000` ("Los recursos: Composition/<id>. No tienen 'identifier' y/o 'display'") cuando el Composition viene sin `identifier.value`. El desarrollo lo está revisando.
- **Escenario no ejecutado:** "falla dos pasadas del reintento y pasa a la tercera" (`envio-503-8-luego-ok` del mock) necesita un recurso en el store con el contador en 0.
- **Diseño observado de errores:** 4xx de negocio -> objeto en el bucket + notificación FAILED a SaludWeb. 5xx/timeout -> 4 envíos (1 + 3 reintentos), sin notificación, registro PENDING en el gestor de reintentos y reproceso cuando el recurso está en el store (SENT); si no está, el contador sube y a los 3 queda FAILED. Los errores 5xx **no** generan objeto en el bucket. La API del gestor de reintentos (`POST .../scheduler-retries`, con `x-apikey` y cuerpo vacío `--data ''`) dispara la pasada sin esperar: pídele la clave al desarrollo, no está documentada aquí.

## 5. Dónde está cada cosa

| Qué buscas | Archivo |
|---|---|
| Todas las dudas abiertas con el desarrollo (secciones 1-10 y estado final) | `handoff/dudas_equipo_desarrollo_20261218.txt` |
| Negocio y técnica de RDA y SIIFA (de noviembre) | `handoff/CONTEXTO_MAESTRO.md` |
| Mapa visual del flujo de direccionamiento | `handoff/mapas/mapa_rda_direccionamiento.html` (ábrelo en el navegador) |
| Notas por tema | `handoff/memoria/` |
| Scripts de la sesión (cierres, refinamientos, impedimentos, re-pruebas) | `handoff/herramientas_sesion/` (los del 28 y 29-dic son los más recientes) |
| Plantillas útiles | `cierre_tc_1259025_20261229.py` (cierre con evidencia), `ht_1242767_criterios_nuevos_20261229.py` (refinar + cerrar + levantar impedimento), `correccion_tc_1259023_20261229.py` (comentario de corrección) |
| Contratos y curls de las APIs | `handoff/contratos_api/` |

## 6. Primeros pasos sugeridos

1. Lee las reglas (§1) y el estado (§3).
2. `gcloud auth login`, carga las variables de entorno y prueba un dry-run de cualquier script en solo lectura.
3. Revisa en ADO las HT 1242766 y 1309756: ¿el desarrollo respondió? Las dudas están en el txt; si hay respuesta, retoma los TC pendientes.
4. Ejecuta la HT 1242763 si sigue en Disponible pruebas.
5. Cualquier duda sobre un hallazgo (§4), antes de escribir en ADO, consúltala con Juan Camilo.
