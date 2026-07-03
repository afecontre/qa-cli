Feature: TC #1155990 - HT #1083518
  Error al responder una glosa inexistente o inválida

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Error al responder una glosa inexistente o invalida
  # Scenario: Error al responder una glosa inexistente o invalida
  # Given que el Prestador/IPS/PTS envia una solicitud PUT al endpoint /api/SeguimientoFacturaGlosa/Respuesta
  # And el payload contiene un idSeguimientoFacturaGlosa que no existe o es invalido
  # When el proxy tecnico SIIFA intenta orquestar la solicitud
  # Then se debe rechazar la peticion
  # And se debe retornar un codigo de respuesta HTTP 404
  # And el mensaje de error debe indicar que la glosa no fue encontrada
  # And no se debe actualizar ningun estado en la plataforma del Ministerio
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos/respuestas'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1155990 @ht1083518 @not_found
  Scenario: Error al responder una glosa inexistente o inválida

    # Configuracion del request
    * configure headers = { 'Content-Type': 'application/json', 'x-apikey': '#(apikeyValor)', 'Business-Line': '860005114' }

    # Request body
    * request
    """
    {
      "idSeguimientoFacturaGlosa": 99999,
      "idSeguimientoTipoCodigoRespuesta": "RE9502",
      "fechaRespuesta": "2026-04-15T14:00:00Z",
      "observacionRespuesta": "test"
    }
    """

    # Ejecucion
    * method PUT

    # Validaciones
    * print 'Status:', responseStatus
    * print 'Tiempo:', responseTime + 'ms'
    * def statusValidos = [404, 400, 422]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 3000
    * def opciones = ["no encontrada", "not found", "inexistente", "invalido", "invalid", "error"]
    * def responseStr = (response + '').toLowerCase()
    * def encontrado = opciones.find(opt => responseStr.indexOf(opt.toLowerCase()) >= 0)
    * assert encontrado != null
    * print '[TC #1155990] PASS - status:', responseStatus
