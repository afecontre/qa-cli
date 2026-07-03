Feature: TC #1185563 - HT #1083517
  Creación exitosa de seguimiento de glosa con datos válidos

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Crear seguimiento de glosa a través del proxy SeguimientoFacturaGlosa   Scenario: Registro exitoso de una nueva glosa sobre factura radicada     Given que el Componente Integrador ha validado que la factura ya cuenta con información de radicación en SIIFA     And se cuenta con un Bearer Token válido que incluya uno de los roles autorizados: SIIFA_Admin, SIIFA_ERP o SIIFA_ERP_Gestor     When el proxy reciba una petición POST a /api/SeguimientoFacturaGlosa con el JSON que contenga: idFactura, idSeguimientoTipoCodigoGlosa (grupo GLOSA), fechaFormulacion y codigoSeguimientoInterno     Then el sistema debe direccionar la petición a la API oficial de MinSalud y retornar una respuesta satisfactoria HTTP 200     And la respuesta debe incluir el idSeguimientoFacturaGlosa generado por el Ministerio     And se debe registrar la trazabilidad del registro exitoso en los logs técnicos
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1185563 @ht1083517 @happy_path_alt
  Scenario: Creación exitosa de seguimiento de glosa con datos válidos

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
    * def statusValidos = [200, 201]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 5000
    * print '[TC #1185563] PASS - status:', responseStatus
