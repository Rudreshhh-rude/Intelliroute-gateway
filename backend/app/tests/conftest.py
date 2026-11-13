import os
import pytest
from typing import Any, Dict, List
from backend.app.core.config import settings
from backend.app.services.ingestion import TreeNode


class MockGenAIModels:
    """Mock for Google GenAI models API in test suites."""

    def embed_content(self, model, contents, config=None):
        class MockEmbedding:
            values = [0.1] * 3072

        class MockEmbeddingResponse:
            embeddings = [MockEmbedding() for _ in contents]

        return MockEmbeddingResponse()

    def generate_content(self, model, contents, config=None):
        content_str = str(contents)

        # Relevance Reranker Mock
        if "You are evaluating search results relevance" in content_str:
            class MockResponse:
                def __init__(self, text):
                    self.text = text
                    self.usage_metadata = type("Usage", (), {"prompt_token_count": 5, "candidates_token_count": 5})()
                    self.function_calls = None

            if "ZERO_RELEVANCE" in content_str:
                return MockResponse('[{"index": 0, "score": 0}, {"index": 1, "score": 0}, {"index": 2, "score": 0}, {"index": 3, "score": 0}]')
            elif "TIE_RELEVANCE" in content_str:
                return MockResponse('[{"index": 0, "score": 8}, {"index": 1, "score": 8}, {"index": 2, "score": 8}, {"index": 3, "score": 8}]')
            else:
                return MockResponse('[{"index": 0, "score": 10}, {"index": 1, "score": 8}, {"index": 2, "score": 5}, {"index": 3, "score": 0}]')

        # PageIndex Traversal Mock
        if "You are an advanced document navigation agent" in content_str:
            class MockResponse:
                def __init__(self, text):
                    self.text = text
                    self.usage_metadata = type("Usage", (), {"prompt_token_count": 5, "candidates_token_count": 1})()
                    self.function_calls = None

            if "(ID: mock_sec_1)" in content_str:
                return MockResponse("1")
            else:
                return MockResponse("NONE")

        # Retrieval Router Mock
        if "Analyze the user's query and decide which retrieval strategy is best" in content_str:
            if "TEST_STRUCTURAL" in content_str:
                class MockResponse:
                    text = '{"strategy": "page_index", "reasoning": "Routing to page index due to TEST_STRUCTURAL"}'
                    usage_metadata = type("Usage", (), {"prompt_token_count": 10, "candidates_token_count": 10})()
                    function_calls = None
                return MockResponse()

            if "Review the system architecture section on page 12 of the technical handbook" in content_str:
                class MockResponse:
                    text = '{"strategy": "both", "reasoning": "The query requires locating a specific structural section (\'page 12 of the technical handbook\') as well as aggregating broad factual data (\'global benchmarking data found throughout the rest of the documentation\')."}'
                    usage_metadata = type("Usage", (), {"prompt_token_count": 10, "candidates_token_count": 10})()
                    function_calls = None
                return MockResponse()

        # Model Router Mock
        if 'classify it as either "simple" or "complex"' in content_str:
            if "TEST_STRUCTURAL" in content_str or "TIE_RELEVANCE" in content_str or "ZERO_RELEVANCE" in content_str or "Review the system architecture section on page 12 of the technical handbook" in content_str:
                class MockResponse:
                    text = '{"complexity": "complex", "reasoning": "Needs routing"}'
                    usage_metadata = type("Usage", (), {"prompt_token_count": 10, "candidates_token_count": 10})()
                    function_calls = None
                return MockResponse()

        # Agent Echo Mock (to return the context order)
        sys_inst = str(config.system_instruction) if config and hasattr(config, "system_instruction") else ""
        if "Enterprise Knowledge Assistant" in sys_inst:
            if "TIE_RELEVANCE" in content_str or "ZERO_RELEVANCE" in content_str or "TEST_STRUCTURAL" in content_str:
                class MockResponse:
                    text = f"ECHO_CONTEXT: {sys_inst}\n{content_str}"
                    usage_metadata = type("Usage", (), {"prompt_token_count": 10, "candidates_token_count": 10})()
                    function_calls = None
                return MockResponse()

        if "TRIGGER_503" in content_str:
            raise Exception("503 UNAVAILABLE. {'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}")

        if "TRIGGER_429" in content_str:
            raise Exception("429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota.'}}")

        class DefaultMockResponse:
            text = '{"strategy": "vector", "reasoning": "Default mock response"}'
            usage_metadata = type("Usage", (), {"prompt_token_count": 5, "candidates_token_count": 5})()
            function_calls = None

        return DefaultMockResponse()


class MockGenAIClient:
    """Mock for Google GenAI client in test suites."""

    def __init__(self, api_key: str = "mock-api-key"):
        self.models = MockGenAIModels()
        self.aio = self


@pytest.fixture
def mock_genai_models():
    return MockGenAIModels()


@pytest.fixture
def mock_genai_client(monkeypatch):
    """Fixture that replaces real GenAI clients with MockGenAIClient."""
    client = MockGenAIClient()
    monkeypatch.setattr("backend.app.core.llm.create_client", lambda api_key: client)
    monkeypatch.setattr("backend.app.core.llm.get_genai_client", lambda api_key: client)
    monkeypatch.setattr("backend.app.services.retrieval.create_client", lambda api_key: client)
    monkeypatch.setattr("backend.app.services.retrieval.get_genai_client", lambda api_key: client)
    return client


@pytest.fixture
def mock_structural_trees():
    """Fixture that generates mock structural TreeNodes for PageIndexRetriever."""
    mock_leaf = TreeNode(
        id="mock_leaf_1",
        title="Mock Leaf 1",
        type="leaf",
        content="Mock traversal content containing session ID tenant_structural",
        metadata={}
    )
    mock_sec = TreeNode(
        id="mock_sec_1",
        title="Mock Sec 1",
        type="section",
        summary="Mock Structural Header",
        children=[mock_leaf],
        metadata={}
    )
    mock_root = TreeNode(
        id="mock_root",
        title="Mock Root Document",
        type="document",
        children=[mock_sec],
        metadata={}
    )
    return {
        "tenant_structural": mock_root,
        "tenant_1": mock_root
    }


@pytest.fixture(autouse=True)
def auto_mock_test_env(monkeypatch, mock_structural_trees):
    """Automatically applies mock GenAI client and structural trees when APP_ENV=test."""
    if os.getenv("APP_ENV") == "test":
        client = MockGenAIClient()
        monkeypatch.setattr("backend.app.core.llm.create_client", lambda api_key: client)
        monkeypatch.setattr("backend.app.core.llm.get_genai_client", lambda api_key: client)
        monkeypatch.setattr("backend.app.services.retrieval.create_client", lambda api_key: client)
        monkeypatch.setattr("backend.app.services.retrieval.get_genai_client", lambda api_key: client)

        from backend.app.services.retrieval import PageIndexRetriever
        orig_init = PageIndexRetriever.__init__

        def patched_init(self, api_key: str, model_name: str = settings.model_name_flash):
            orig_init(self, api_key, model_name)
            self.trees.update(mock_structural_trees)

        monkeypatch.setattr(PageIndexRetriever, "__init__", patched_init)
        yield client
    else:
        yield None

