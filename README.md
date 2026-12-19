# OpenCircle Backend

## Tech Stack

- **FastAPI** — async web framework
- **SQLModel** — ORM (SQLAlchemy + Pydantic)
- **SQLite** — single-file database, zero config
- **uv** — package manager
- **WebSocket (`/realtime/ws`)** — realtime user/agent messages, run lifecycle and error events for the frontend

---

## Project Setup & Running

### `pyproject.toml` entry point

```toml
[project.scripts]
dev = "src.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src"]

[tool.uv]
package = true
```

This registers `dev` as an installed command that calls `main()` in `src/main.py`, which starts uvicorn using host/port/reload values from `config`.

### Running locally

```bash
uv sync
cp .env.example .env   # then set ENCRYPTION_KEY (see below)
uv run dev
```

> `uv run python src/main.py` will fail with `ModuleNotFoundError: No module named 'src'` — running the file directly sets `src/` itself as the import root, so `from src.config import config` can't resolve. Use `uv run dev` (or `uv run python -m src.main` as a fallback) instead.

### One-command run

From `opencircle_backend/` (with the sibling `opencircle_frontend/` and `opencircle_module/` repos checked out):

```bash
./scripts/dev.sh
```

The script creates `.env` files with a fresh encryption key if missing, installs dependencies, and starts the backend on `127.0.0.1:8000` and the frontend on `localhost:5173` together.

### Docker Compose

```bash
cp .env.example .env   # fill in ENCRYPTION_KEY
docker compose up --build
```

This starts the backend on `http://127.0.0.1:8000` and the built frontend (nginx) on `http://127.0.0.1:8080`. The SQLite database is stored in the `opencircle-data` volume. Both ports bind to `127.0.0.1` only because the app has no authentication.

### Configuration

| Env var | Default | Purpose |
|---|---|---|
| `SERVER_HOST` | `127.0.0.1` | Bind address. **Keep on loopback**: there is no auth. Binding elsewhere logs a warning. |
| `SERVER_PORT` | `8000` | API port |
| `RELOAD` | `true` | Uvicorn auto-reload (set `false` in production) |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins |
| `ENCRYPTION_KEY` | — | Fernet key used to encrypt provider API keys. Generate with `uv run --with cryptography python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `DATABASE_URL` | `sqlite:///./opencircle.db` | SQLAlchemy database URL |
| `ECHO_SQL` | `false` | Log every SQL statement (debugging) |

### Chat history endpoint

`GET /chat/{group_id}?limit=50&before=<message_id>` returns one page of visible messages, oldest-first, plus a cursor for the next older page:

```json
{ "items": [ /* ChatMessage[] */ ], "next_cursor": "message-id-or-null" }
```

`limit` is 1–200 (default 50). Pass `next_cursor` as `before` to fetch the previous page; an unknown or cross-group cursor returns `400 invalid_cursor`.

### Dependency groups

Dev-only tooling (linting, formatting, tests) is kept separate from runtime dependencies:

```toml
[dependency-groups]
dev = ["ruff", "pytest"]
```

| Environment | Command | What gets installed |
|---|---|---|
| Local development | `uv sync` | Runtime deps + `dev` group (included by default) |
| Production / CI deploy | `uv sync --no-dev` | Runtime deps only — skips `ruff`, `pytest` |

---

## Installing opencircle-module

