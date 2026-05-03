import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    """Token bucket rate limiter per user."""

    def __init__(self, rate: float = 0.5, burst: int = 3):
        self.rate = rate
        self.burst = burst
        self._buckets: dict[int, dict] = {}
        self._warned: dict[int, float] = {}

    def _check_rate_limit(self, user_id: int) -> bool:
        now = time.monotonic()
        bucket = self._buckets.get(user_id)

        if bucket is None:
            self._buckets[user_id] = {"tokens": self.burst - 1, "last": now}
            return True

        elapsed = now - bucket["last"]
        bucket["tokens"] = min(self.burst, bucket["tokens"] + elapsed * self.rate)
        bucket["last"] = now

        if bucket["tokens"] >= 1:
            bucket["tokens"] -= 1
            return True
        return False

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        update: Update | None = data.get("event_update")
        user_id: int | None = None

        if update:
            if update.message:
                user_id = update.message.from_user.id
            elif update.callback_query:
                user_id = update.callback_query.from_user.id

        if user_id and not self._check_rate_limit(user_id):
            now = time.monotonic()
            last_warn = self._warned.get(user_id, 0)
            if now - last_warn > 30:
                self._warned[user_id] = now
                if update and update.message:
                    await update.message.answer(
                        "⏳ Не так быстро! Подожди секунду перед следующим запросом."
                    )
            logger.debug("Throttled user=%s", user_id)
            return None

        return await handler(event, data)
