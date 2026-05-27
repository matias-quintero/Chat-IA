---
id: PRD-001
slug: db-analytics-chatbot
title: DB Analytics Chatbot
status: draft
base_branch: main
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-26
updated: 2026-05-27 (STORY-009 done — all stories complete)
---

# DB Analytics Chatbot

## 1. Executive Summary

DB Analytics Chatbot es una aplicación full-stack que permite a cualquier usuario conversar con una base de datos PostgreSQL en lenguaje natural, sin necesidad de conocer SQL. El usuario escribe preguntas como "¿cuáles son los 5 clientes con más pedidos?" y recibe respuestas concretas derivadas de los datos reales.

El backend expone un agente `pydantic-ai` conectado a una base Northwind (PostgreSQL). El agente puede explorar el esquema, generar y ejecutar queries `SELECT`, y devolver los resultados formateados. Un segundo storage en SQLite persiste las sesiones y el historial de mensajes, permitiendo al usuario retomar conversaciones previas desde el frontend React.

El MVP entrega un chatbot funcional de extremo a extremo: frontend de sesiones + chat, backend FastAPI con agente IA, y política de seguridad estricta sobre las queries ejecutadas.

---

## 2. Mission

Democratizar el acceso a datos tabulares mediante lenguaje natural, eliminando la barrera de SQL para usuarios analíticos no técnicos.

**Principios:**
- **Solo lectura**: el agente nunca modifica datos. `SELECT` únicamente.
- **Transparencia**: el agente indica qué query ejecutó para llegar a su respuesta.
- **Scope cerrado**: responde únicamente sobre análisis de datos. Rechaza explícitamente pedidos fuera de scope.
- **Persistencia de contexto**: cada sesión mantiene su historial completo, transmitido íntegro al LLM en cada turno.
- **Seguridad por diseño**: validación estricta de queries antes de ejecutar; timeout y límite de filas en cada request.

---

## 3. Target Users

### Persona principal: Analista de datos no técnico

- **Perfil**: trabaja con datos pero no escribe SQL con fluidez.
- **Necesidad**: obtener respuestas rápidas sobre ventas, clientes y productos sin depender del equipo de datos.
- **Pain points**: esperar a que alguien escriba la query, no poder explorar preguntas ad-hoc.

### Persona secundaria: Desarrollador / alumno

- **Perfil**: está aprendiendo FastAPI, pydantic-ai o agentes de IA.
- **Necesidad**: un ejemplo concreto y funcional de agente con tools sobre una base de datos real.
- **Pain points**: la mayoría de tutoriales son de "juguete" sin persistencia ni seguridad real.

---

## 4. MVP Scope

### En scope

- [x] Chat interface con historial de mensajes por sesión
- [x] Persistencia de sesiones en SQLite (crear, listar, retomar)
- [x] Agente `pydantic-ai` con tres tools: `list_tables`, `get_table_metadata`, `execute_query`
- [x] Base de datos analítica: Northwind en PostgreSQL (read-only)
- [x] Validación estricta de queries: solo `SELECT`, timeout 10s, máximo 500 filas
- [x] System prompt que rechaza pedidos fuera de análisis de datos
- [x] Historial completo de sesión enviado al LLM en cada turno
- [x] API REST con endpoints de sesiones y de chat
- [x] Manejo de errores: query inválida, tabla inexistente, timeout, respuesta fuera de scope

### Fuera de scope (MVP)

- [ ] Autenticación / login de usuarios
- [ ] Queries de escritura (INSERT, UPDATE, DELETE, DDL)
- [ ] Visualizaciones o gráficos (solo respuestas en texto/tabla)
- [ ] Exportación de resultados (CSV, Excel)
- [ ] Multi-base de datos (solo Northwind en esta iteración)
- [ ] Deploy en producción / Docker
- [ ] Test suite automatizado

---

## 5. User Stories

1. **Como usuario**, quiero abrir la app y ver mis sesiones previas listadas, para poder retomar una conversación anterior.
2. **Como usuario**, quiero crear una nueva sesión de chat con un nombre descriptivo, para organizar mis consultas por tema.
3. **Como usuario**, quiero escribir una pregunta en lenguaje natural y recibir una respuesta con los datos del dataset, para analizar información sin escribir SQL.
4. **Como usuario**, quiero ver el historial de mensajes de mi sesión al retomar una conversación, para entender el contexto de las preguntas anteriores.
5. **Como usuario**, quiero que el agente me informe qué query ejecutó, para poder confiar y auditar la respuesta recibida.
6. **Como usuario**, quiero recibir un mensaje claro cuando pregunto algo fuera del análisis de datos (ej. "escribime un poema"), para saber que el agente tiene un scope definido.
7. **Como usuario**, quiero recibir un mensaje de error amigable si mi pregunta no puede resolverse (tabla inexistente, query inválida), para entender qué salió mal sin ver un stack trace.

