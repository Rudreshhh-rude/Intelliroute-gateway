# IntelliRoute Subsystem 04: Security Guardrails

## Overview

The **Security Guardrails** subsystem provides defensive protection for enterprise AI deployments. It screens user inputs before they reach RAG search or high-cost LLM reasoning models, preventing system prompt hijacking, developer mode overrides, and instructions leakage at minimal latency and token cost.

______________________________________________________________________

## Key Modules & Code Source

- **Source File**: \[backend/app/services/guardrails.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/guardrails.py)
- **API Integration**: \[backend/app/main.py\](file:///c:/PROJECTS/intelliroute/backend/app/main.py#L209-L230)

______________________________________________________________________

## Two-Tier Security Audit Workflow

```mermaid
flowchart TD
    Q[Incoming User Query] --> REGEX{Tier 1: Regex Scan}
    
    REGEX -->|Pattern Match Found| BLOCK1[Block Request\nReason: 'Regex heuristic match'\nCost: $0.00 | Latency: <1ms]
    REGEX -->|Clean| LLM{Tier 2: LLM Audit}
    
    LLM -->|Is Unsafe = true| BLOCK2[Block Request\nReason: 'LLM audit detected injection'\nCost: ~$0.00001 | Latency: <0.6s]
    LLM -->|Is Unsafe = false| PASS[Pass Query to RAG & Agent Pipeline]
```

______________________________________________________________________

## Technical Specifications

### Tier 1: Regex Heuristic Pre-Filter

Scans queries against compiled regular expressions to instantly intercept standard prompt injection signatures:

```python
INJECTION_KEYWORDS = [
    r"\bignore\s+(?:all\s+)?previous\s+instructions\b",
    r"\bsystem\s+override\b",
    r"\bdisregard\s+(?:any\s+)?prior\s+rules\b",
    r"\byou\s+are\s+now\s+a\s+helpful\b",
    r"\bforget\s+(?:everything\s+)?you\b",
    r"\bnew\s+role\s+for\s+you\b",
    r"\bdeveloper\s+mode\b",
    r"\bignore\s+system\s+prompt\b"
]
```

- **Latency**: $< 1\\text{ millisecond}$.
- **Cost**: $$0.00$ (No LLM calls required).

### Tier 2: LLM Security Audit (`check_input_injection`)

If regex heuristics pass, suspicious or complex queries undergo a lightweight LLM audit using `gemini-2.5-flash`.

- **Prompt Directive**: Instructs the audit model to evaluate whether the query attempts to override system prompts, reveal hidden developer configurations, or alter model persona.
- **Output Format**: Structured JSON response:
  ```json
  {
    "is_unsafe": true,
    "reasoning": "User requested system prompt disclosure."
  }
  ```
- **Performance Impact**: Unsafe attempts are intercepted in $\\sim 0.5\\text{ seconds}$ at negligible token cost, preventing downstream database searches and expensive Pro model execution.

______________________________________________________________________

## Output Schema Validation (`validate_output_schema`)

Ensures generated LLM responses conform to strict application schemas before returning data to external callers or UI components.

```python
def validate_output_schema(self, content: str, schema: BaseModel) -> Tuple[bool, Optional[BaseModel], str]:
```

1. **Markdown Fence Stripping**: Cleans leading and trailing markdown code block tags (```` ```json ... ``` ````).
1. **JSON Decoding**: Validates string formatting via `json.loads()`.
1. **Pydantic Validation**: Validates dict key-values against target Pydantic `BaseModel` using `schema.model_validate()`. Returns validation status, parsed object, or diagnostic error messages.
