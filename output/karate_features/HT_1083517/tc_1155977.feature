Feature: TC #1155977 - HT #1083517
  Error al registrar glosa por datos incompletos

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Error al registrar glosa por datos incompletos
  # Scenario: Error al registrar glosa por datos incompletos
  # Given que el sistema ERP/EPS envia una solicitud POST al endpoint /api/SeguimientoFacturaGlosa
  # And el payload no contiene uno o mas campos obligatorios (idFactura o motivoGlosa)
  # When el proxy tecnico SIIFA valida la solicitud
  # Then se debe rechazar la peticion
  # And se debe retornar un codigo de respuesta HTTP 400
  # And el mensaje de error debe indicar los campos faltantes o invalidos
  # And no se debe generar idSeguimientoFacturaGlosa
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1155977 @ht1083517 @bad_request
  Scenario: Error al registrar glosa por datos incompletos

    # Configuracion del request
    * configure headers = { 'Content-Type': 'application/json', 'x-apikey': '#(apikeyValor)', 'Business-Line': '890903790' }

    # Request body
    * request
    """
    {
      "idSeguimientoTipoCodigoGlosa": "AU0201"
    }
    """

    # Ejecucion
    * method POST

    # Validaciones
    * print 'Status:', responseStatus
    * print 'Tiempo:', responseTime + 'ms'
    * def statusValidos = [400, 422]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 3000
    * def opciones = ["faltante", "invalido", "requerido", "obligatorio", "missing", "required", "invalid", "error"]
    * def responseStr = (response + '').toLowerCase()
    * def encontrado = opciones.find(opt => responseStr.indexOf(opt.toLowerCase()) >= 0)
    * assert encontrado != null
    * print '[TC #1155977] PASS - status:', responseStatus