---

## 6. Core Architecture & Patterns

### Diagrama de alto nivel

```
Browser (React SPA)
    │  HTTP / REST
    ▼
FastAPI (backend)
    ├── /api/v1/sessions   → SessionRouter → SessionService → SQLite (SessionRepo)
    └── /api/v1/chat       → ChatRouter    → AgentService  → pydantic-ai Agent
                                                                  ├── list_tables        → PostgreSQL
                                                                  ├── get_table_metadata → PostgreSQL
                                                                  └── execute_query      → PostgreSQL
```

### Estructura de directorios (backend)

```
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py          # SQLITE_URL, PG_DSN, OPENROUTER_API_KEY, ALLOWED_ORIGINS
│   │   ├── database.py        # SQLite engine + get_db() para sesiones
│   │   └── pg_database.py     # PostgreSQL engine (read-only) para el agente
│   ├── models/
│   │   ├── session.py         # Session ORM (SQLite)
│   │   └── message.py         # Message ORM (SQLite)
│   ├── schemas/
│   │   ├── session.py
│   │   ├── message.py
│   │   └── chat.py            # ChatRequest / ChatResponse
│   ├── repositories/
│   │   ├── session.py
│   │   └── message.py
│   ├── services/
│   │   ├── session.py
│   │   └── agent.py           # Instancia y ejecuta el agente pydantic-ai
│   ├── routers/
│   │   ├── sessions.py
│   │   └── chat.py
│   └── agent/
│       ├── agent.py           # Definición del agente pydantic-ai
│       └── tools.py           # list_tables, get_table_metadata, execute_query
```

### Estructura de directorios (frontend)

```
frontend/src/
├── pages/
│   ├── Home.jsx               # Lista de sesiones + crear nueva
│   └── chat/
│       └── ChatPage.jsx       # Vista de chat para una sesión
├── components/
│   ├── SessionList.jsx
│   ├── SessionCard.jsx
│   ├── ChatWindow.jsx
│   ├── MessageBubble.jsx
│   └── ChatInput.jsx
└── lib/
    └── api.js                 # fetch wrapper apuntando al backend
```

### Patrones de diseño

- **Backend**: sigue el patrón `pais` de `backend/AGENTS.md`: model → schema → repo → service → router.
- **Frontend**: páginas en `src/pages/`, componentes reutilizables en `src/components/`, sin TypeScript (JS puro).
- **Agent service**: el agente `pydantic-ai` se instancia una vez y se llama por request; el historial de la sesión se carga de SQLite y se pasa como `message_history` en cada invocación.

---

## 7. Tools / Features

### Tool: `list_tables`

- **Descripción**: retorna la lista de tablas disponibles en el schema `public` de PostgreSQL.
- **Implementación**: `SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'`
- **Output**: `list[str]`

### Tool: `get_table_metadata`

- **Descripción**: retorna columnas, tipos de dato y constraints de una tabla específica.
- **Input**: `table_name: str`
- **Implementación**: `information_schema.columns` + `information_schema.table_constraints`
- **Output**: dict con columnas y sus tipos

### Tool: `execute_query`

