import logging
from typing import Optional

logger = logging.getLogger(__name__)

_QUALITY_SUFFIX = (
    "ultra-detailed, 8k resolution, professional photography, "
    "cinematic lighting, sharp focus, high dynamic range, masterpiece"
)

_ENHANCE_SYSTEM_PROMPT = """You are a professional image prompt engineer.
Your task: take the user's short image description and expand it into a detailed,
high-quality prompt for an AI image generator.

Rules:
- Add specific artistic style, lighting details, color palette
- Add technical quality parameters (resolution, detail level)
- Keep the core idea intact
- Output ONLY the enhanced prompt, nothing else
- Write in English
- Max 200 words"""


class PromptEnhancer:
    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm

    async def enhance(
        self,
        raw_prompt: str,
        openrouter_service=None,
    ) -> str:
        if self.use_llm and openrouter_service is not None:
            try:
                return await self._llm_enhance(raw_prompt, openrouter_service)
            except Exception as e:
                logger.warning("LLM enhancement failed: %s. Falling back to template.", e)

        return self._template_enhance(raw_prompt)

    def _template_enhance(self, prompt: str) -> str:
        prompt = prompt.strip().rstrip(".,!?")
        return f"{prompt}, {_QUALITY_SUFFIX}"

    async def _llm_enhance(self, prompt: str, openrouter_service) -> str:
        text, _ = await openrouter_service.complete_text(
            messages=[{"role": "user", "content": f"Enhance this image prompt: {prompt}"}],
            system_prompt=_ENHANCE_SYSTEM_PROMPT,
            max_tokens=300,
            temperature=0.8,
        )
        return text.strip()
