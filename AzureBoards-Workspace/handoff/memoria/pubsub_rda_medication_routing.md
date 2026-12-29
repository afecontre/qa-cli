---
name: pubsub-rda-medication-routing
description: "Topología Pub/Sub de HT 1242637 (rda-medications-ms): tópico/suscripción reales, el FHIR store RDAMedicamentos-R4 NO publica; TCs 1258872/73/74 CERRADOS 2026-11-05 con log"
metadata:
  node_type: memory
  type: project
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-05T20:36:05.258Z
---

Revisado 2026-11-04 (proyecto gcp-relevant-ws1-interoper-qa):
- FHIR store `gcp-relevant-ws1-RDAMedicamentos-R4` NO tiene `notificationConfigs` → Healthcare API no publica nada al crear MedicationRequest, contradiciendo el criterio de HT 1242637/1242680 ("Healthcare API publica automáticamente"). **Confirmado por el dev 2026-11-05:** por ahora se publica directo en Pub/Sub; la notificación de Healthcare API NO es alcance. Publicar directo al tópico es el método válido, no una simulación.
- Tópico `rda-fhir-medication-routing` → suscripción `rda-fhir-medication-routing-sub` (pull, ackDeadline 10s, sin dead-letter). Fallos: `rda-fhir-medication-routing-failed` / `-failed-sub`.
- Permisos de afcontreras@sura.com.co: SÍ pubsub publish/consume/get y Cloud Monitoring (timeSeries). Logs: Forbidden el 2026-11-04, de nuevo accesibles vía kubectl el 2026-11-05 (ver [[kubectl-gke-interoperabilidad-qa]]).

**How to apply:** el ACK se verifica con Monitoring (ack_message_count sube, num_undelivered_messages vuelve a 0); el log se captura en vivo con kubectl logs -f durante la corrida (si el pod reinicia se pierde el log previo). No hacer pull con la cuenta de Andrés sobre la sub del ms (le roba los mensajes). Script: `e2e_pubsub_rda.py` (+ `--espera N`).

**Cierre 2026-11-05** (output/HT_1242637/20261105_141001): los 3 TCs PASA con log y quedaron **Cerrado** (adjuntos xlsx v2 + log txt + comentario). HT 1242637 se dejó en su estado por decisión de Andrés.
- 1258873 (JSON malo): ERROR BusinessException, publica en -failed, notifica SaludWeb outcome=UNPROCESSABLE, ACK.
- 1258874 (Patient): "Event discarded" en INFO, sin -failed ni notificación a SaludWeb → observación a confirmar con el equipo.
- Hallazgo downstream (no bug aún, Andrés debe analizar): tras normalizar el válido, Composition al Gobierno da 400 TECH-001 (eapb=EPS010, CC 1037600201) → revisar en HT 1242639/1281924.

Relacionado: [[e2e-fhir-direccionamiento-rda]]
