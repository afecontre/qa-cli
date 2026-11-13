# Traspaso a un equipo nuevo – guía paso a paso

> Paquete creado el 2026-11-12 para continuar el trabajo de QA (RDA Medicamentos y SIIFA) en otro equipo o con otra cuenta de IA.

## Qué contiene

| Ruta | Qué es |
|---|---|
| `handoff/CONTEXTO_MAESTRO.md` | **El documento principal.** Usuario, reglas, negocio y técnica de RDA y SIIFA, estado al 11-nov, pendientes, recetas, credenciales (solo nombres) |
| `handoff/PROMPT_ARRANQUE.md` | Prompt para pegar como primer mensaje en cualquier IA (Claude, ChatGPT, Copilot, Gemini) |
| `handoff/memoria/` | Las 30 notas de memoria de Claude Code (una por tema). `MEMORY.md` es el índice |
| `handoff/restaurar_memoria.ps1` | Copia esas notas a la memoria de Claude Code del equipo nuevo |
| `handoff/herramientas_sesion/` | Scripts creados durante el trabajo: carga de evidencia, cierres, refinamiento de TC, impedimentos, re-pruebas. Todos usan **dry-run por defecto y `--aplicar`** |
| `handoff/mapas/` | Mapas visuales HTML de RDA y SIIFA (se abren en el navegador) |
| `handoff/contratos_api/` | **Firmas de las APIs:** `CATALOGO_APIS.md` (índice), OpenAPI de los proxies RDA, curls oficiales, Postman del Ministerio y de SIIFA, MedicationRequest de referencia y `ejemplos_reales/` con el request/response de cada TC |
| `CLAUDE.md` (raíz) | Instrucciones que Claude Code carga solo al abrir el repo |
| `.claude/skills/` | Skills propias: `daily-qa`, `ejecutar-ht-con-evidencia`, `refinar-casos-gherkin`, `diagnostico-rda-micro` |
| `.claude/agents/revisor-evidencia-ado.md` | Agente que revisa la evidencia antes de publicarla en ADO |
| `amaris-harness/` | Submódulo externo con más de 80 skills genéricas (testing-qa, daily-close, docs-writing…). No es propio |

## Pasos en el equipo nuevo

1. **Llevar el repo.** Copia la carpeta completa `C:\Sura\AzureBoards-Workspace`, idealmente en la misma ruta. Si usas git:
   ```powershell
   git clone <repo> C:\Sura\AzureBoards-Workspace
   cd C:\Sura\AzureBoards-Workspace
   git submodule update --init
   ```
   ⚠️ `output/`, `config.json` y `set_env.ps1` **no están en git**. Si quieres conservar las evidencias y tu config, cópialos aparte por un canal de la empresa.

2. **Instalar las herramientas:**
   - Python 3: `pip install -r requirements.txt openpyxl pymongo`
   - Google Cloud SDK (gcloud) + `gke-gcloud-auth-plugin`, y kubectl (se puede instalar sin permisos de admin)
   - Claude Code (CLI o extensión de VS Code)

3. **Configuración personal:**
   ```powershell
   cp config.json.example config.json        # organization SuraColombia, project Gerencia_Tecnologia, tu email
   cp set_env.ps1.example set_env.ps1        # pon tus valores; o usa variables de usuario:
   [Environment]::SetEnvironmentVariable('AZURE_DEVOPS_PAT','<valor>','User')
   ```
   Las variables están listadas en `CONTEXTO_MAESTRO.md` §7. El PAT necesita los scopes Work Items RW, Test Management RW, Build Read y Code Read.

4. **Accesos GCP:**
   ```powershell
   & "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" auth login
   gcloud container clusters get-credentials gke-interoperabilidad-qa --region us-east1 --project gcp-relevant-ws1-interoper-qa
   ```
   Para leer logs (`pods/log`) hace falta el permiso `container.pods.getLogs` en el proyecto. Si no lo tienes, pídelo.

5. **Restaurar la memoria de Claude Code:**
   ```powershell
   .\handoff\restaurar_memoria.ps1
   ```

6. **Verificar:**
   ```powershell
   py qa.py verificar
   ```