- **Descripción**: ejecuta una query SQL sobre PostgreSQL y retorna los resultados.
- **Input**: `query: str`
- **Validación** (antes de ejecutar):
  1. Strip y uppercase del primer token → debe ser `SELECT`
  2. Prohibir keywords: `INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `TRUNCATE`, `GRANT`, `REVOKE`
  3. Timeout: 10 segundos (`SET statement_timeout = '10s'`)
  4. Límite de filas: `LIMIT 500` inyectado si no está presente
- **Output**: `list[dict]` con los resultados, truncados a 500 filas

### Feature: Gestión de sesiones

- Crear sesión (nombre opcional)
- Listar sesiones ordenadas por `updated_at` desc
- Obtener sesión con historial de mensajes
- Cada mensaje tiene: `role` (`user` | `assistant`), `content`, `created_at`

### Feature: System Prompt del agente

```
Eres un asistente de análisis de datos. Solo respondes preguntas sobre los datos
disponibles en la base de datos. No ejecutas escrituras, modificaciones ni DDL.
Si el usuario pide algo fuera de este scope, responde cortésmente que no puedes ayudar con eso.
Cuando respondas, indica qué query ejecutaste para obtener los datos.
```

---

## 8. Technology Stack

### Backend

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| Python | 3.11+ | Runtime |
| FastAPI | 0.115+ | HTTP framework |
| Uvicorn | 0.30+ | ASGI server |
| SQLAlchemy | 2.x | ORM para SQLite (sesiones) |
| Pydantic v2 | 2.x | Validación de schemas |
| pydantic-settings | 2.x | Config desde `.env` |
| pydantic-ai | latest | Framework del agente IA |
| psycopg | 3.x (async) | Driver PostgreSQL |
| SQLite | built-in | Persistencia de sesiones |

### Frontend

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| React | 19 | UI framework |
| React Router | 7 (declarative) | Client-side routing |
| Vite | 6+ | Build tool |
| Tailwind CSS | v4 | Styling |
| shadcn/ui | latest | Componentes accesibles |
| Lucide React | latest | Iconografía |

### LLM / IA

| Servicio | Propósito |
|----------|-----------|
| OpenRouter | Gateway al LLM (API key provista por el docente) |
| Modelo recomendado | `anthropic/claude-3-haiku` o `openai/gpt-4o-mini` (bajo costo, bueno para SQL) |

---

## 9. Security & Configuration

### Variables de entorno (backend `.env`)

```env
SQLITE_URL=sqlite:///./app.db
PG_DSN=postgresql+psycopg://user:pass@localhost:5432/northwind
OPENROUTER_API_KEY=sk-or-...
ALLOWED_ORIGINS=http://localhost:5173
```

### Política de seguridad para `execute_query`

- **Whitelist**: el primer keyword de la query (luego de strip de espacios/comentarios) debe ser `SELECT`. Si no, se rechaza antes de llegar a la base.
- **Blacklist adicional**: se verifica que la query no contenga `--`, `/*`, `;` (prevención de SQLi básica) ni las keywords DML/DDL listadas en la sección 7.
- **Timeout**: `SET statement_timeout = '10000'` (10 segundos) ejecutado en la misma transacción.
- **Row cap**: si la query no incluye `LIMIT`, se inyecta `LIMIT 500` antes de ejecutar.
- **Conexión read-only**: la conexión a PostgreSQL usada por el agente se crea con `SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY`.

### Fuera de scope de seguridad (MVP)

- Autenticación / JWT
- Rate limiting
- Audit log de queries

---

## 10. API Specification

### Sesiones

| Método | Path | Descripción |
|--------|------|-------------|
| `GET` | `/api/v1/sessions` | Listar sesiones (ordenadas por `updated_at` desc) |
| `POST` | `/api/v1/sessions` | Crear sesión (`{"name": "string"}`) |
| `GET` | `/api/v1/sessions/{id}` | Obtener sesión con mensajes |
| `DELETE` | `/api/v1/sessions/{id}` | Eliminar sesión y sus mensajes |

**SessionRead**:
```json
{
  "id": 1,
  "name": "Análisis de ventas Q1",
  "created_at": "2026-05-26T10:00:00",
  "updated_at": "2026-05-26T10:15:00",
  "messages": [
    { "id": 1, "role": "user", "content": "¿Cuántos pedidos hay?", "created_at": "..." },
    { "id": 2, "role": "assistant", "content": "Hay 830 pedidos en total...", "created_at": "..." }
  ]
}
```

### Chat

| Método | Path | Descripción |
|--------|------|-------------|
| `POST` | `/api/v1/chat` | Enviar mensaje al agente |

**ChatRequest**:
```json
{ "session_id": 1, "message": "¿Cuál es el producto más vendido?" }
```

**ChatResponse**:
```json
{ "session_id": 1, "response": "El producto más vendido es...", "query_executed": "SELECT ..." }
```

---

## 11. Success Criteria

### MVP Definition of Done

- [ ] El usuario puede crear una sesión y escribir preguntas en lenguaje natural
- [ ] El agente ejecuta queries `SELECT` sobre Northwind y devuelve resultados correctos
- [ ] El historial de sesión se persiste en SQLite y es recuperable al recargar la app
- [ ] Las queries inválidas (DML/DDL) son rechazadas antes de ejecutar
- [ ] El timeout de 10s y el cap de 500 filas se aplican correctamente
- [ ] El agente responde fuera de scope con un mensaje apropiado de rechazo
- [ ] El frontend muestra el historial de mensajes al retomar una sesión
- [ ] `npm run lint && npm run build` pasa sin errores
- [ ] `GET /health` y `GET /docs` responden 200

### Calidad

- No hay queries SQL hardcodeadas fuera del módulo `agent/tools.py`
- No hay credenciales en código — todo en `.env`
- Respuesta del agente siempre incluye la query ejecutada (cuando aplica)

---

## 12. Implementation Phases

### Phase 1: Backend foundation + sesiones

**Goal**: API de sesiones funcionando con SQLite.

**Deliverables**:
- Modelos `Session` y `Message` en SQLAlchemy
- Endpoints `GET/POST /sessions` y `GET /sessions/{id}`
- `PG_DSN` configurada pero aún no usada

**Validation**: `curl /api/v1/sessions` crea y lista sesiones correctamente.

---

### Phase 2: Agente pydantic-ai + tools

**Goal**: agente conectado a Northwind con las tres tools.

**Deliverables**:
- `agent/tools.py`: `list_tables`, `get_table_metadata`, `execute_query` con todas las validaciones de seguridad
- `agent/agent.py`: agente `pydantic-ai` con system prompt y tools registradas
- `services/agent.py`: carga historial de SQLite, llama al agente, persiste respuesta
- Endpoint `POST /chat` funcional

**Validation**: `POST /chat` con `"¿Cuántos clientes hay?"` devuelve número correcto.

---

### Phase 3: Frontend React

**Goal**: UI de chat funcional conectada al backend.

**Deliverables**:
- `Home.jsx`: lista de sesiones + botón "Nueva sesión"
- `ChatPage.jsx`: ventana de chat con historial + input
- `lib/api.js`: wrapper de fetch al backend
- Routing: `/` → Home, `/chat/:sessionId` → ChatPage

**Validation** (agent-browser skill):
```bash
agent-browser open http://localhost:5173
agent-browser snapshot -i   # verificar lista de sesiones
agent-browser click @create-session-btn
agent-browser fill @chat-input "¿Cuáles son los 5 clientes con más pedidos?"
agent-browser click @send-btn
agent-browser wait --text "pedidos"
agent-browser screenshot chat-result.png
```

---

### Phase 4: Error handling + pulido

**Goal**: manejo de errores visible en UI y experiencia completa.

**Deliverables**:
- Mensajes de error amigables en el frontend (query inválida, timeout, fuera de scope)
- Loading state mientras el agente procesa
- Sesiones ordenadas por actividad reciente
- Eliminar sesión desde el frontend

**Validation**: probar query DML desde el chat → UI muestra error claro. Verificar con agent-browser.

---

## 13. Future Considerations

- **Autenticación**: login con JWT para asociar sesiones a un usuario específico.
- **Streaming de respuestas**: mostrar la respuesta del agente token a token (SSE).
- **Visualizaciones**: renderizar tablas o gráficos a partir de los resultados de la query.
- **Multi-base**: permitir al usuario conectar su propia base de datos PostgreSQL.
- **Exportación**: descargar resultados de una query como CSV.
- **Resumen de historial**: cuando el historial es muy largo, comprimir los mensajes anteriores con una llamada LLM antes de enviarlos.

---

## 14. Risks & Mitigations

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| El LLM genera queries inválidas o peligrosas | Media | Alto | Validación estricta en `execute_query` antes de ejecutar; el agente recibe feedback de error y puede reintentar |
| El historial crece demasiado y supera el context window | Media | Medio | En MVP: historial completo. Monitorear longitud; si supera 50 turnos, truncar los más antiguos |
| Northwind no está disponible / configurada | Alta (dev) | Alto | Documentar setup de Northwind en `README`; incluir script de seed o link al dump oficial |
| OpenRouter rate limit o API key inválida | Baja | Alto | Manejar `429` y errores de autenticación con mensajes claros al usuario |
| Queries lentas bloquean el backend | Baja | Medio | Timeout de 10s + conexión async (`psycopg` async mode) para no bloquear el event loop |

---

## 15. Appendix

### Skills referenciadas

- `agent-browser` — usada en Phase 3 y 4 para verificación de UI (screenshots, interacción con formularios de chat)

### Dataset: Northwind

Northwind es un dataset de demostración de Microsoft con las siguientes tablas principales:

| Tabla | Descripción |
|-------|-------------|
| `customers` | Clientes con datos de contacto y país |
| `orders` | Pedidos con fecha, cliente y empleado |
| `order_details` | Líneas de pedido (producto, cantidad, precio) |
| `products` | Catálogo de productos con precio y stock |
| `categories` | Categorías de productos |
| `suppliers` | Proveedores |
| `employees` | Empleados de la empresa |
| `shippers` | Transportistas |

Dump disponible en: `https://github.com/pthom/northwind_psql`

### pydantic-ai: message history

El historial se pasa al agente como `message_history: list[ModelMessage]`. Los mensajes de SQLite se convierten al formato `pydantic-ai` antes de cada invocación:

```python
result = await agent.run(
    user_prompt=user_message,
    message_history=session_messages_as_model_messages,
)
```
