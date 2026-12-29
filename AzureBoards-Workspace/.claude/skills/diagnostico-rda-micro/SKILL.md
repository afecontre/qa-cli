---
name: diagnostico-rda-micro
description: Diagnostica el flujo del microservicio rda-medications-ms en QA (logs kubectl, publicación en Pub/Sub, consulta del Composition, proxies Apigee). Usar cuando haya que re-probar el 400 del Composition, reproducir un caso en vivo o revisar si cambió el despliegue.
---

# Diagnóstico del micro RDA

1. Prepara el entorno:
   - refresca el PATH (Machine+User);
   - genera el token: `$env:GCP_TOKEN = & "$env:LOCALAPPDATA\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" auth print-access-token`.
   - Si falla con "Reauthentication failed", pide a Andrés `gcloud auth login`.
2. Estado del despliegue:
   - `kubectl get deployment rda-medications-ms -n interoperabilidad -o jsonpath="{.spec.template.spec.containers[*].image}"`;
   - `kubectl get pods -n interoperabilidad`.
   - Compara contra la última imagen conocida (`Beta-Estable-4f438d5…` al 2026-11-11).
3. Re-prueba del Composition: `python handoff/herramientas_sesion/probar_recurso_luis.py 60`.
   - Publica el recurso de referencia en Pub/Sub con id y versionId nuevos y captura el log.
   - Busca `Consulting prescription composition` y luego `Composition request failed: status=…` o `Prescription composition resolved`.
4. Lectura del log:
   - normalización: `Normalization warning (optional)` / `Normalization error (mandatory)` / `failed normalization, publishing to failed topic`;
   - el flujo sigue a `addressing data extracted` → `Consulting prescription composition` → resolución → envío.
5. Contraste por proxy, para aislar si el problema es la credencial o el body:
   - con `RDA_APIKEY_MINSALUD`: `POST https://api.labsura.com/interoperability/v1/composition/prescripcion` con el mismo body del micro;
   - el body lo arma `HealthcareFhirGatewayTransform.buildPayload` (eapb, authoredOn, identifier, lastUpdated, reason).
6. No leas secretos del pod salvo que Andrés lo autorice explícitamente para esa prueba. Nunca los imprimas ni los guardes.
7. Reporta con una tabla (qué se probó, resultado, qué descarta) y sin afirmar causas no confirmadas.
