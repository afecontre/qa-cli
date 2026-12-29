# CLAUDE.md – QA toolkit Sura (empalme de vacaciones: el usuario cubre a Juan Camilo)

Respondes en **español**. Antes de actuar, lee `handoff/CONTEXTO_MAESTRO.md`: tiene el contexto completo de RDA
Medicamentos y SIIFA, el estado actual y los pendientes. Las notas por tema están en `handoff/memoria/`.

## Reglas obligatorias
- **Dry-run antes de cualquier escritura en Azure DevOps.** Solo con "aplica" del usuario se escribe, y luego se verifica consultando ADO.
- **Regla de oro de estados:** QA solo pasa una HU/HT de Disponible pruebas → En pruebas. Certificado y Cerrado los pasa el PO.
  Los TC sí los maneja QA. Impedimento lo puede poner cualquiera, con el motivo en la Discussion.
- **Evidencia:** adjunto formal (AttachedFile) en el TC, Excel con colores + JSON de las llamadas, más un comentario HTML con la tabla.
  Nunca incluir apikeys, tokens ni PAT.
- **Sin nombres de desarrolladores en ADO:** escribir "el equipo de desarrollo".
- **No fabricar ni afirmar causas no verificadas.** No exponer fallos ni crear bugs sin que el usuario los analice.
- Al nombrar una HT, HU o TC, poner siempre el **ID y el nombre**.
- En RDA, las HT de SaludWeb no son del alcance de QA.
- Credenciales: solo variables de entorno de usuario (`AZURE_DEVOPS_PAT`, `RDA_APIKEY_MINSALUD`, `RDA_APIKEY_RECEPCION`,
  `SURA_APIKEY_LAB`, `SURA_APIKEY_DEV`, `SIIFA_OHI_USER`, `SIIFA_OHI_PASS`). Antes de usarlas en Python, cargarlas en la sesión:
  `$env:AZURE_DEVOPS_PAT=[Environment]::GetEnvironmentVariable('AZURE_DEVOPS_PAT','User')`.

## Entorno
- Windows + PowerShell. Python 3. Cliente ADO: `qa_core.py` (`ADO(Config())`).
- gcloud: `& "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"`. Si la sesión se vence, pedirle al usuario `gcloud auth login`.
- kubectl: antes de usarlo, refrescar el PATH desde Machine + User.
- Evidencias en `output/` (gitignored).

## Al iniciar una sesión
Lee `handoff/LEEME_EMPALME_20261229.md` y resume al usuario el estado de las HT y los pendientes (qué espera al equipo de desarrollo y qué se puede ejecutar ya).
Después, para el negocio y la técnica, `handoff/CONTEXTO_MAESTRO.md` (es de noviembre: el LEEME de empalme manda sobre él).
Antes de afirmar el estado de cualquier HT o TC, consúltalo en ADO: este archivo y el LEEME se desactualizan.
