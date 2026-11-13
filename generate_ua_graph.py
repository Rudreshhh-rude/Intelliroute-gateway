import os
import ast
import json
from datetime import datetime, timezone

def generate_graph():
    root_dir = os.path.abspath(".")
    commit_hash = "5338c3ab33ee639a7d178d774b371374b267d397"
    now_iso = datetime.now(timezone.utc).isoformat()

    project_meta = {
        "name": "intelliroute-v2",
        "description": "IntelliRoute v2: Adaptive Enterprise Knowledge & Action Assistant with dual-retrieval routing, semantic caching, token-bucket rate limiting, prompt injection guardrails, and observability telemetry.",
        "languages": ["python", "html", "javascript", "sql", "markdown"],
        "frameworks": ["fastapi", "chromadb", "google-genai", "pydantic", "sqlite3", "tenacity", "uvicorn"],
        "analyzedAt": now_iso,
        "gitCommitHash": commit_hash
    }

    nodes = []
    edges = []
    analyzed_files = []

    # Map of module name to file path
    module_to_file = {
        "backend.app.main": "backend/app/main.py",
        "backend.app.core.config": "backend/app/core/config.py",
        "backend.app.core.llm": "backend/app/core/llm.py",
        "backend.app.services.agent": "backend/app/services/agent.py",
        "backend.app.services.cache": "backend/app/services/cache.py",
        "backend.app.services.database": "backend/app/services/database.py",
        "backend.app.services.guardrails": "backend/app/services/guardrails.py",
        "backend.app.services.ingest": "backend/app/services/ingest.py",
        "backend.app.services.ingestion": "backend/app/services/ingestion.py",
        "backend.app.services.rate_limiter": "backend/app/services/rate_limiter.py",
        "backend.app.services.retrieval": "backend/app/services/retrieval.py",
        "backend.app.services.routing": "backend/app/services/routing.py",
    }

    file_summaries = {
        "backend/app/main.py": "Central FastAPI application orchestration, route endpoints (/api/chat, /api/ingest), authentication dependencies, and Trace Inspector UI.",
        "backend/app/core/config.py": "Application settings and environment variable validation powered by Pydantic Settings.",
        "backend/app/core/llm.py": "Google GenAI asynchronous client lifecycle management, Tenacity exponential backoff retries, and JSON parsing.",
        "backend/app/services/agent.py": "Multi-turn conversational agent loop, tool function execution, and conversation memory distillation.",
        "backend/app/services/cache.py": "Semantic caching using ChromaDB cosine similarity with session isolation metadata filtering.",
        "backend/app/services/database.py": "SQLite schema initialization, API key management, chat message persistence, and observability route metrics logging.",
        "backend/app/services/guardrails.py": "Regex heuristics and LLM prompt injection security audits with Pydantic output schema validation.",
        "backend/app/services/ingest.py": "CLI bootstrapping script to chunk and index corpus text files into ChromaDB.",
        "backend/app/services/ingestion.py": "Document parsing, recursive character text chunking, and structural document tree builders for Markdown and PDF.",
        "backend/app/services/rate_limiter.py": "Token-bucket rate limiter enforcing burst capacity and continuous refill rates per API key.",
        "backend/app/services/retrieval.py": "Dual-retrieval engine supporting dense vector search, hierarchical tree traversal (PageIndex), relevance reranking, and strategy routing.",
        "backend/app/services/routing.py": "Speculative complexity classification router, multi-model tiering (Flash vs Pro), fallback downgrades, and token cost tracking.",
    }

    # Walk through target files
    for mod_name, rel_path in module_to_file.items():
        full_path = os.path.join(root_dir, rel_path.replace("/", os.sep))
        if not os.path.exists(full_path):
            continue

        analyzed_files.append(rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            code = f.read()

        try:
            tree = ast.parse(code, filename=rel_path)
        except Exception as e:
            print(f"Failed to parse {rel_path}: {e}")
            continue

        file_node_id = f"file:{rel_path}"
        line_count = len(code.splitlines())
        complexity = "complex" if line_count > 300 else ("moderate" if line_count > 100 else "simple")

        nodes.append({
            "id": file_node_id,
            "type": "file",
            "name": os.path.basename(rel_path),
            "summary": file_summaries.get(rel_path, f"Source file {rel_path}"),
            "tags": ["backend", rel_path.split("/")[2] if len(rel_path.split("/")) > 2 else "core"],
            "complexity": complexity,
            "filePath": rel_path,
            "lineRange": [1, line_count]
        })

        # Scan AST for classes and functions
        for item in tree.body:
            if isinstance(item, ast.ClassDef):
                cls_node_id = f"class:{rel_path}:{item.name}"
                cls_doc = ast.get_docstring(item) or f"Class {item.name}"
                nodes.append({
                    "id": cls_node_id,
                    "type": "class",
                    "name": item.name,
                    "summary": cls_doc.split("\n")[0],
                    "tags": ["class", os.path.basename(rel_path).replace(".py", "")],
                    "complexity": "moderate" if len(item.body) > 5 else "simple",
                    "filePath": rel_path,
                    "lineRange": [item.lineno, getattr(item, "end_lineno", item.lineno)]
                })
                edges.append({
                    "source": file_node_id,
                    "target": cls_node_id,
                    "type": "contains",
                    "description": f"{rel_path} defines class {item.name}",
                    "weight": 1.0
                })

                # Methods inside class
                for sub in item.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        method_node_id = f"function:{rel_path}:{item.name}.{sub.name}"
                        method_doc = ast.get_docstring(sub) or f"Method {item.name}.{sub.name}"
                        nodes.append({
                            "id": method_node_id,
                            "type": "function",
                            "name": f"{item.name}.{sub.name}",
                            "summary": method_doc.split("\n")[0],
                            "tags": ["method", "async" if isinstance(sub, ast.AsyncFunctionDef) else "sync"],
                            "complexity": "moderate" if len(sub.body) > 10 else "simple",
                            "filePath": rel_path,
                            "lineRange": [sub.lineno, getattr(sub, "end_lineno", sub.lineno)]
                        })
                        edges.append({
                            "source": cls_node_id,
                            "target": method_node_id,
                            "type": "contains",
                            "description": f"{item.name} defines method {sub.name}",
                            "weight": 1.0
                        })

            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn_node_id = f"function:{rel_path}:{item.name}"
                fn_doc = ast.get_docstring(item) or f"Function {item.name}"
                nodes.append({
                    "id": fn_node_id,
                    "type": "function",
                    "name": item.name,
                    "summary": fn_doc.split("\n")[0],
                    "tags": ["function", "async" if isinstance(item, ast.AsyncFunctionDef) else "sync"],
                    "complexity": "moderate" if len(item.body) > 10 else "simple",
                    "filePath": rel_path,
                    "lineRange": [item.lineno, getattr(item, "end_lineno", item.lineno)]
                })
                edges.append({
                    "source": file_node_id,
                    "target": fn_node_id,
                    "type": "contains",
                    "description": f"{rel_path} defines function {item.name}",
                    "weight": 1.0
                })

            elif isinstance(item, ast.ImportFrom):
                if item.module:
                    for target_mod, target_file in module_to_file.items():
                        if item.module == target_mod or item.module.startswith(target_mod):
                            edges.append({
                                "source": file_node_id,
                                "target": f"file:{target_file}",
                                "type": "imports",
                                "description": f"{rel_path} imports from {target_file}",
                                "weight": 0.8
                            })

    # High-level architecture and invocation edges
    explicit_edges = [
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/rate_limiter.py:RateLimiter.is_allowed", "calls", "Enforces burst limit and refill tokens"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/cache.py:SemanticCache.lookup", "calls", "Queries semantic vector cache for exact/similar query hit"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/guardrails.py:Guardrails.check_input_injection", "calls", "Audits ambiguous queries for prompt injection"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/retrieval.py:RetrievalRouter.route", "calls", "Classifies query into vector, page_index, both, or none"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/retrieval.py:VectorRetriever.query", "calls", "Retrieves semantic vector chunks from ChromaDB"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/retrieval.py:PageIndexRetriever.traverse", "calls", "Traverses hierarchical document outline tree"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/retrieval.py:RelevanceReranker.rerank", "calls", "Scores and filters top retrieved snippets"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/agent.py:AgentEngine.run_agent_loop", "calls", "Dispatches to agent execution loop"),
        ("function:backend/app/main.py:chat_endpoint", "function:backend/app/services/agent.py:ConversationMemory.trim_and_summarize", "calls", "Trims old messages and updates running summary"),
        ("function:backend/app/services/agent.py:AgentEngine.run_agent_loop", "function:backend/app/services/routing.py:ModelRouter.classify_query", "calls", "Determines complexity (simple vs complex)"),
        ("function:backend/app/services/agent.py:AgentEngine.run_agent_loop", "function:backend/app/core/llm.py:_call_gemini_with_retry", "calls", "Generates final model response with function calling"),
        ("function:backend/app/services/routing.py:ModelRouter.classify_query", "function:backend/app/core/llm.py:_call_gemini_with_retry", "calls", "Runs fast Flash complexity classification"),
        ("function:backend/app/services/retrieval.py:RetrievalRouter.route", "function:backend/app/core/llm.py:_call_gemini_with_retry", "calls", "Runs retrieval strategy selection"),
        ("function:backend/app/services/retrieval.py:PageIndexRetriever.traverse", "function:backend/app/core/llm.py:_call_gemini_with_retry", "calls", "Selects child node in document tree"),
        ("function:backend/app/services/retrieval.py:RelevanceReranker.rerank", "function:backend/app/core/llm.py:_call_gemini_with_retry", "calls", "Performs batch relevance scoring"),
        ("function:backend/app/services/guardrails.py:Guardrails.check_input_injection", "function:backend/app/core/llm.py:_call_gemini_with_retry", "calls", "Executes LLM security audit on high-entropy prompts"),
        ("function:backend/app/services/routing.py:ObservabilityRegistry.log_transaction", "function:backend/app/services/database.py:log_route_metrics", "calls", "Persists transaction telemetry into SQLite"),
    ]

    for src, tgt, edge_type, desc in explicit_edges:
        edges.append({
            "source": src,
            "target": tgt,
            "type": edge_type,
            "description": desc,
            "weight": 0.95
        })

    # Define Architecture Layers
    layers = [
        {
            "id": "layer_presentation_api",
            "name": "API & Presentation Layer",
            "description": "FastAPI application entrypoint, REST endpoints (/api/chat, /api/ingest, /api/metrics), auth middleware, and HTML Trace Inspector.",
            "nodeIds": [
                "file:backend/app/main.py",
                "function:backend/app/main.py:chat_endpoint",
                "function:backend/app/main.py:verify_api_key",
                "function:backend/app/main.py:ingest_document",
                "function:backend/app/main.py:get_metrics_summary",
                "function:backend/app/main.py:view_trace_inspector"
            ]
        },
        {
            "id": "layer_security_governance",
            "name": "Security & Traffic Governance",
            "description": "Pre-execution security auditing, regex heuristics, LLM prompt injection defenses, Pydantic schema validation, and token-bucket rate limiting.",
            "nodeIds": [
                "file:backend/app/services/guardrails.py",
                "class:backend/app/services/guardrails.py:Guardrails",
                "function:backend/app/services/guardrails.py:Guardrails.check_input_injection",
                "function:backend/app/services/guardrails.py:Guardrails.validate_output_schema",
                "file:backend/app/services/rate_limiter.py",
                "class:backend/app/services/rate_limiter.py:RateLimiter"
            ]
        },
        {
            "id": "layer_caching_persistence",
            "name": "Semantic Caching & State Persistence",
            "description": "ChromaDB-backed semantic cache with cosine similarity & session isolation, alongside SQLite relational persistence for API keys, chat history, and telemetry.",
            "nodeIds": [
                "file:backend/app/services/cache.py",
                "class:backend/app/services/cache.py:SemanticCache",
                "file:backend/app/services/database.py",
                "function:backend/app/services/database.py:init_db",
                "function:backend/app/services/database.py:get_api_key",
                "function:backend/app/services/database.py:log_route_metrics"
            ]
        },
        {
            "id": "layer_retrieval_rag",
            "name": "Dual-Retrieval & RAG Engine",
            "description": "Multi-strategy document retrieval combining dense vector similarity search, agentic hierarchical tree traversal (PageIndex), and batch relevance reranking.",
            "nodeIds": [
                "file:backend/app/services/retrieval.py",
                "class:backend/app/services/retrieval.py:VectorRetriever",
                "class:backend/app/services/retrieval.py:PageIndexRetriever",
                "class:backend/app/services/retrieval.py:RelevanceReranker",
                "class:backend/app/services/retrieval.py:RetrievalRouter",
                "file:backend/app/services/ingestion.py"
            ]
        },
        {
            "id": "layer_routing_observability",
            "name": "Model Routing & Observability",
            "description": "Dynamic query complexity classification, cost-optimized tiering (Flash vs Pro), automatic fallback downgrades, and real-time token/cost telemetry.",
            "nodeIds": [
                "file:backend/app/services/routing.py",
                "class:backend/app/services/routing.py:ModelRouter",
                "class:backend/app/services/routing.py:TokenTracker",
                "class:backend/app/services/routing.py:RouteMetrics",
                "class:backend/app/services/routing.py:ObservabilityRegistry"
            ]
        },
        {
            "id": "layer_agent_orchestration",
            "name": "Agent Engine & Memory Management",
            "description": "Conversational agent engine executing Zero-Shot/Chain-of-Thought prompts, customer support and export tools, and running conversation memory summarization.",
            "nodeIds": [
                "file:backend/app/services/agent.py",
                "class:backend/app/services/agent.py:AgentEngine",
                "class:backend/app/services/agent.py:ConversationMemory"
            ]
        },
        {
            "id": "layer_core_infrastructure",
            "name": "Core LLM & Resilience Infrastructure",
            "description": "Google GenAI asynchronous client factory, non-blocking Tenacity exponential backoff retries, and centralized application settings.",
            "nodeIds": [
                "file:backend/app/core/llm.py",
                "function:backend/app/core/llm.py:_call_gemini_with_retry",
                "function:backend/app/core/llm.py:get_genai_client",
                "file:backend/app/core/config.py",
                "class:backend/app/core/config.py:Settings"
            ]
        }
    ]

    # Define Guided Onboarding Tour
    tour = [
        {
            "order": 1,
            "title": "Entry Point & API Gateway",
            "description": "FastAPI application entrypoint serving /api/chat and the interactive HTML Trace Inspector UI.",
            "nodeIds": ["file:backend/app/main.py", "function:backend/app/main.py:chat_endpoint"]
        },
        {
            "order": 2,
            "title": "Token Bucket Rate Limiting & Fast Security Guardrails",
            "description": "Requests are throttled via token-bucket rate limiting before passing through regex heuristic checks and LLM prompt injection audits.",
            "nodeIds": ["file:backend/app/services/rate_limiter.py", "file:backend/app/services/guardrails.py"]
        },
        {
            "order": 3,
            "title": "ChromaDB Semantic Caching with Session Isolation",
            "description": "Frequent queries are matched using cosine similarity in ChromaDB with metadata session filtering, bypassing downstream inference on cache hits.",
            "nodeIds": ["file:backend/app/services/cache.py", "class:backend/app/services/cache.py:SemanticCache"]
        },
        {
            "order": 4,
            "title": "Dual-Retrieval Routing & PageIndex Tree Traversal",
            "description": "RetrievalRouter intelligently selects between dense vector search and hierarchical document tree traversal (PageIndex) for structured technical documents.",
            "nodeIds": ["file:backend/app/services/retrieval.py", "class:backend/app/services/retrieval.py:PageIndexRetriever"]
        },
        {
            "order": 5,
            "title": "Speculative Complexity Model Routing",
            "description": "Queries are classified as simple or complex on the fast Flash model, routing complex queries to Pro and routine queries to Flash for 80% cost savings.",
            "nodeIds": ["file:backend/app/services/routing.py", "class:backend/app/services/routing.py:ModelRouter"]
        },
        {
            "order": 6,
            "title": "Non-Blocking Asynchronous Tenacity LLM Infrastructure",
            "description": "External Gemini calls use client.aio with Tenacity exponential retries, yielding execution to the event loop and preventing Uvicorn thread starvation.",
            "nodeIds": ["file:backend/app/core/llm.py", "function:backend/app/core/llm.py:_call_gemini_with_retry"]
        },
        {
            "order": 7,
            "title": "Agent Execution Loop & Long-Term Memory Distillation",
            "description": "Synthesizes responses with tool calling, validates output schemas, logs observability metrics to SQLite, and condenses chat history.",
            "nodeIds": ["file:backend/app/services/agent.py", "file:backend/app/services/database.py"]
        }
    ]

    knowledge_graph = {
        "version": "1.0.0",
        "kind": "codebase",
        "project": project_meta,
        "nodes": nodes,
        "edges": edges,
        "layers": layers,
        "tour": tour
    }

    meta = {
        "version": "1.0.0",
        "lastAnalyzedAt": now_iso,
        "gitCommitHash": commit_hash,
        "analyzedFiles": len(analyzed_files)
    }

    # Save to .ua and .understand-anything
    for out_dir in [".ua", ".understand-anything"]:
        os.makedirs(out_dir, exist_ok=True)
        kg_path = os.path.join(out_dir, "knowledge-graph.json")
        meta_path = os.path.join(out_dir, "meta.json")

        with open(kg_path, "w", encoding="utf-8") as f:
            json.dump(knowledge_graph, f, indent=2)

        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

        print(f"Generated {kg_path} ({len(nodes)} nodes, {len(edges)} edges, {len(layers)} layers, {len(tour)} tour steps)")
        print(f"Generated {meta_path} ({len(analyzed_files)} analyzed files)")

if __name__ == "__main__":
    generate_graph()

