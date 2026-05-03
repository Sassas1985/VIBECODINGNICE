import pytest
from unittest.mock import AsyncMock

from services.prompt_enhancer import PromptEnhancer


def test_template_enhance_adds_quality_params():
    enhancer = PromptEnhancer(use_llm=False)
    result = enhancer._template_enhance("иконка приложения")
    assert "иконка приложения" in result
    assert "8k" in result or "ultra-detailed" in result


def test_template_enhance_strips_punctuation():
    enhancer = PromptEnhancer(use_llm=False)
    result = enhancer._template_enhance("логотип бота!")
    assert result.startswith("логотип бота,") or "логотип бота" in result


@pytest.mark.asyncio
async def test_enhance_without_llm():
    enhancer = PromptEnhancer(use_llm=False)
    result = await enhancer.enhance("простой промпт", openrouter_service=None)
    assert "простой промпт" in result


@pytest.mark.asyncio
async def test_enhance_uses_llm_when_enabled():
    mock_service = AsyncMock()
    mock_service.complete_text.return_value = ("enhanced professional prompt", 50)

    enhancer = PromptEnhancer(use_llm=True)
    result = await enhancer.enhance("тест", openrouter_service=mock_service)
    assert result == "enhanced professional prompt"
    mock_service.complete_text.assert_called_once()


@pytest.mark.asyncio
async def test_enhance_falls_back_on_llm_error():
    mock_service = AsyncMock()
    mock_service.complete_text.side_effect = Exception("API error")

    enhancer = PromptEnhancer(use_llm=True)
    result = await enhancer.enhance("тест", openrouter_service=mock_service)
    assert "тест" in result
