import json
import pytest
from pathlib import Path

from services.knowledge_base import KnowledgeBaseService


@pytest.fixture
def kb_service(tmp_path):
    kb_data = {
        "entries": [
            {
                "id": "test-compact",
                "category": "commands",
                "title": "Команда /compact",
                "keywords": ["compact", "/compact", "сжатие контекста"],
                "short": "Сжимает историю диалога.",
                "details": {"когда": "Когда контекст заполнен"},
            },
            {
                "id": "test-tips",
                "category": "tips",
                "title": "Советы",
                "keywords": ["советы", "tips", "оптимизация"],
                "short": "Используй /compact.",
                "details": {},
            },
        ]
    }
    kb_path = tmp_path / "kb.json"
    kb_path.write_text(json.dumps(kb_data), encoding="utf-8")
    service = KnowledgeBaseService(str(kb_path))
    service.load()
    return service


def test_load_returns_entry_count(kb_service):
    count = kb_service.reload()
    assert count == 2


def test_search_exact_keyword(kb_service):
    result = kb_service.search("compact")
    assert result is not None
    assert result["id"] == "test-compact"


def test_search_case_insensitive(kb_service):
    result = kb_service.search("COMPACT")
    assert result is not None


def test_search_partial_match(kb_service):
    result = kb_service.search("что делает /compact?")
    assert result is not None


def test_search_no_match_returns_none(kb_service):
    result = kb_service.search("совершенно случайный запрос без совпадений xyz123")
    assert result is None


def test_get_entry_by_id(kb_service):
    entry = kb_service.get_entry_by_id("test-compact")
    assert entry is not None
    assert entry["title"] == "Команда /compact"


def test_get_all_commands(kb_service):
    commands = kb_service.get_all_commands()
    assert len(commands) == 1
    assert commands[0]["id"] == "test-compact"


def test_format_entry_contains_title(kb_service):
    entry = kb_service.get_entry_by_id("test-compact")
    formatted = kb_service.format_entry(entry)
    assert "Команда /compact" in formatted
    assert "Сжимает историю" in formatted
