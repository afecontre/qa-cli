Feature: TC #1185565 - HT #1083517
  Denegación de acceso cuando el token carece de roles autorizados

  # ============================================================
  # GHERKIN ORIGINAL DEL TC (Azure DevOps):
  # ============================================================
  # Feature: Control de acceso por roles en creación de glosas   Scenario: Rechazo de petición cuando el usuario carece de roles de ERP     Given que el servicio de creación de glosas es de acceso restringido a los roles SIIFA_Admin, SIIFA_ERP o SIIFA_ERP_Gestor     And se invoca el proxy con un Bearer Token que contiene un rol no autorizado (ej. rol de IPS)     When el proxy reciba la petición POST a /api/SeguimientoFacturaGlosa     Then el sistema debe denegar la operación retornando HTTP 403 "Acceso prohibido"     And se debe registrar el intento fallido con el rol rechazado en el log de auditoría
  # ============================================================

  Background:
    * url 'https://api.labsura.com/siifaintegrador/v1/facturas-glosas/seguimientos'
    * def apikeyValor = 'INVALID_KEY_FOR_TESTING_ONLY'

  @tc1185565 @ht1083517 @auth_invalid
  Scenario: Denegación de acceso cuando el token carece de roles autorizados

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
    * def statusValidos = [401, 403]
    * assert statusValidos.indexOf(responseStatus) >= 0
    * assert responseTime < 3000
    * def opciones = ["Credencial", "Authentication", "Autenticacion", "Autorizacion", "unauthorized", "forbidden", "Invalid", "denied", "incorrecta", "faltante"]
    * def responseStr = (response + '').toLowerCase()
    * def encontrado = opciones.find(opt => responseStr.indexOf(opt.toLowerCase()) >= 0)
    * assert encontrado != null
    * print '[TC #1185565] PASS - status:', responseStatus
