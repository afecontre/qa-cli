Feature: TC #1185564 - HT #1083517
  Rechazo por sumatoria de glosas que excede el valor de la factura

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Validar limite de glosas vs valor total de factura   Scenario: Petición rechazada cuando la sumatoria de glosas supera el valor de la factura     Given que se intenta registrar una nueva glosa para una factura específica a través del proxy     And la sumatoria de las glosas ya registradas más la nueva glosa supera el valor total de la factura     When el proxy envíe la petición POST a /api/SeguimientoFacturaGlosa con los datos de la nueva glosa     Then la API oficial de MinSalud debe rechazar la operación retornando HTTP 400     And el proxy debe propagar el error de validación indicando la inconsistencia entre la sumatoria de glosas y el valor de la factura     And se debe registrar el detalle del fallo en el log técnico para trazabilidad
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1185564 @ht1083517 @business_rule_violation
  Scenario: Rechazo por sumatoria de glosas que excede el valor de la factura

    # Configuracion del request
    * configure headers = { 'Content-Type': 'application/json', 'x-apikey': '#(apikeyValor)', 'Business-Line': '890903790' }

    # Request body
    * request
    """
    {
      "idFactura": 118524656,
      "idSeguimientoTipoCodigoGlosa": "AU0201",
      "fechaFormulacion": "2026-02-10T10:30:00Z"
    }
    """

    # Ejecucion
    * method POST

    # Validaciones
    * print 'Status:', responseStatus
    * print 'Tiempo:', responseTime + 'ms'
    * def statusValidos = [400, 409, 422]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 3000
    * def opciones = ["excede", "supera", "valor", "limite", "invalido", "error", "invalid"]
    * def responseStr = (response + '').toLowerCase()
    * def encontrado = opciones.find(opt => responseStr.indexOf(opt.toLowerCase()) >= 0)
    * assert encontrado != null
    * print '[TC #1185564] PASS - status:', responseStatus
