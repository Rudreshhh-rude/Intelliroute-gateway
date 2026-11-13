# IntelliRoute Subsystem 01: Ingestion Pipeline & Document Parsing

## Overview

The **Ingestion Pipeline** is responsible for extracting, chunking, and index-structuring incoming enterprise documents (Markdown and PDF). It prepares data for both the **Vector DB Engine** (unstructured semantic search) and the **PageIndex Structural Engine** (hierarchical document outline navigation).

______________________________________________________________________

## Key Modules & Code Source

- **Source File**: \[backend/app/services/ingestion.py\](file:///c:/PROJECTS/intelliroute/backend/app/services/ingestion.py)
- **API Route**: `POST /api/ingest` in \[backend/app/main.py\](file:///c:/PROJECTS/intelliroute/backend/app/main.py#L85-L160)

______________________________________________________________________

## Data Models

### 1. `Document`

A standard wrapper for text content and associated metadata.

```python
class Document(BaseModel):
    text: str
    metadata: Dict[str, Any]
```

### 2. `TreeNode`

A hierarchical node representing document sections, headers, pages, or chapters for structural RAG.

```python
class TreeNode(BaseModel):
    id: str
    title: str
    type: str  # "document", "chapter", "section", "page", "leaf"
    summary: Optional[str] = None
    content: Optional[str] = None
    metadata: Dict[str, Any] = {}
    children: List["TreeNode"] = []
```

______________________________________________________________________

## Core Components & Implementation

### 1. Recursive Character Text Splitter (`RecursiveCharacterTextSplitter`)

Splits text into overlapping chunks using a recursive priority list of separators (`["\n\n", "\n", " ", ""]`).

- **Chunk Size**: Default `1000` characters (configurable).
- **Chunk Overlap**: Default `200` characters.
- **Backtracking Overlap Logic**: When a chunk reaches maximum capacity, the splitter backtracks through preceding split parts to maintain continuous context across boundaries.

```python
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.split_documents([doc])
```

### 2. PDF Extractor (`parse_pdf`)

Parses PDF files page-by-page using `pypdf.PdfReader`.

- Extracts text per page.
- Attaches metadata: `source`, `file_path`, `page_number`, and `file_type: "pdf"`.
- Returns a list of `Document` objects representing individual pages.

### 3. Stack-Based Markdown Header Parser (`build_markdown_structural_tree`)

Converts Markdown documents (`.md`) into a nested `TreeNode` index by parsing ATX headings (`# H1`, `## H2`, `### H3`, etc.).

- **Parser Algorithm**: Uses a stack of `(heading_level, TreeNode)` tuples.
- **Heading Identification**: Scans lines with regex `^(#{1,6})\s+(.*)$`.
- **Stack Management**: When a header of level $L$ is encountered, the parser pops all stack nodes with level $\\ge L$ until it finds the parent node with level $< L$.
- **Text Accumulation & Summarization**: Text under a heading is accumulated and attached to the active node. The first 250 characters are automatically extracted into `TreeNode.summary`.

______________________________________________________________________

## API Flow: `POST /api/ingest`

1. **Upload Handling**: Accepts `.md` or `.pdf` uploads via `MultipartForm`.
1. **Session Assignment**: If `session_id` is missing, auto-generates `session_anon_<hash>`.
1. **Processing**:

- If `.md`: Splits text using `RecursiveCharacterTextSplitter`, builds structural tree (`build_markdown_structural_tree`), exports tree JSON to `<filename>_tree.json`, and loads index into `PageIndexRetriever`.
- If `.pdf`: Extracts page documents via `parse_pdf`.

4. **Vector Embedding**: Tags each chunk with `session_id` and registers chunks in ChromaDB via `VectorRetriever.add_documents()`.
1. **Registry Log**: Updates in-memory `ingested_files_registry[session_id]` with file metadata, chunk counts, and duration.
