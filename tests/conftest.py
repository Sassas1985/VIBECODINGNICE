import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock

from services.db_service import DatabaseService
from services.openrouter_service import OpenRouterService


@pytest.fixture
def mock_settings():
    s = MagicMock()
    s.openrouter_base_url = "https://openrouter.ai/api/v1"
    s.openrouter_api_key_text = "test_text_key"
    s.openrouter_api_key_image = "test_image_key"
    s.default_text_model = "anthropic/claude-3.5-sonnet"
    s.default_image_model = "black-forest-labs/flux-pro"
    s.fallback_image_model = "stabilityai/stable-diffusion-3"
    return s


@pytest_asyncio.fixture
async def db_service(tmp_path):
    db = DatabaseService(str(tmp_path / "test.db"))
    await db.init_db()
    return db


@pytest.fixture
def mock_or_service():
    service = AsyncMock(spec=OpenRouterService)
    service.complete_text.return_value = ("Тестовый LLM ответ", 150)
    service.generate_image.return_value = b"fake_png_bytes"
    service.settings = MagicMock()
    service.settings.default_text_model = "anthropic/claude-3.5-sonnet"
    service.settings.default_image_model = "black-forest-labs/flux-pro"
    service.settings.fallback_image_model = "stabilityai/stable-diffusion-3"
    return service
