# QA-CLI — Toolkit de QA para Azure DevOps · Sura Colombia

Automatiza la creación, ejecución y auditoría de Test Cases en Azure DevOps
para iniciativas de Gerencia Tecnología (`SuraColombia` / `Gerencia_Tecnologia`).
El PAT y la configuración son a nivel de organización/proyecto, no de Area Path,
así que el mismo toolkit sirve para cualquier iniciativa sin reconfigurar nada
— hoy se usa en **SIIFA** y en **RDA Medicamentos — Dirección**.

---

## Inicio rápido (5 pasos)

```powershell
# 1. Clonar y entrar al proyecto
cd C:\Sura\AzureBoards-Workspace

# 2. Instalar dependencias Python
pip install -r requirements.txt

# 3. Crear tu configuración personal (NO se sube al repo)
cp config.json.example config.json
#    → Edita config.json con tu email y datos de Sura

# 4. Crear tu archivo de credenciales (NO se sube al repo)
cp set_env.ps1.example set_env.ps1
#    → Edita set_env.ps1 con tu PAT y API keys
. .\set_env.ps1

# 5. ¡Listo! Verifica que todo funciona
py qa.py verificar
```

---

## Herramientas principales

Todos los comandos se lanzan desde un único punto de entrada:

```powershell
py qa.py --help                                   # ver todos los comandos
py qa.py --help crear                             # ayuda de un comando específico
py qa.py                                          # sin argumentos: modo guiado
```

> **¿No te sabes los comandos de memoria?** Corre `py qa.py` sin argumentos: abre un
> menú interactivo que pregunta paso a paso qué necesitas y arma los argumentos por ti.

| Comando | Qué hace | Cuándo usarlo |
|---|---|---|
| `py qa.py crear <ID_HU>` | Genera TCs con Gherkin en ADO | Al arrancar una HU/HT nueva |
| `py qa.py auditar <ID_HU>` | Reporta el estado actual de los TCs | Antes de ejecutar / en revisión |
| `py qa.py ejecutar <ID_HU>` | Ejecuta TCs contra el API y sube evidencia | En ciclo de pruebas |
| `py qa.py bug --tc <ID_TC>` | Crea un Bug en ADO desde un TC fallido | Cuando un TC falla |
| `py qa.py smoke lab` | Smoke test rápido de los endpoints | Al iniciar el día / post-deploy |
| `py qa.py buscar <texto>` | Busca TCs por texto en ADO | Para ubicar TCs existentes |
| `py qa.py catalogar <ID_TC>` | Genera el esqueleto JSON para `tcs_catalog.json` desde un TC | Al registrar un TC para ejecución automática |

> También puedes llamar cada script directamente si lo prefieres: `py qa-cli.py`, `py auditar_tcs.py`, etc.

---

## Flujo de trabajo del día a día

```
1. DISEÑO     →  py qa.py crear <ID_HU>
                 (Copilot genera el Gherkin y lo sube a ADO como TCs hijos)

2. REVISIÓN   →  py qa.py auditar <ID_HU>
                 (Diagnóstico: cantidad, estado, si tienen Gherkin, etc.)

3. EJECUCIÓN  →  py qa.py ejecutar <ID_HU> --ambiente lab
                 (Corre cada TC, sube evidencia JSON, marca PASS/FAIL)

4. BUG        →  py qa.py bug --tc <ID_TC_FALLIDO>
                 (Pre-llena el bug con título, pasos y resultado esperado del TC)
```

---

## Uso de IA generativa

Este toolkit usa IA generativa (Copilot Chat en VS Code) en **un único paso**:
redactar el borrador de Gherkin (`Feature`/`Scenario`/`Given-When-Then`) de los
Test Cases en `py qa.py crear`, a partir de la descripción de la HU/HT y de las
instrucciones fijas en `.github/copilot-instructions.md`.

Todo lo demás — parsear ese borrador, subirlo a ADO, ejecutar contra el API real,
comparar resultados y decidir PASS/FAIL, crear el Bug — es código Python
determinístico, sin ningún modelo de lenguaje de por medio. El borrador de la IA
queda primero en un archivo intermedio (`TCs_HU_<ID>.md`) que una persona revisa
antes de confirmar la subida; `--yes` salta esa confirmación, nunca la generación
ni la posibilidad de revisar el archivo.

**¿Quieres usar Claude o Copilot para operar este toolkit (una HU/HT puntual, un lote
grande de un Proyecto/Feature completo, o dejar el Plan de pruebas de un sprint)?**
Ver [docs/PROMPTS_IA.md](docs/PROMPTS_IA.md) — prompts listos para copiar y compartir.

---

## Configuración detallada

### config.json

```json
{
  "organization": "SuraColombia",
  "project": "Gerencia_Tecnologia",
  "user_email": "tu.correo@sofka.com.co",
  "user_name": "Tu Nombre",
  "default_tipo_ejecucion": "Manual",
  "default_fase": "Construcción",
  "default_nivel_prueba": "Integración",
  "max_tcs_hu": 4,
  "max_tcs_ht": 3,
  "output_dir": "output"
}
```

### Variables de entorno (set_env.ps1)

