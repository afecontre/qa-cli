Feature: TC #1086080 - HT #1083516
  Disparo y ejecución exitosa del integrador de glosas

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Proxy InicioGlosasFactura - Integrador
  # Scenario: Disparar y ejecutar correctamente el flujo de glosas   Given el endpoint de entrada de InicioGlosasFactura está desplegado en Cloud Run     And el sistema consumidor (Salud Web u OPC) está autorizado   When se realiza una petición válida al endpoint de glosas   Then el sistema debe responder con código HTTP 200 o 202     And debe confirmar la recepción del evento     And se debe disparar el flujo de orquestación     And el integrador debe ejecutar el proceso de reporte hacia SIIFA     And la información debe ser enviada a las APIs oficiales del Ministerio
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/integradores-glosas/facturas/proceso?proceso=glosa'
    * def apikeyValor = karate.properties['apikeyValida']

  @tc1086080 @ht1083516 @happy_path
  Scenario: Disparo y ejecución exitosa del integrador de glosas

    # Configuracion del request
    * configure headers = { 'Content-Type': 'application/json', 'x-apikey': '#(apikeyValor)', 'Business-Line': '' }

    # Ejecucion
    * method POST

    # Validaciones
    * print 'Status:', responseStatus
    * print 'Tiempo:', responseTime + 'ms'
    * def statusValidos = [200, 201, 202]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 5000
    * print '[TC #1086080] PASS - status:', responseStatus
