import pytest
import os
import time
from unittest.mock import patch
from backend.app.services.database import (
    init_db, get_api_key, add_api_key, revoke_api_key,
    log_route_metrics, get_metrics_summary,
    save_chat_message, get_chat_messages, trim_chat_messages,
    get_running_summary, update_running_summary
)

@pytest.fixture(autouse=True)
def mock_db_file(tmp_path):
    db_path = str(tmp_path / "test_database.db")
    with patch("backend.app.services.database.DB_FILE", db_path):
        init_db("test_admin_key")
        yield db_path

def test_api_key_management():
    admin = get_api_key("test_admin_key")
    assert admin is not None
    assert admin["role"] == "Admin"
    assert admin["status"] == "active"
    
    assert add_api_key("user_key", "Reader")
    user = get_api_key("user_key")
    assert user is not None
    assert user["role"] == "Reader"
    
    assert not add_api_key("user_key", "Writer")
    
    assert revoke_api_key("user_key")
    user = get_api_key("user_key")
    assert user["status"] == "revoked"

def test_metrics_logging():
    log_route_metrics(
        query="Test query",
        classified_complexity="simple",
        chosen_model="test-model",
        reasoning="Because",
        prompt_tokens=10,
        completion_tokens=20,
        latency_sec=1.5,
        cost_usd=0.001
    )
    
    summary = get_metrics_summary()
    assert summary["total_queries"] == 1
    assert summary["simple_count"] == 1
    assert summary["total_tokens"] == 30
    assert summary["model_distribution"]["test-model"] == 1

def test_chat_messages():
    save_chat_message("sess1", "user", "Hello")
    time.sleep(0.01)
    save_chat_message("sess1", "model", "Hi")
    
    msgs = get_chat_messages("sess1")
    assert len(msgs) == 2
    assert msgs[0]["role"] == "user"
    assert msgs[1]["role"] == "model"
    
    trim_chat_messages("sess1", keep_last=1)
    msgs = get_chat_messages("sess1")
    assert len(msgs) == 1
    assert msgs[0]["role"] == "model"

def test_running_summary():
    assert get_running_summary("sess1") == ""
    update_running_summary("sess1", "First summary")
    assert get_running_summary("sess1") == "First summary"
    update_running_summary("sess1", "Updated summary")
    assert get_running_summary("sess1") == "Updated summary"
