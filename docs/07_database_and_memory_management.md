# IntelliRoute Subsystem 07: Database Schema & Conversation Memory

## Overview

IntelliRoute uses a lightweight, persistent **SQLite Database** (`database.db`) over volatile in-memory dictionaries. This ensures that API key authorizations (RBAC), real-time observability metrics, chat histories, and condensed context summaries persist reliably across server restarts.

______________________________________________________________________

## Key Modules & Code Source

- **Database Service**: \[backend/app/services/database.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/database.py)
- **Conversation Memory**: `ConversationMemory` in \[backend/app/services/agent.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/agent.py#L113-L184)
- **RBAC Dependency**: `verify_api_key` in \[backend/app/main.py\](file:///c:/PROJECTS/intelliroute/backend/app/main.py#L60-L84)

______________________________________________________________________

## Relational Database Schema

```mermaid
erDiagram
    API_KEYS {
        string key PK
        string role
        string status
        real created_at
    }
    ROUTE_METRICS {
        int id PK
        string query
        string classified_complexity
        string chosen_model
        string reasoning
        int prompt_tokens
        int completion_tokens
        real latency_sec
        real cost_usd
        real timestamp
    }
    CHAT_MESSAGES {
        int id PK
        string session_id
        string role
        string content
        real timestamp
    }
    RUNNING_SUMMARIES {
        string session_id PK
        string summary
        real updated_at
    }
```

### Table Definitions

1. **`api_keys`**: Manages RBAC authentication credentials.

- `key` (TEXT PRIMARY KEY): Unique API key string.
- `role` (TEXT): Permission role (`Reader`, `Writer`, `Admin`).
- `status` (TEXT): `active` or `revoked`.
- `created_at` (REAL): Unix timestamp.

2. **`route_metrics`**: Transaction observability log for cost and performance tracking.

- Stores query text, classification complexity (`simple`/`complex`), chosen model, token counts, latency, and cost USD.

3. **`chat_messages`**: Conversation history per session.

- `session_id`, `role` (`user`/`model`), `content`, `timestamp`.

4. **`running_summaries`**: Compact context summary per session.

- `session_id` (PRIMARY KEY), `summary` (TEXT), `updated_at`.

______________________________________________________________________

## Role-Based Access Control (RBAC)

API access is enforced via FastAPI's `Security(APIKeyHeader(name="X-API-Key"))` dependency wrapper (`verify_api_key`):

```python
def verify_api_key(required_roles: List[str]):
    def dependency(x_api_key: Optional[str] = Security(API_KEY_HEADER)):
        key_record = database.get_api_key(x_api_key)
        if not key_record or key_record["status"] != "active":
            raise HTTPException(status_code=401/403, detail=...)
        if key_record["role"] not in required_roles:
            raise HTTPException(status_code=403, detail=...)
        return key_record
    return dependency
```

### Role Matrix

| Role | Description | Permitted Endpoints |
| :--- | :--- | :--- |
| **`Reader`** | Standard access to query indices and chat. | `POST /api/chat`, `GET /api/documents` |
| **`Writer`** | Document ingestion permissions. | `POST /api/chat`, `POST /api/ingest`, `GET /api/documents` |
| **`Admin`** | Full system permissions including metrics. | `POST /api/chat`, `POST /api/ingest`, `GET /api/metrics`, `GET /api/metrics/transactions`, `GET /api/documents` |

______________________________________________________________________

## Conversation Memory Management (`ConversationMemory`)

To prevent LLM context window blowup and manage costs during long sessions, `ConversationMemory` implements sliding window trimming and summary generation.

```mermaid
flowchart TD
    MSG[Add New User / Model Message to SQLite] --> CHK{Active Messages > max_messages?}
    
    CHK -->|No| OK[Retain History Intact]
    CHK -->|Yes| TRIM[Calculate trim_count = total - 4]
    
    TRIM --> GET[Fetch Oldest trim_count Messages]
    GET --> SUMM[Pass Segment to gemini-2.5-flash\nGenerate Updated Running Summary]
    
    SUMM --> DB_SUMM[Update SQLite running_summaries Table]
    DB_SUMM --> DB_DEL[Delete Old Messages from SQLite chat_messages]
```

### Sliding Window Algorithm (`trim_and_summarize`)

1. **Threshold Check**: Checks active message count for `session_id`. If $\\le \\text{max_messages}$ (default: 8), no trimming is needed.
1. **Segment Extraction**: Selects oldest messages (all except the 4 most recent).
1. **Summarization**: Sends the previous running summary + trimmed segment to `gemini-2.5-flash` with a summarization prompt.
1. **Database Update**: Overwrites the `running_summaries` entry for `session_id` and deletes trimmed messages from `chat_messages`.
1. **Context Injection**: On subsequent queries, `memory.get_context_summary()` injects the summary paragraph at the top of the system prompt.
