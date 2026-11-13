# IntelliRoute Subsystem 02: Dual Retrieval Engine & PageIndex

## Overview

IntelliRoute features a **Dual Retrieval RAG Engine** that combines traditional vector semantic search (ChromaDB) with a structural document tree retriever (**PageIndex**). This dual mechanism ensures accurate retrieval across both unstructured document text and tightly structured technical manuals.

______________________________________________________________________

## Key Modules & Code Source

- **Source File**: \[backend/app/services/retrieval.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/retrieval.py)
- **Configuration**: `CHROMA_DB_PATH`, `EMBEDDING_MODEL` in \[backend/app/core/config.py\](file:///c:/PROJECTS/intelliroute/backend/app/core/config.py)

______________________________________________________________________

## Architecture & Components

```mermaid
flowchart TD
    Q[User Query] --> RR[RetrievalRouter]
    RR -->|Strategy: vector| VR[VectorRetriever\nChromaDB Vector Store]
    RR -->|Strategy: page_index| PIR[PageIndexRetriever\nStructural Tree Traversal]
    RR -->|Strategy: both| VR & PIR
    
    VR --> RER[RelevanceReranker\nBatch LLM Scoring]
    PIR --> RER
    
    RER --> CTX[Top-N Ranked Context Blocks]
```

______________________________________________________________________

## Detailed Components

### 1. Gemini Embedding Function (`GeminiEmbeddingFunction`)

Custom ChromaDB `EmbeddingFunction` class wrapping Google GenAI SDK `embed_content`.

- **Embedding Model**: Default `text-embedding-004` (or `gemini-embedding-2`).
- **Token Tracking**: Connects to `TokenTracker` to log embedding token usage ($1\\text{ token} \\approx 4\\text{ chars}$ fallback calculation if API metadata is omitted).

### 2. Vector Store Retriever (`VectorRetriever`)

Manages ChromaDB persistent local storage (`backend/chromadb_store`).

- **Collection Name**: `intelliroute_chunks`.
- **Metadata Sanitization**: Converts dict values into Chroma-supported scalar types (`str`, `int`, `float`, `bool`) or comma-separated strings before batch insertion.
- **Query Filtering**: Executes nearest-neighbor search with metadata filtering (e.g., `{"session_id": session_id}`). Supports single-key and multi-key `$and` filters.

### 3. PageIndex Structural Retriever (`PageIndexRetriever`)

Traverses hierarchical `TreeNode` outline indexes without relying on vector embeddings.

- **Auto-Dive Optimization**: Automatically skips redundant choice steps when a parent node has exactly one child node that possesses further children:
  ```python
  while len(current_node.children) == 1 and current_node.children[0].children:
      current_node = current_node.children[0]
      path.append(current_node.title)
  ```
- **LLM Navigation Agent**: Formulates a navigation prompt containing the current section title, summary, and subsection options. Asks `gemini-2.5-flash` to select the single best subsection index ($1, 2, 3...$) or return `"NONE"`.
- **Section Conversion**: Converts leaf node content into standard `Document` objects for downstream processing.

### 4. Relevance Reranker (`RelevanceReranker`)

Optimizes candidate retrieval snippets using a single-call batch relevance evaluation.

- **Batch Processing**: Groups all retrieved document snippets into a single prompt call to bypass Requests-Per-Minute (RPM) rate limits.
- **Structured Output**: Forces Gemini to output a JSON array of `{"index": int, "score": int}` (scores from 0 to 10).
- **Sorting**: Orders candidate documents by relevance score descending and selects the top $N$ snippets (default: `top_n=3`).

### 5. Retrieval Strategy Router (`RetrievalRouter`)

Determines the optimal retrieval strategy at runtime.

- **Fallback Logic**: If no structural tree exists for the current session, automatically defaults to `vector` search.
- **Strategies**:
- `vector`: Broad factual or semantic questions across documents.
- `page_index`: Structural queries referencing specific pages, sections, or tables of contents.
- `both`: Complex queries requiring both broad search and structural layout navigation.
- `none`: Conversational queries (greetings, general math) needing no document lookup.
