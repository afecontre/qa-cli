---
name: gate-pruebas-en-pipeline-ohi-definicion
description: "Gate 'Validar PruebasEnPipeL' no_cumple por build 1198228 (pagos-ms): el job Serenity corre el repo end_to_end-pa (OHI UI) y falla porque OHI UAT ya no devuelve registros para 'CC_' en el LOV Definición"
metadata:
  node_type: memory
  type: project
  originSessionId: 2553e797-98df-414b-baa8-094f5dfeee27
  modified: 2026-11-13T17:15:59.545Z
---

El pipeline `1270-siifa_microintegrador_pagos-ms` (def 9235) ejecuta en su job "Pruebas de service (Serenity)" el repo **`1270-siifa_pruebas_end_to_end-pa`** (UI OHI, WebRunner), no pruebas de pagos.

Caso 2026-10-20: build 1198228 (rama release/Q5-3-QAfacturaSiifa1236962) falló 5/5 reintentos en `FillOhiProviderForm` → LOV "Definición" (FLEXCODE_SYSTEM): tras escribir "CC_", OHI UAT responde **"No se encontraron registros para el dato ingresado"** (screenshot del reporte Serenity). Mismo commit e2e d40ab83 pasó en build 1197318 (2026-10-16). Causa = datos/configuración de OHI UAT, no código. Re-ejecutado 2026-10-22: sigue fallando 5/5 con el mismo AssertionError (aún sin corregir el dato); el validador (build 1210845) reportó no_cumple por eso.

**Caso 2026-11-13 (otra causa):** builds 1218941 (06-nov) y 1219576 (13-nov) de def 9235 fallan 5/5 con `ElementClickInterceptedException` en el LOV "Agrupador del Contrato" (id flexcodes-lov__agrupadorescontrato), tapado por un `<span>`; Chrome 114 en el agente. El `SessionNotCreatedException` de la consola es secundario: la causa está en el artifact GradleTestReport. Último verde: 1211721 (30-oct). Causa del overlay sin verificar: falta ver el screenshot de SerenityVisualTestsReport. El validador solo evalúa el último build de cada pipeline.

**Why:** el usuario fijó explícitamente "CC_" como texto de búsqueda (ver [[gate-automatizacion-pruebas-pa]]); no cambiarlo a ciegas.
**How to apply:** pedir a Andrés revisar manualmente en OHI UAT (Crear Prestador Jurídico → Definición) qué valores existen hoy; con eso ajustar el texto o restaurar los códigos CC_*_PROPIO, y re-ejecutar el pipeline. Los screenshots del fallo salen del artifact `SerenityVisualTestsReport` del build. Ojo: el log del task imprime usuario y clave OHI en claro en la línea de comando de gradlew.
