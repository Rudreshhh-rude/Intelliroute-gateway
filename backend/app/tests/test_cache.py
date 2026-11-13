import pytest
from unittest.mock import patch
from backend.app.services.cache import SemanticCache

@pytest.fixture
def cache():
    with patch("backend.app.services.cache.chromadb.PersistentClient"):
        with patch("backend.app.services.cache.GeminiEmbeddingFunction"):
            yield SemanticCache(api_key="test_key", threshold=0.85, max_size=10)

def test_cache_lookup_miss_empty(cache):
    cache.collection.query.return_value = {"documents": []}
    
    response, similarity = cache.lookup("Test query")
    assert response is None
    assert similarity is None

def test_cache_lookup_miss_below_threshold(cache):
    cache.collection.query.return_value = {
        "documents": [["Cached response"]],
        "distances": [[0.2]],
        "metadatas": [[{"response": "Cached response"}]]
    }
    
    response, similarity = cache.lookup("Test query")
    assert response is None
    assert similarity == 0.8

def test_cache_lookup_hit(cache):
    cache.collection.query.return_value = {
        "documents": [["Cached response"]],
        "distances": [[0.1]],
        "metadatas": [[{"response": "Cached response"}]]
    }
    
    response, similarity = cache.lookup("Test query")
    assert response == "Cached response"
    assert similarity == 0.9

def test_cache_update_and_eviction(cache):
    cache.collection.count.return_value = 11
    
    ids = [f"id{i}" for i in range(11)]
    metadatas = [{"timestamp": float(i)} for i in range(11)]
    cache.collection.get.return_value = {"ids": ids, "metadatas": metadatas}
    
    cache.update("New query", "New response")
    
    cache.collection.add.assert_called_once()
    cache.collection.delete.assert_called_once_with(ids=["id0"])

def test_cache_lookup_session_isolation(cache):
    cache.collection.query.return_value = {"documents": []}
    cache.lookup("Test query", session_id="tenant_merchant_42")
    cache.collection.query.assert_called_once_with(
        query_texts=["Test query"],
        n_results=1,
        where={"session_id": "tenant_merchant_42"}
    )
