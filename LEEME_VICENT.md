# Pruebas RDA Medicamentos en QA: guía para ejecutar y devolver los logs

Para quien lo ejecute (equipo de desarrollo, o QA con acceso a GCP). Son scripts que publican mensajes de prueba en Pub/Sub y guardan
el log de `rda-medications-ms`. Todo corre en **QA** (`gcp-relevant-ws1-interoper-qa`). No escriben en Azure DevOps ni en el Healthcare API:
solo **publican en el tópico `rda-fhir-medication-routing`**, consultan métricas y leen logs.

## Requisitos (una sola vez)
- Python 3.10+, Google Cloud SDK (`gcloud`) y `kubectl` con el plugin `gke-gcloud-auth-plugin`.
- Sesión: `gcloud auth login` con el usuario propio, y VPN si aplica.
- Permisos: leer logs del namespace `interoperabilidad` y publicar en el tópico (para el paso 2 también leer métricas de Cloud Monitoring).

## Pasos (en PowerShell, dentro de esta carpeta)
Si se abrió una ventana de `cmd` (el prompt termina en `>` y no dice `PS`), escribir primero:
`powershell -NoExit -ExecutionPolicy Bypass`
Si aun así bloquea los scripts: `Unblock-File .\*.ps1` (cada comando en su propia línea). El prompt debe empezar con `PS`.

| # | Comando | Qué prueba | Demora |
|---|---------|-----------|--------|
| 0 | `. .\00_preparar.ps1`  ← **con el punto inicial** | Verifica Python, gcloud y kubectl y deja `GCP_TOKEN` en la ventana. No imprime el token. | 1 min |
| 1 | `py 01_flujo_completo.py` | Un mensaje de referencia recorre todo el flujo (camino feliz): **HT 1242639** Composition, **HT 1242640** Patient, **HT 1242643** Practitioner, **HT 1282949** Encounter y **HT 1242646** construir y enviar desacoplado. | ~2 min |
| 4 | `py 04_casos_bundle.py --ejecutar` | 3 casos: **TC 1258891** (Bundle sin Practitioner, paciente CC 1037594346), **TC 1258886 ejemplo 1** (IPS encontrada, gestor faltante) y un mensaje **sin referencias gubernamentales** (comprueba que el ms las rellena). Sin `--ejecutar` solo muestra el plan. | ~3 min |
| 3 | `.\03_empaquetar.ps1` | Crea `resultados_rda_<fecha>.zip` con todo `output\`. **Siempre al final.** | segundos |

**Orden recomendado: 0 → 1 → 4 → 3.** Si el token vence (≈1 h), repetir el paso 0. Si `py` no se reconoce, usar `python`.

**Paso 2 (`02_organizacion_1242641.py`): no correrlo por ahora.** Con el paciente de referencia (CC 1037600201) su RDA solo acopla la EAPB; la IPS
y el gestor salen desacoplados, así que el escenario «exitoso» daría falla por los datos y no por el producto.

## Qué hay que devolver a QA
El ZIP del paso 3. Dentro, por cada prueba:
- `output\01_flujo_completo\<fecha>\`: `log_del_mensaje.txt` (**el más importante**), `log_completo.txt`, `publicacion.json` (messageId), `recurso_enviado.json`, `resumen.txt`.
- `output\04_casos_bundle\<fecha>\<caso>\`: lo mismo, más `lineas_clave.txt`; una carpeta por caso.

Si algo falla a medias, enviar igual la carpeta `output\` tal como quedó, junto con el mensaje de error que salió en pantalla.

## Cosas que conviene saber
- **Varios pods:** los scripts leen `deployment/rda-medications-ms`, que `kubectl` resuelve a un solo pod. Si `00_preparar.ps1` avisa que hay más de uno y el log sale vacío, el mensaje lo tomó otro pod: sacar el log de ese pod con `kubectl logs <pod> -n interoperabilidad -c relevant-microservices --since=10m > log.txt` y enviarlo con el `messageId` de `publicacion.json`.
- **Datos de prueba:** recurso de referencia del equipo de desarrollo (paciente CC 1037600201, EPS010, REPS 0500104259, NIT 860007336), con `id`, `versionId` y fecha de fin (`validityPeriod.end`) nuevos en cada corrida: el ms deduplica por id+versión y el Ministerio por medicamento+paciente+farmacia+EAPB+fechas.
- **El Gobierno:** cada caso envía un direccionamiento al Ministerio (sandbox). Si responde 400 por el id que debe garantizar SaludWeb, está fuera del alcance de estas HT.
- **No se guarda ni imprime** el token ni ninguna apikey. Si aparece alguna en un archivo de salida, avisar a QA antes de enviarlo.

## Pendientes que necesitan datos de desarrollo (no salen solo con estos scripts)
En QA no hay RDA existentes con estas formas (se revisaron 41 pacientes, EAPB EPS010, ene–jun 2026): se necesita cargar o preparar uno.
- Bundle **sin Patient**, **sin Encounter** o **sin ninguna Organization** (TC 1258882, 1303659, 1258885).
- Bundle con **las tres Organizations**, incluido un gestor farmacéutico con NIT (TC 1258884 y TC 1258886 ejemplo 2).
- Recurso del Bundle con **un campo obligatorio vacío**: Patient, Practitioner u Organization (TC 1258883, 1258892, 1324030).
- **Detalle del RDA que no se obtiene** (TC 1324031, 1337761, 1337762, 1303660).
- Patient del Bundle con **otro identificador** que el del mensaje (TC 1337760, escenario «no coinciden»).
