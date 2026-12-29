---
name: kubectl-gke-interoperabilidad-qa
description: "Cómo ver logs de los ms RDA (rda-medications-ms, etc.) en GKE QA de interoperabilidad; kubectl instalado sin admin"
metadata:
  node_type: memory
  type: reference
  originSessionId: 8baf49d6-e1e4-4281-87ad-d2bce4bb78db
  modified: 2026-10-30T16:35:43.484Z
---

- Clúster: `gke-interoperabilidad-qa`, región `us-east1`, proyecto `gcp-relevant-ws1-interoper-qa` (proyecto por defecto de gcloud).
- Namespace: `interoperabilidad`. El contenedor de la app se llama `relevant-microservices` (además de `istio-proxy`), no igual al deployment.
- Logs (Forbidden desde 2026-11-04, ver [[pubsub-rda-medication-routing]]): `kubectl logs -f deployment/rda-medications-ms -n interoperabilidad -c relevant-microservices`
- Andrés no tiene admin: `gcloud components install` falla (SDK en Program Files x86). kubectl se instaló con `winget --scope user`; gke-gcloud-auth-plugin.exe se bajó del manifest components-2.json a `%LOCALAPPDATA%\gke-auth-plugin` (en PATH de usuario).
- En PowerShell del agente hay que refrescar `$env:Path` desde Machine+User antes de llamar kubectl.

Relacionado: [[e2e-fhir-direccionamiento-rda]]