7. **Arrancar la IA:**
   - **Claude Code en el repo:** basta con abrirlo. Lee `CLAUDE.md` y la memoria, y tiene las skills.
     Primer mensaje sugerido: *"Lee handoff/CONTEXTO_MAESTRO.md y recuérdame los pendientes."*
   - **Otra IA:** pega `handoff/PROMPT_ARRANQUE.md` y adjunta `handoff/CONTEXTO_MAESTRO.md`.

## Permisos a solicitar si cambia el usuario corporativo

| Sistema | Qué pedir | Para qué |
|---|---|---|
| Azure DevOps (`SuraColombia/Gerencia_Tecnologia`) | Nivel de acceso **Basic + Test Plans**; miembro (Contributor) de los equipos SIIFA y RDA/Interoperabilidad | Editar HT/TC, crear planes de pruebas y suites |
| Azure DevOps – Area Paths | Escritura en las áreas de SIIFA, RDA y `Sostenibilidad\PlataformaDigital` (esta última ya faltaba con el usuario anterior) | Crear y editar TC bajo esas áreas |
| Azure DevOps – PAT | Que la política de la organización permita crear PAT con Work Items RW, Test Management RW, Build Read y Code Read | Scripts (`qa_core.py`) |
| Azure DevOps – Repos/Pipelines | Lectura de repos y pipelines de SIIFA (pagos-ms, automatización) | Gates de Excelencia Técnica y PruebasEnPipeline |
| GCP `gcp-relevant-ws1-interoper-qa` | Kubernetes Engine Viewer + `container.pods.getLogs` en el namespace `interoperabilidad` | Logs del micro con kubectl |
| GCP – Healthcare API | Lector de recursos FHIR del store (editor si hay que crear recursos de prueba) | Validar lo persistido en el store |
| GCP – Pub/Sub | Publisher en el tópico de medication routing; Viewer/Subscriber en las suscripciones | Publicar recursos de prueba y verificar el ruteo |
| Azure Portal (SIIFA) | Acceso al Cosmos `cosmos-procesarips-lab-eus-33d4` (Data Explorer) | Datos de prueba Mongo |
| VPN corporativa | Acceso con el usuario nuevo | `SURA_APIKEY_DEV`, `loginlab.sura.com` |
| OHI UAT / Ariba UAT | Usuario propio (si el actual es personal) | e2e de OHI/Ariba (`SIIFA_OHI_USER/PASS`) |

**No dependen del usuario** (se trasladan como variables de entorno, pedirlas al equipo dueño si se rotan): apikeys de Apigee
(`RDA_APIKEY_*`, `SURA_APIKEY_*`), Postgres `db-siifa-integrador` (`BD_PASS`), RabbitMQ CloudAMQP (`RABBIT_PASS`).

**Al cambiar de identidad, actualizar:**
- `config.json` → el email nuevo;
- la nota de memoria `identidad_ado_andres.md` → el UPN nuevo que muestre ADO;
- pedir al facilitador que reasigne las HT/TC abiertos al usuario nuevo (los scripts filtran por `AssignedTo`).

## Conectores y servicios

- **Azure DevOps:** se usa por API REST con el PAT, a través de `qa_core.py`. No hace falta ningún conector MCP.
- **GCP:** Healthcare API, Pub/Sub y GKE, con gcloud y kubectl.
- **Apigee QA:** HTTP con `x-apikey` (variables `RDA_APIKEY_*` y `SURA_APIKEY_*`).
- **RabbitMQ CloudAMQP, Postgres y Cosmos Mongo (SIIFA):** credenciales en las variables o en `set_env.ps1`.
- **Artifacts de claude.ai:** los mapas se publicaron en la cuenta original. En otra cuenta se vuelven a publicar desde `handoff/mapas/`.

## Seguridad

- Este paquete **no contiene secretos**: se revisó automáticamente contra los valores de las variables de entorno.
- Sí contiene **información interna de Sura**: endpoints, IDs de work items y datos de prueba del sandbox. No lo subas a un repositorio personal o público. Muévelo por canales de la empresa.