This backend depends on [`opencircle_module`](https://github.com/DeveshSoni973/opencircle-module) for all LLM orchestration.

### Development (local editable install)

Keep the repos as sibling folders (for example `opencircle/opencircle_backend`, `opencircle/opencircle_module`, `opencircle/opencircle_frontend`). Add this to `pyproject.toml` so uv resolves it from the local folder:

```toml
[project]
dependencies = [
    "opencircle-module",
]

[tool.uv.sources]
opencircle-module = { path = "../opencircle_module", editable = true }
```

Then install:

```bash
uv sync
```

Changes made to `opencircle_module` are immediately reflected — no reinstall needed.

### Production (install from GitHub)

Swap the source in `pyproject.toml`:

```toml
[tool.uv.sources]
opencircle-module = { git = "https://github.com/DeveshSoni973/opencircle-module.git" }
```

---

## Using opencircle-module in a Chat Endpoint

```python
from opencircle_module import Agent, GroupChat

# Build module Agent objects from DB rows
agents = [
    Agent(
        name=db_agent.name,
        model=db_agent.model,
        provider=db_provider.provider_key,
        api_key=db_provider.api_key,
        temperature=db_agent.temperature,
        max_tokens=db_agent.max_tokens,
        max_rounds=db_agent.max_rounds,
    )
    for db_agent, db_provider in agent_provider_pairs
]

# Seed history from persisted messages
from opencircle_module import Message as OCMessage

history = [
    OCMessage(
        sender_id=msg.agent_id if msg.sender_type == "agent" else "usr",
        content=msg.content,
        msg_id=msg.id,
    )
    for msg in existing_messages
]

# Run the group chat
gc = GroupChat(agents=agents, system_prompt=group.system_prompt or "default")
gc.history = history

new_messages = await gc.run(user_input)

# Persist new messages
for msg in new_messages:
    if not msg.is_silent:
        db.add(Message(
            id=msg.msg_id,
            group_id=group_id,
            sender_type="agent",
            agent_id=gc.registry.get_by_id(msg.sender_id).agent_id,
            content=msg.content,
        ))
```

---

## Database Design

SQLite database managed via SQLModel. All primary keys are UUID strings.

---

## Tables

### `providers`

Stores LLM provider credentials. One record = one API key. Multiple agents can share a single provider.

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID |
| `name` | TEXT | Display name, e.g. `"My OpenAI Key"` |
| `provider_key` | TEXT | Enum: `openai`, `anthropic`, `groq`, `google`, `nvidia`, `openrouter` |
| `api_key` | TEXT | Raw API key |
| `base_url` | TEXT | Optional. For custom/self-hosted endpoints |
| `created_at` | DATETIME | Auto-set on insert |

---

### `agents`

Each row is a "person" in the chat — an LLM persona with a name, avatar, and model config.

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID |
| `name` | TEXT | Display name shown in chat, e.g. `"Alice"` |
| `avatar` | TEXT | Emoji or image URL |
| `provider_id` | TEXT FK | → `providers.id` |
| `model` | TEXT | e.g. `"gpt-4o"`, `"claude-opus-5"` |
| `temperature` | REAL | Default `0.7` |
| `max_tokens` | INT | Default `1024` |
| `max_rounds` | INT | Per-agent round cap. Default `5` |
| `system_prompt` | TEXT | Optional. Template name or raw prompt text |
| `created_at` | DATETIME | Auto-set on insert |

---

### `groups`

A named collection of agents — the group chat room definition.

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID |
| `name` | TEXT | Display name, e.g. `"Research Team"` |
| `description` | TEXT | Optional |
| `system_prompt` | TEXT | Optional. Overrides individual agent system prompts when set |
| `created_at` | DATETIME | Auto-set on insert |

---

### `group_members`

Join table linking agents to groups.

| Column | Type | Notes |
|---|---|---|
| `group_id` | TEXT FK | → `groups.id` |
| `agent_id` | TEXT FK | → `agents.id` |

**Primary key:** `(group_id, agent_id)`

---

### `messages`

Every message in a group — user messages and agent responses.

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | UUID (matches `msg_id` from `opencircle_module`) |
| `group_id` | TEXT FK | → `groups.id` |
| `sender_type` | TEXT | Enum: `"user"` or `"agent"` |
| `agent_id` | TEXT FK | → `agents.id`. NULL when `sender_type = "user"` |
| `content` | TEXT | Raw message content |
| `is_silent` | BOOL | `true` if the agent returned `[SILENT]` |
| `created_at` | DATETIME | Auto-set on insert |

---

## Relationships

```mermaid
erDiagram
    providers {
        TEXT id PK
        TEXT name
        TEXT provider_key
        TEXT api_key
        TEXT base_url
        DATETIME created_at
    }

    agents {
        TEXT id PK
        TEXT name
        TEXT avatar
        TEXT provider_id FK
        TEXT model
        REAL temperature
        INT max_tokens
        INT max_rounds
        TEXT system_prompt
        DATETIME created_at
    }

    groups {
        TEXT id PK
        TEXT name
        TEXT description
        TEXT system_prompt
        DATETIME created_at
    }

    group_members {
        TEXT group_id FK
        TEXT agent_id FK
    }

    messages {
        TEXT id PK
        TEXT group_id FK
        TEXT sender_type
        TEXT agent_id FK
        TEXT content
        BOOL is_silent
        DATETIME created_at
    }

    providers ||--o{ agents : "backs"
    agents ||--o{ group_members : "member of"
    groups ||--o{ group_members : "has"
    groups ||--o{ messages : "has"
    agents ||--o{ messages : "sends"
```

---

## Design Notes

- **Provider ↔ Agent is one-to-many.** One API key can back multiple agent personas.
- **Messages belong directly to a group.** No conversations layer — each group has one continuous chat history.
- **`is_silent` is stored.** The frontend decides whether to render silent turns; data is never discarded.
- **No auth tables.** Standalone single-user app.

---

## Runtime Mapping (Backend → Module)

When a chat request comes in for `group_id`:

1. Load `group_members` → fetch `agents` rows → instantiate `opencircle_module.Agent` objects
2. Load `providers` for each agent → pass `api_key` and `provider_key` to `ProviderFactory`
3. Load existing `messages` for the group → reconstruct `opencircle_module.Message` list → seed `GroupChat.history`
4. Call `await group_chat.run(user_message)`
5. Persist returned messages back to the `messages` table