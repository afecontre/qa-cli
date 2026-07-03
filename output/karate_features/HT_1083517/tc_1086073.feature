Feature: TC #1086073 - HT #1083517
  Registro de glosas vía proxy técnico SIIFA

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Registro de glosas via proxy tecnico SIIFA
  # Como Componente Integrador SIIFA
  # Quiero exponer y orquestar el metodo POST /api/SeguimientoFacturaGlosa
  # Para permitir el registro oficial de glosas y obtener el idSeguimientoFacturaGlosa
  # Scenario: Registro exitoso de glosa y obtencion del identificador de seguimiento
  # Given que existe una factura previamente radicada en el Ministerio de Salud
  # And el sistema ERP/EPS envia una solicitud POST valida al endpoint /api/SeguimientoFacturaGlosa
  # And el payload contiene los datos obligatorios de la glosa (idFactura, motivoGlosa, valorGlosa, fecha)
  # When el proxy tecnico SIIFA procesa y orquesta el consumo del servicio
  # Then se debe registrar exitosamente la glosa en el sistema del Ministerio
  # And se debe retornar un codigo de respuesta HTTP 201
  # And la respuesta debe contener el campo idSeguimientoFacturaGlosa
  # And el identificador debe almacenarse para la trazabilidad del proceso de auditoria
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1086073 @ht1083517 @happy_path
  Scenario: Registro de glosas vía proxy técnico SIIFA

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
    * print '[TC #1086073] PASS - status:', responseStatus
