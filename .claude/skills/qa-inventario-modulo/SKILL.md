---
name: qa-inventario-modulo
description: Arma el inventario de endpoints de un módulo (RDA o SIIFA) desde las colecciones Postman y el OpenAPI del repo, y lo cruza con la cobertura QA existente (catálogo de TC, scripts e2e, ejemplos reales) para ver los huecos. Sin red ni ADO. Usar al arrancar un módulo o proxy nuevo, o cuando Andrés pregunte "qué endpoints no tenemos cubiertos" o "qué hay de X".
---

# Inventario de un módulo (qa-module-analysis)

Equivale a `qa-module-analysis` del qa-framework, adaptado a API (aquí no hay UI que explorar).

## 1. Si llega una colección o un contrato nuevo
- Guárdalo en `handoff/contratos_api/` **sin secretos**. `importar_postman.py` ya quita `x-apikey`, `Authorization` y `Cookie`, pero hay que revisar también los bodies y las variables de la colección.
- Actualiza la tabla de `handoff/contratos_api/CATALOGO_APIS.md` (archivo, qué es, origen).

## 2. Generar el inventario (solo lee archivos)

```powershell
py inventario_modulo.py --filtro contratos        # o composition, glosas, facturas, pagos...
py inventario_modulo.py --coleccion ruta\nueva.postman_collection.json
```

Salida en `output/inventario/<filtro>_<ts>/`: `inventario.xlsx`, `inventario.json` e `inventario.md`.
Estados: **Con TC catalogado** (está en `tcs_catalog.json` o `endpoints_catalog.json`), **Con script e2e**, **Solo ejemplo real** y **Sin cobertura**.

## 3. Interpretar con cuidado
- La coincidencia es **por ruta**: los parámetros y los IDs se tratan como comodín. No distingue el método.
- La ruta del backend (`/api/siifa/...`) y la del proxy Apigee (`/siifaintegrador/...`) son capas distintas. Que una tenga cobertura no cubre a la otra.
- La colección `minsalud_sandbox` es del **Ministerio**. Esos endpoints se prueban a través de nuestros proxies, no directo.
- "Sin cobertura" no significa "falta probar": puede estar fuera del alcance del sprint. Crúzalo con `qa-analisis-sprint` antes de proponer TC.

## 4. Siguiente paso
- Endpoint en alcance y sin cobertura → diseñar TC con `refinar-casos-gherkin` o `qa-cli.py` (dry-run), y catalogarlo con `catalogar_tc.py`.
- Se reporta con ID + nombre de la HT dueña del endpoint, si se conoce.
