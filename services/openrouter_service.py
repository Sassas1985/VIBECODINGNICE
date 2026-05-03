import asyncio
import logging
from typing import Optional

import aiohttp

logger = logging.getLogger(__name__)

_RATE_LIMIT_STATUS = 429


class OpenRouterError(Exception):
    pass


class RateLimitError(OpenRouterError):
    pass


class TimeoutError(OpenRouterError):
    pass


class OpenRouterService:
    def __init__(self, settings):
        self.settings = settings
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=60),
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    def _text_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.settings.openrouter_api_key_text}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/vibemaster-ai",
            "X-Title": "VibeMaster AI",
        }

    def _image_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.settings.openrouter_api_key_image}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/vibemaster-ai",
            "X-Title": "VibeMaster AI",
        }

    async def complete_text(
        self,
        messages: list[dict],
        model: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
    ) -> tuple[str, int]:
        """Returns (response_text, tokens_used). Retries once on 429."""
        if model is None:
            model = self.settings.default_text_model

        payload_messages = []
        if system_prompt:
            payload_messages.append({"role": "system", "content": system_prompt})
        payload_messages.extend(messages)

        payload = {
            "model": model,
            "messages": payload_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        for attempt in range(1, 3):
            try:
                session = await self._get_session()
                async with session.post(
                    f"{self.settings.openrouter_base_url}/chat/completions",
                    json=payload,
                    headers=self._text_headers(),
                ) as resp:
                    if resp.status == _RATE_LIMIT_STATUS:
                        if attempt < 2:
                            logger.warning("OpenRouter 429, retrying in 3s...")
                            await asyncio.sleep(3)
                            continue
                        raise RateLimitError("OpenRouter rate limit exceeded")

                    if resp.status != 200:
                        body = await resp.text()
                        raise OpenRouterError(f"HTTP {resp.status}: {body[:200]}")

                    data = await resp.json()
                    text = data["choices"][0]["message"]["content"]
                    tokens = data.get("usage", {}).get("total_tokens", 0)
                    return text, tokens

            except aiohttp.ServerTimeoutError as e:
                raise TimeoutError(f"Request timed out: {e}") from e

        raise OpenRouterError("Unexpected state in complete_text")

    async def generate_image(
        self,
        prompt: str,
        model: Optional[str] = None,
        width: int = 1024,
        height: int = 1024,
    ) -> bytes:
        """Generates an image via Pollinations.ai (free, no API key needed) and returns bytes."""
        import urllib.parse
        encoded = urllib.parse.quote(prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width={width}&height={height}&nologo=true&enhance=true"

        session = await self._get_session()
        try:
            async with session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    raise OpenRouterError(f"Image generation HTTP {resp.status}: {body[:200]}")
                content_type = resp.headers.get("Content-Type", "")
                if "image" not in content_type:
                    raise OpenRouterError(f"Unexpected content type: {content_type}")
                return await resp.read()
        except aiohttp.ServerTimeoutError as e:
            raise TimeoutError(f"Image generation timed out: {e}") from e
