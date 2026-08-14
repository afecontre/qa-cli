# Hallazgo técnico — Content-Type en GET sin body (Formato-002)

**Fecha:** 2026-07-23
**HT relacionada:** #1129599 (Ajustar Proxy Get Facturas)
**TC:** #1163442

## Síntoma

Al ejecutar TCs tipo GET sin body contra `api.labsura.com`, la respuesta era:

```json
{
  "errors": [{
    "id": "Formato-002",
    "type": "Error de Formato",
    "message": "El Json enviado no cumple con los requisitos de seguridad.",
    "detail": "Por favor revise el payload enviado teniendo en cuenta las buenas prácticas de seguridad"
  }]
}
```

El mismo request en Postman respondía `200 OK` sin problema.

## Causa raíz

`ejecutar_endpoint()` en `ejecutar_tcs.py` enviaba siempre el header
`Content-Type: application/json`, incluso en requests GET sin body. Postman,
en cambio, no envía ese header cuando no hay payload. Algún filtro de
seguridad (WAF/Apigee) del lado de SIIFA interpreta un `Content-Type: json`
sin cuerpo real como una anomalía y la rechaza con `Formato-002`.

## Fix aplicado

En `ejecutar_endpoint()`, el header `Content-Type` ahora solo se agrega
si el request tiene body (`if body is not None`). Esto iguala el
comportamiento de Postman y resolvió el error — confirmado con el TC #1163442
pasando de `Formato-002` a `200 OK` / 7/7 validaciones.

## Alcance del fix

Aplica a **todos** los TCs tipo `endpoint_http` con método GET sin body
en el catálogo, no solo a esta HT. Vale la pena revisar si otros TCs de
otras HTs ejecutados antes de este fix mostraban el mismo falso FAIL por
la misma causa.
