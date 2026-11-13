---
name: paquete-traspaso-equipo-nuevo
description: "Paquete de traspaso sin secretos en C:\\Sura\\TRASPASO_QA_2026-11-12 (+ .zip); es una foto del 12-nov, regenerarlo antes de la mudanza real"
metadata:
  node_type: memory
  type: project
  originSessionId: bceb10fd-b9f1-4511-814f-62aa7640ebee
  modified: 2026-11-12T18:54:50.124Z
---

El 2026-11-12 se armó el paquete de traspaso en `C:\Sura\TRASPASO_QA_2026-11-12\` (+ `.zip`, 8,6 MB): el workspace sin `.git`/`set_env.ps1`/`config.json`/`settings.local.json`, con los secretos de `output/` redactados como `***` y `00_LEEME_PRIMERO.md` con el paso a paso. Los contratos de APIs quedaron en `handoff/contratos_api/` (también en el repo).

Andrés aclaró que **sigue trabajando en este mismo equipo, con los mismos usuarios y cuentas**. El paquete es solo un respaldo para cuando cambie de equipo.

**Why:** el paquete es una foto del 12-nov; todo lo que se avance después no está en él.
**How to apply:** cuando Andrés diga que ya va a cambiar de equipo, regenerar el paquete (misma receta: robocopy con exclusiones + redacción + escaneo de texto y xlsx) y sincronizar `handoff/memoria/` con la memoria actual. Pendiente que él no ha decidido: reemplazar el `x-apikey` real que sigue en `docs/postman/SIIFAIntegrador-1.0.postman_collection.json` del repo original. Relacionado: [[pendientes-rda-abiertos]]
