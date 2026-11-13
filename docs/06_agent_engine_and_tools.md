# IntelliRoute Subsystem 06: Agent Engine & Function Calling

## Overview

The **Agent Engine** (`AgentEngine`) coordinates conversation execution, dynamic prompting, context injection, and function calling tools. It interprets user intent, formats history, and executes external functions when requested by the model.

______________________________________________________________________

## Key Modules & Code Source

- **Source File**: \[backend/app/services/agent.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/agent.py)
- **SDK Integration**: Google GenAI SDK (`google.genai`, `types.GenerateContentConfig`)

______________________________________________________________________

## Dynamic System Prompts

IntelliRoute selects prompt strategies dynamically based on query complexity classification:

### 1. Zero-Shot System Prompt (`ZERO_SHOT_SYSTEM`)

Used for **simple factual queries**. Directs the model to provide concise, direct answers using retrieved document context.

```text
You are a helpful, factual Enterprise Knowledge Assistant.
Answer the user's query directly and concisely using the retrieved context.
Context:
{context}

If the context does not contain the answer, say "I cannot find the answer in the provided documents." and offer to create a support ticket using the create_support_ticket tool.
```

### 2. Chain-of-Thought System Prompt (`COT_SYSTEM`)

Used for **complex analytical queries**. Forces the model to generate a step-by-step reasoning block before formulating the final answer.

```text
You are an advanced Enterprise Knowledge Assistant.
To answer the user's query, you must show your logical reasoning step-by-step.
Context:
{context}

Follow these rules:
1. Explain your logical reasoning in a "Reasoning Process:" block.
2. Formulate your final answer based on the reasoning in the context.
3. Be precise, thorough, and point out any gaps or ambiguities in the documents.
```

______________________________________________________________________

## Function Calling Tool Registry (`TOOLS_MAP`)

IntelliRoute exposes Python functions to the Gemini model using function declarations (`types.GenerateContentConfig(tools=tools_list)`).

```mermaid
flowchart TD
    MODEL[Gemini Model Response] --> CALL{Function Call Requested?}
    
    CALL -->|Yes| MAP[Look up Tool in TOOLS_MAP]
    MAP -->|create_support_ticket| T1[Execute create_support_ticket\nGenerate TICKET-ID & JSON]
    MAP -->|export_summary_json| T2[Execute export_summary_json\nWrite JSON file under test_outputs/]
    
    T1 & T2 --> RET[Pass Function Response back to Gemini]
    RET --> FINAL[Model Formulates Final User Answer]
    
    CALL -->|No| OUT[Return Direct Model Response]
```

### Tool Definitions

#### 1. `create_support_ticket`

Creates a customer support ticket in the helpdesk system.

- **Arguments**: `title` (str), `description` (str), `priority` (str: low, medium, high).
- **Return Format**:
  ```json
  {
    "status": "success",
    "message": "Support ticket created successfully.",
    "ticket": {
      "ticket_id": "TICKET-1741234567",
      "title": "...",
      "description": "...",
      "priority": "high",
      "status": "open",
      "created_at": 1741234567.0
    }
  }
  ```

#### 2. `export_summary_json`

Exports a text summary into a structured JSON file on disk under `test_outputs/<filename>`.

- **Arguments**: `summary` (str), `filename` (str).
- **Return Format**:
  ```json
  {
    "status": "success",
    "message": "Summary exported successfully to file: summary.json",
    "file_path": "/path/to/test_outputs/summary.json",
    "exported_data": {
      "summary_content": "...",
      "exported_at": 1741234567.0,
      "status": "success"
    }
  }
  ```

______________________________________________________________________

## Agent Loop Execution Flow (`run_agent_loop`)

1. **Complexity Audit**: Passes query to `ModelRouter.classify_query()`.
1. **Model Selection**: Chooses `gemini-2.5-flash` or `gemini-2.5-pro`.
1. **Prompt Construction**: Formulates system instructions (Zero-Shot vs CoT) and prepends running memory summary if present.
1. **History Formatting**: Converts `ConversationMemory` messages into Gemini SDK `types.Content` objects.
1. **Inference & Function Execution**: Calls `_call_gemini_with_retry`. If `response.function_calls` exists, dispatches the tool call from `TOOLS_MAP`, passes the function response back to Gemini, and collects the finalized response text.
1. **Metrics Logging**: Constructs `RouteMetrics` and logs transaction details to `ObservabilityRegistry`.
