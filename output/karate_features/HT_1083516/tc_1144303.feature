Feature: TC #1144303 - HT #1083516
  Validación de errores en el disparo y ejecución

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Validaciones de ejecución del integrador de glosas
  # Scenario: No ejecutar el integrador por error en la solicitud   Given el endpoint de InicioGlosasFactura está disponible en Cloud Run     And la solicitud no tiene credenciales válidas o estructura requerida   When se realiza la petición al endpoint   Then el sistema debe responder con código HTTP 400 o 403     And debe retornar un mensaje de error claro     And no se debe disparar el flujo de orquestación     And el integrador no debe ejecutar ningún proceso hacia SIIFA
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/integradores-glosas/facturas/proceso?proceso=glosa'
    * def apikeyValor = 'INVALID_KEY_FOR_TESTING_ONLY'

  @tc1144303 @ht1083516 @auth_invalid
  Scenario: Validación de errores en el disparo y ejecución

    # Configuracion del request
    * configure headers = { 'Content-Type': 'application/json', 'x-apikey': '#(apikeyValor)', 'Business-Line': '' }

    # Ejecucion
    * method POST

    # Validaciones
    * print 'Status:', responseStatus
    * print 'Tiempo:', responseTime + 'ms'
    * def statusValidos = [401, 403]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 3000
    * def opciones = ["Credencial", "Authentication", "Autenticacion", "Autorizacion", "unauthorized", "forbidden", "Invalid", "denied", "incorrecta", "faltante"]
    * def responseStr = (response + '').toLowerCase()
    * def encontrado = opciones.find(opt => responseStr.indexOf(opt.toLowerCase()) >= 0)
    * assert encontrado != null
    * print '[TC #1144303] PASS - status:', responseStatus
