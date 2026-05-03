import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        start = time.monotonic()
        user_id = None
        event_type = type(event).__name__

        update: Update | None = data.get("event_update")
        if update:
            if update.message:
                user_id = update.message.from_user.id
                text_preview = (update.message.text or "")[:80]
                logger.info("[%s] user=%s text=%r", event_type, user_id, text_preview)
            elif update.callback_query:
                user_id = update.callback_query.from_user.id
                logger.info("[%s] user=%s data=%r", event_type, user_id, update.callback_query.data)

        try:
            result = await handler(event, data)
        finally:
            elapsed_ms = (time.monotonic() - start) * 1000
            logger.debug("[%s] user=%s handled in %.1fms", event_type, user_id, elapsed_ms)

        return result
