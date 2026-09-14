import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from backend.app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

@patch("backend.app.main.database.get_api_key")
def test_verify_api_key_valid(mock_get_api_key):
    # 1. No key -> 401
    response = client.post("/api/chat", json={})
    assert response.status_code == 401
    
    # 2. Invalid key -> 401
    mock_get_api_key.return_value = None
    response = client.post("/api/chat", json={}, headers={"X-API-Key": "invalid_key"})
    assert response.status_code == 401

    # 3. Valid key -> Not 401 (might be 422 due to missing body fields, but auth passes)
    mock_get_api_key.return_value = {"key": "valid_key", "role": "Reader", "status": "active"}
    response = client.post("/api/chat", json={}, headers={"X-API-Key": "valid_key"})
    assert response.status_code != 401

@patch("backend.app.main.database.get_api_key")
@patch("backend.app.main.rate_limiter.is_allowed")
@patch("backend.app.main.guardrails.needs_llm_audit")
@patch("backend.app.main.semantic_cache.lookup")
@patch("backend.app.main.retrieval_router.route")
@patch("backend.app.main.agent_engine.run_agent_loop")
def test_chat_endpoint_happy_path(mock_run_agent_loop, mock_route, mock_cache_lookup, mock_needs_audit, mock_rate_limit, mock_get_api_key):
    mock_get_api_key.return_value = {"key": "valid_key", "role": "Reader", "status": "active"}
    mock_rate_limit.return_value = (True, 60.0)
    mock_needs_audit.return_value = False
    mock_cache_get = mock_cache_lookup
    mock_cache_get.return_value = (None, 0.0) # cached_response, similarity
    
    mock_route.return_value = ("none", "Mock reasoning")
    
    # Return (response_text, metrics, tool_calls)
    mock_metrics = MagicMock()
    mock_metrics.model_dump.return_value = {"chosen_model": "gemini-1.5-pro", "reasoning": "mock reasoning"}
    mock_metrics.reasoning = "mock reasoning"
    mock_run_agent_loop.return_value = ("Hello from Mock", mock_metrics, [])
    
    req_body = {
        "query": "Test query",
        "session_id": "test_session",
        "tenant_id": "test_tenant"
    }
    
    response = client.post("/api/chat", json=req_body, headers={"X-API-Key": "valid_key"})
    
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "Hello from Mock"
    assert data["metrics"]["chosen_model"] == "gemini-1.5-pro"

@patch("backend.app.main.database.get_api_key")
@patch("backend.app.main.rate_limiter.is_allowed")
def test_chat_endpoint_rate_limited(mock_rate_limit, mock_get_api_key):
    mock_get_api_key.return_value = {"key": "valid_key", "role": "Reader", "status": "active"}
    mock_rate_limit.return_value = (False, 0.0)
    
    req_body = {
        "query": "Test query",
        "session_id": "test_session",
        "tenant_id": "test_tenant"
    }
    
    response = client.post("/api/chat", json=req_body, headers={"X-API-Key": "valid_key"})
    
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]
