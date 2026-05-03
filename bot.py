import asyncio
import logging
import logging.handlers
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from handlers import register_all_routers
from middleware.logging_middleware import LoggingMiddleware
from middleware.throttling_middleware import ThrottlingMiddleware
from services.db_service import DatabaseService
from services.knowledge_base import KnowledgeBaseService
from services.openrouter_service import OpenRouterService
from services.prompt_enhancer import PromptEnhancer


def setup_logging() -> None:
    Path("logs").mkdir(exist_ok=True)
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    try:
        handlers.append(
            logging.handlers.RotatingFileHandler(
                "logs/vibemaster.log",
                maxBytes=10_000_000,
                backupCount=3,
                encoding="utf-8",
            )
        )
    except Exception:
        pass

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        handlers=handlers,
    )
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("aiohttp").setLevel(logging.WARNING)


async def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting VibeMaster AI...")

    # Services
    db = DatabaseService(settings.db_path)
    await db.init_db()
    logger.info("Database initialized: %s", settings.db_path)

    or_service = OpenRouterService(settings)

    kb_service = KnowledgeBaseService(settings.knowledge_base_path)
    kb_service.load()

    enhancer = PromptEnhancer(use_llm=True)
    semaphore = asyncio.Semaphore(settings.max_concurrent_tasks)

    # Bot & Dispatcher
    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Dependency injection via workflow_data
    dp["db"] = db
    dp["or_service"] = or_service
    dp["kb_service"] = kb_service
    dp["enhancer"] = enhancer
    dp["semaphore"] = semaphore
    dp["settings"] = settings

    # Middleware
    dp.update.outer_middleware(LoggingMiddleware())
    dp.message.middleware(ThrottlingMiddleware(
        rate=settings.throttle_rate,
        burst=settings.throttle_burst,
    ))

    # Routers
    register_all_routers(dp)

    try:
        if settings.webhook_enabled and settings.webhook_url:
            await _start_webhook(bot, dp)
        else:
            logger.info("Starting polling...")
            await dp.start_polling(
                bot,
                allowed_updates=["message", "callback_query"],
            )
    finally:
        logger.info("Shutting down...")
        await or_service.close()
        await bot.session.close()


async def _start_webhook(bot: Bot, dp: Dispatcher) -> None:
    from aiohttp import web
    from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

    logger = logging.getLogger(__name__)

    webhook_url = f"{settings.webhook_url.rstrip('/')}{settings.webhook_path}"
    await bot.set_webhook(webhook_url)
    logger.info("Webhook set: %s", webhook_url)

    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, settings.web_server_host, settings.web_server_port)
    await site.start()
    logger.info("Webhook server started on %s:%d", settings.web_server_host, settings.web_server_port)

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
