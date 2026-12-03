# Ejecutar BoardRoom Business OS desde Claude Desktop

## Arquitectura prevista

Claude Desktop es el host del modelo: utiliza la sesión iniciada del usuario y los límites de su plan Claude. BoardRoom no hace solicitudes a la API de Anthropic/OpenAI y no necesita `BBOS_LLM_API_KEY`.

La conexión se realiza mediante un servidor MCP local:

```text
Claude Project / Claude Desktop (sesión del usuario)
                 |
           MCP por stdio
                 |
       boardroom_business_os.mcp_server
                 |
      API local FastAPI (127.0.0.1:8000)
                 |
         SQLite + document vault
```

El servidor MCP no lee ni extrae cookies, tokens o credenciales de Claude. Claude Desktop conserva la autenticación de la cuenta y llama a las herramientas MCP cuando las necesita.

## Requisitos

- Claude Desktop actualizado e iniciado con tu cuenta.
- Python 3.12+ y Git.
- Repositorio BoardRoom Business OS clonado localmente.

## Instalar la integración MCP

Desde la carpeta del repositorio:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[claude]"
bbos init-db
```

En Windows PowerShell, activa el entorno con:

```powershell
.\\.venv\\Scripts\\Activate.ps1
```

## Iniciar el ERP/API local

En una terminal que quede abierta:

```bash
bbos serve
```

Debe escuchar únicamente en `127.0.0.1:8000`. No lo publiques en internet ni en la red local: esta versión aún no tiene autenticación multiusuario.

Comprueba en el navegador:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/` (cockpit local)
- `http://127.0.0.1:8000/docs` (API)

## Registrar el servidor MCP en Claude Desktop

Abre Claude Desktop → Settings → Developer → Edit Config. En macOS el archivo habitual es:

`~/Library/Application Support/Claude/claude_desktop_config.json`

En Windows:

`%APPDATA%\\Claude\\claude_desktop_config.json`

Añade el servidor dentro del objeto `mcpServers`, preservando cualquier otro servidor que ya tengas:

### macOS

Sustituye `/ABSOLUTE/PATH/TO/boardroom-business-os` por la ruta real de tu clon:

```json
{
  "mcpServers": {
    "boardroom-business-os": {
      "command": "/ABSOLUTE/PATH/TO/boardroom-business-os/.venv/bin/python",
      "args": ["-m", "boardroom_business_os.mcp_server"],
      "env": {
        "BBOS_API_URL": "http://127.0.0.1:8000"
      }
    }
  }
}
```

### Windows

Usa rutas absolutas y barras escapadas:

```json
{
  "mcpServers": {
    "boardroom-business-os": {
      "command": "C:\\ABSOLUTE\\PATH\\TO\\boardroom-business-os\\.venv\\Scripts\\python.exe",
      "args": ["-m", "boardroom_business_os.mcp_server"],
      "env": {
        "BBOS_API_URL": "http://127.0.0.1:8000"
      }
    }
  }
}
```

Cierra Claude Desktop por completo y vuelve a abrirlo. En el compositor, abre el menú `+` → Connectors y confirma que aparezca `BoardRoom Business OS` y sus herramientas.

## Crear el Claude Project

1. Crea un Project llamado **BoardRoom Business OS** en Claude.
2. Copia el contenido de `claude-project/PROJECT_INSTRUCTIONS.md` en las instrucciones del Project.
3. Añade como conocimiento del Project los documentos de `docs/` que describen el producto y el gobierno de agentes: `AGENT_OPERATING_MODEL.md`, `AGENT_WORKFLOWS.md`, `AGENT_GOVERNANCE.md`, `ARCHITECTURE.md`, `ACCOUNTING_WORKFLOWS.md` e `IMPLEMENTATION_STATUS.md`.
4. Abre ese Project en Claude Desktop y habilita el conector local `BoardRoom Business OS` en la conversación.

Los Projects guardan instrucciones y conocimiento reutilizable entre chats. Los datos operativos actuales siguen en SQLite y se consultan en vivo mediante MCP. El contenido del Project no sincroniza automáticamente la base de datos.

## Qué puede hacer el conector

El servidor ofrece herramientas para consultar organización, agentes, oportunidades, pipeline, finanzas, rentabilidad preliminar por proyecto, documentos, estados de cuenta, conciliación, asientos, balance de comprobación, memoria, decisiones y acciones. También permite registrar **borradores** de decisiones y acciones.

No expone herramientas para ejecutar pagos, aprobar impuestos, firmar contratos o contabilizar asientos. La conciliación bancaria ya registrada en BBOS es humana; el MCP no confirma coincidencias automáticamente.

## Límite importante: Project web vs Claude Desktop

Los servidores MCP locales configurados en Claude Desktop usan recursos de tu computadora. No están disponibles en un chat abierto únicamente en claude.ai. Para utilizar los mismos datos desde Claude web se necesitaría desplegar un servidor MCP remoto, público por HTTPS y con autenticación adecuada. No se debe exponer esta API local sin antes implementar autenticación, permisos y controles de acceso.

## Sobre la ejecución multiagente

Este enfoque traslada el razonamiento a Claude y mantiene en BBOS los registros de negocio, reglas, auditoría y herramientas. Las instrucciones del Project definen las siete funciones ejecutivas y el ciclo CEO. Si el cliente de Claude no ofrece subagentes independientes en esa conversación, Claude presenta los análisis por rol dentro de una misma sesión y no debe afirmar que fueron siete ejecuciones paralelas guardadas por el runtime antiguo.

El endpoint heredado `/agent-workflows/weekly-company-review` todavía utiliza el proveedor LLM configurado por variables de entorno. No lo uses desde el Project Claude. La vía sin API key es preguntar a Claude usando las herramientas MCP y las instrucciones de este Project.
