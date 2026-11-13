# IntelliRoute Subsystem 03: Model Routing & Cost Observability

## Overview

The **Model Router** is the centerpiece of IntelliRoute's cost optimization architecture. It dynamically audits incoming user queries and routes simple factual questions to fast, inexpensive models while reserving premium reasoning models for complex analytical tasks. Every transaction tracks token usage, latency, and dollar cost in real time.

______________________________________________________________________

## Key Modules & Code Source

- **Source File**: \[backend/app/services/routing.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/routing.py)
- **Configuration**: `MODEL_NAME_FLASH`, `MODEL_NAME_PRO` in \[backend/app/core/config.py\](file:///c:/PROJECTS/intelliroute/backend/app/core/config.py)

______________________________________________________________________

## Model Classification Logic

```mermaid
flowchart TD
    Q[User Query] --> C[ModelRouter.classify_query]
    C -->|gemini-2.5-flash audit| DEC{Complexity?}
    
    DEC -->|simple| FLASH[gemini-2.5-flash\n$0.075 / 1M Input | $0.30 / 1M Output]
    DEC -->|complex| PRO[gemini-2.5-pro\n$1.25 / 1M Input | $5.00 / 1M Output]
    
    FLASH & PRO --> TRK[TokenTracker\nCalculate Cost USD]
    TRK --> REG[ObservabilityRegistry\nPersist to SQLite route_metrics]
```

### Classification Rules

1. **Simple Queries** (`simple`):

- Definition lookups, factual extractions, short summaries of single topics, greetings.
- *Example*: *"What is the refill rate of the rate limiter?"*
- *Target Model*: `gemini-2.5-flash`

2. **Complex Queries** (`complex`):

- Ambiguous prompts, synthesis across multiple sections, multi-step code generation, logical reasoning, troubleshooting.
- *Example*: *"Compare role-based access control with standard writer roles and write a python script to implement it."*
- *Target Model*: `gemini-2.5-pro`

______________________________________________________________________

## Cost Calculation Model (`TokenTracker`)

IntelliRoute maintains an estimated token pricing table per million tokens:

| Model Family | Input Price / 1M Tokens | Output Price / 1M Tokens |
| :--- | :--- | :--- |
| **Gemini Flash** (`gemini-2.5-flash`, `gemini-3.5-flash`, `gemini-2.0-flash`) | **$0.075** | **$0.30** |
| **Gemini Pro** (`gemini-2.5-pro`, `gemini-1.5-pro`) | **$1.25** | **$5.00** |

```python
class TokenTracker:
    def add_usage(self, model: str, pt: int, ct: int):
        self.prompt_tokens += pt
        self.completion_tokens += ct
        pricing = MODEL_PRICING.get(model, DEFAULT_PRICING_FLASH)
        self.cost_usd += (pt * pricing["input"]) + (ct * pricing["output"])
```

______________________________________________________________________

## Data Models & Observability Registry

### 1. `RouteMetrics`

```python
class RouteMetrics(BaseModel):
    query: str
    classified_complexity: str  # "simple" or "complex"
    chosen_model: str           # "gemini-2.5-flash", "gemini-2.5-pro", etc.
    reasoning: str              # Explanation from classifier
    prompt_tokens: int
    completion_tokens: int
    latency_sec: float
    cost_usd: float
    timestamp: float
```

### 2. `ObservabilityRegistry`

Directs transaction logs to SQLite database table `route_metrics` via `database.log_route_metrics()` and exposes aggregation methods:

- `log_transaction(metrics: RouteMetrics)`: Inserts a single transaction record and logs summary metrics.
- `get_summary()`: Computes total queries, total cost USD, average latency, total tokens, simple vs complex counts, and model distribution statistics directly via SQL aggregate queries.