| Variable | Descripción | Requerida por |
|---|---|---|
| `AZURE_DEVOPS_PAT` | PAT con scopes Work Items + Test Management | Todos los scripts |
| `SURA_APIKEY_LAB` | API key ambiente LAB (sin VPN) | ejecutar_tcs, smoke |
| `SURA_APIKEY_DEV` | API key ambiente DEV (requiere VPN) | ejecutar_tcs |
| `RABBIT_PASS` | Password RabbitMQ | e2e_devoluciones |
| `BD_PASS` | Password base de datos | e2e_devoluciones |

> Obtén tu PAT en: https://dev.azure.com/SuraColombia/_usersSettings/tokens
> Scopes mínimos: **Work Items** (Read & Write), **Test Management** (Read & Write)

---

## Estructura del proyecto

```
qa-cli/
├── qa-cli.py               ← Herramienta #1: crear TCs con Gherkin
├── ejecutar_tcs.py         ← Herramienta #2: ejecutar TCs contra API
├── auditar_tcs.py          ← Herramienta #3: auditar estado de TCs
├── crear_bug.py            ← Herramienta #4: crear bugs desde TC fallido
├── smoke.py                ← Herramienta #5: smoke test endpoints
├── buscar_tcs_por_palabra.py ← Herramienta #6: buscar TCs en ADO
├── catalogar_tc.py         ← Herramienta #7: catalogar TC para ejecución automática
├── qa_compliance.py        ← Gate de Excelencia Técnica de SIIFA (no generico, no via qa.py)
│
├── qa.py                   ← Punto de entrada único (usar este siempre; sin args = modo guiado)
├── verificar.py            ← Diagnóstico de setup (ejecutar la primera vez)
├── qa_core.py              ← Módulo compartido (no ejecutar directamente)
├── adapters_registry.py    ← Registro de adaptadores de ejecución
├── adapter_http.py         ← Adaptador HTTP genérico
├── adapter_ariba_backoff.py← Adaptador Ariba con backoff
├── e2e_adapter.py          ← Adaptador E2E devoluciones
├── e2e_devoluciones.py     ← Lógica E2E devoluciones
├── generador_karate.py     ← Generador de features Karate
├── ejecutar_karate.py      ← Runner de Karate desde Python
├── karate_local.py         ← Karate en modo local (sin ADO)
│
├── tcs_catalog.json        ← Catálogo de TCs: escenarios, datos, validaciones
├── endpoints_catalog.json  ← Catálogo de endpoints por módulo
├── campos_tc_referencia.json ← Referencia de campos custom ADO
│
├── config.json             ← Tu config personal (gitignored, no subir)
├── config.json.example     ← Plantilla de configuración
├── set_env.ps1             ← Tus credenciales (gitignored, no subir)
├── set_env.ps1.example     ← Plantilla segura de credenciales
├── requirements.txt        ← Dependencias Python
│
├── data/                   ← Datos de referencia: inventarios, estrategias, etc.
├── docs/                   ← Documentación y colecciones (ej. Postman)
├── output/                 ← Archivos generados (WI_*.md, evidencias, etc.)
├── scripts/                ← Scripts de administración y mantenimiento ADO
├── tests/                  ← Tests de la propia herramienta
└── _archivado/             ← Scripts históricos de un solo uso (ver _archivado/README.md)
```

---

## Catálogo de TCs (tcs_catalog.json)

Para que `ejecutar_tcs.py` pueda ejecutar un TC, debes registrarlo en el catálogo:

```json
{
  "1234567": {
    "escenario": "happy_path",
    "endpoint": "/glosas/v1/consultar",
    "metodo": "POST",
    "apikey": "lab",
    "payload": { "numeroFactura": "FAC-001" },
    "validaciones": {
      "status_code": 200,
      "tiempo_max_ms": 3000,
      "body_contains": ["codigoRespuesta"]
    }
  }
}
```

Los TCs **no catalogados** se omiten (no se ejecutan automáticamente).

---

## Preguntas frecuentes

**¿Por qué el script pide el PAT si ya lo puse en set_env.ps1?**
Asegúrate de ejecutar `. .\set_env.ps1` (con el punto al inicio) antes del script.

**¿Cómo veo los TCs que Copilot generó antes de subirlos?**
El archivo `TCs_HU_<ID>.md` se crea en el root. Revísalo antes de confirmar la subida.

**¿Puedo subir varios IDs a la vez?**
Sí: `py qa-cli.py 1129577 1129578 1129579` o con `--yes` para saltar confirmaciones.

**¿Dónde queda la evidencia de ejecución?**
En `output/<fecha>/evidencia_<ID_TC>.json` y como attachment en el TC de ADO.

**¿Sirve para una iniciativa distinta a SIIFA?**
Sí, sin reconfigurar nada, siempre que sea la misma organización/proyecto
(`SuraColombia` / `Gerencia_Tecnologia`) — el PAT y `config.json` no dependen
del Area Path ni del equipo. Lo que sí hay que construir de nuevo por
iniciativa es el catálogo de endpoints/datos de prueba (`endpoints_catalog.json`,
`tcs_catalog.json`) si vas a ejecutar contra un API distinto.

---

## Autor

**Andrés Felipe Contreras Muñoz** · QA / Quality Engineering Lead ·  Sura Colombia