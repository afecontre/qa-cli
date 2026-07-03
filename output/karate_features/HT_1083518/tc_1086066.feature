Feature: TC #1086066 - HT #1083518
  Respuesta a glosas vía proxy técnico SIIFA

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature:
  # Como Componente Integrador SIIFA   Quiero exponer y orquestar el método PUT /api/SeguimientoFacturaGlosa/Respuesta   Para permitir que el prestador responda o subsane una glosa registrada
  # Scenario: Registro exitoso de respuesta a una glosa existente     Given que existe una glosa previamente registrada con idSeguimientoFacturaGlosa     And el Prestador/IPS/PTS envía una solicitud PUT válida al endpoint /api/SeguimientoFacturaGlosa/Respuesta     And el payload contiene los datos obligatorios de la respuesta (idSeguimientoFacturaGlosa, respuestaGlosa, documentosSoporte, fechaRespuesta)     When el proxy técnico SIIFA procesa y orquesta el consumo del servicio del Ministerio de Salud     Then se debe registrar exitosamente la respuesta a la glosa     And se debe actualizar el estado del trámite en la plataforma del Ministerio     And se debe retornar un código de respuesta HTTP 200     And la respuesta debe confirmar la actualización del registro     And se debe garantizar la trazabilidad del ciclo de auditoría con el idSeguimientoFacturaGlosa
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos/respuestas'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1086066 @ht1083518 @happy_path
  Scenario: Respuesta a glosas vía proxy técnico SIIFA

    # Configuracion del request
    * configure headers = { 'Content-Type': 'application/json', 'x-apikey': '#(apikeyValor)', 'Business-Line': '860005114' }

    # Request body
    * request
    """
    {
      "idSeguimientoFacturaGlosa": 5280,
      "idSeguimientoTipoCodigoRespuesta": "RE9502",
      "fechaRespuesta": "2026-04-15T14:00:00Z",
      "observacionRespuesta": "La glosa ha sido aceptada y se procedera con el ajuste correspondiente"
    }
    """

    # Ejecucion
    * method PUT

    # Validaciones
    * print 'Status:', responseStatus
    * print 'Tiempo:', responseTime + 'ms'
    * def statusValidos = [200, 201]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 5000
    * print '[TC #1086066] PASS - status:', responseStatus
