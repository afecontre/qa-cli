# CLAUDE.md – QA toolkit Sura (Andrés Contreras)

Respondes en **español**. Antes de actuar, lee `handoff/CONTEXTO_MAESTRO.md`: tiene el contexto completo de RDA
Medicamentos y SIIFA, el estado actual y los pendientes. Las notas por tema están en `handoff/memoria/`.

## Reglas obligatorias
- **Dry-run antes de cualquier escritura en Azure DevOps.** Solo con "aplica" del usuario se escribe, y luego se verifica consultando ADO.
- **Regla de oro de estados:** QA solo pasa una HU/HT de Disponible pruebas → En pruebas. Certificado y Cerrado los pasa el PO.
  Los TC sí los maneja QA. Impedimento lo puede poner cualquiera, con el motivo en la Discussion.
- **Evidencia:** adjunto formal (AttachedFile) en el TC, Excel con colores + JSON de las llamadas, más un comentario HTML con la tabla.
  Nunca incluir apikeys, tokens ni PAT.
- **Sin nombres de desarrolladores en ADO:** escribir "el equipo de desarrollo".
- **No fabricar ni afirmar causas no verificadas.** No exponer fallos ni crear bugs sin que Andrés los analice.
- Al nombrar una HT, HU o TC, poner siempre el **ID y el nombre**.
- En RDA, las HT de SaludWeb no son del alcance de Andrés.
- Credenciales: solo variables de entorno de usuario (`AZURE_DEVOPS_PAT`, `RDA_APIKEY_MINSALUD`, `RDA_APIKEY_RECEPCION`,
  `SURA_APIKEY_LAB`, `SURA_APIKEY_DEV`, `SIIFA_OHI_USER`, `SIIFA_OHI_PASS`). Antes de usarlas en Python, cargarlas en la sesión:
  `$env:AZURE_DEVOPS_PAT=[Environment]::GetEnvironmentVariable('AZURE_DEVOPS_PAT','User')`.

## Entorno
- Windows + PowerShell. Python 3. Cliente ADO: `qa_core.py` (`ADO(Config())`).
- gcloud: `& "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"`. Si la sesión se vence, pedirle al usuario `gcloud auth login`.
- kubectl: antes de usarlo, refrescar el PATH desde Machine + User.
- Evidencias en `output/` (gitignored).

## Al iniciar una sesión
Recuérdale a Andrés los pendientes de `handoff/CONTEXTO_MAESTRO.md` §2.5, empezando por el **TC 1258876**.

## Memoria del proyecto (versionada)
La memoria aprendida está en `handoff/memoria/` y se carga sola para cualquier cuenta que abra este repo.
Índice (cada línea apunta a un archivo de `handoff/memoria/`; léelo cuando el tema aplique):

@handoff/memoria/MEMORY.md

- Skills del proyecto: `.claude/skills/` (daily-qa, ejecutar-ht-con-evidencia, refinar-casos-gherkin, diagnostico-rda-micro,
  qa-analisis-sprint, qa-cierre-sprint, qa-inventario-modulo).
  Ciclo del sprint: qa-inventario-modulo → qa-analisis-sprint → refinar-casos-gherkin → ejecutar-ht-con-evidencia → qa-cierre-sprint.
- Agente revisor: `.claude/agents/revisor-evidencia-ado.md` (usarlo antes de publicar evidencia).
- Agente investigador: `.claude/agents/qa-investigador.md` (aísla un fallo y devuelve evidencia; nunca escribe en ADO).
- Si aprendes algo nuevo en tu memoria local, súbelo al repo con `.\handoff\sincronizar_memoria.ps1` y commit.
- Opcional, para que la memoria quede también como memoria nativa en otro equipo: `.\handoff\restaurar_memoria.ps1`.
