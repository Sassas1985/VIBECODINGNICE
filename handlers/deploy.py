import asyncio
import logging
from pathlib import Path

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from fsm.states import DeployStates
from models.user import UserCreate
from services.db_service import DatabaseService
from services.openrouter_service import OpenRouterService, OpenRouterError
from utils.formatters import format_generation_progress, format_deploy_recommendation
from utils.keyboards import deploy_type_keyboard, cancel_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router()

_DEPLOY_PROMPT_TEMPLATE = Path("prompts/deploy_template.txt").read_text(encoding="utf-8")

_TYPE_LABELS = {
    "deploy_type_bot": "Telegram-бот",
    "deploy_type_web": "Веб-сайт",
    "deploy_type_api": "API-сервис",
}


@router.message(F.text == "🚀 Деплой")
async def start_deploy(message: Message, state: FSMContext, db: DatabaseService) -> None:
    await db.upsert_user(UserCreate(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    ))
    await state.clear()
    await state.set_state(DeployStates.waiting_type)
    await message.answer(
        "🚀 *Помощник по деплою*\n\n"
        "Что запускаем?",
        parse_mode="Markdown",
        reply_markup=deploy_type_keyboard(),
    )


@router.callback_query(F.data.in_({"deploy_type_bot", "deploy_type_web", "deploy_type_api"}))
async def cb_deploy_type_selected(callback: CallbackQuery, state: FSMContext) -> None:
    project_type = _TYPE_LABELS[callback.data]
    await state.update_data(project_type=project_type)
    await state.set_state(DeployStates.waiting_code)

    await callback.message.edit_text(
        f"*Тип: {project_type}* ✅\n\n"
        "Теперь отправь:\n"
        "• Основной файл кода (текстом или как файл)\n"
        "• Или ссылку на GitHub-репозиторий\n"
        "• Или просто опиши свой проект\n\n"
        "_Это нужно чтобы я подобрал правильную платформу и написал точные инструкции_",
        parse_mode="Markdown",
        reply_markup=cancel_keyboard(),
    )
    await callback.answer()


@router.message(DeployStates.waiting_code)
async def process_deploy_code(
    message: Message,
    state: FSMContext,
    or_service: OpenRouterService,
    db: DatabaseService,
) -> None:
    if message.document:
        await message.answer(
            "❌ Слишком большой файл. Отправь код текстом или ссылкой на GitHub gist."
        )
        return

    data = await state.get_data()
    project_type = data.get("project_type", "Telegram-бот")
    project_description = message.text or "не указано"

    await state.set_state(DeployStates.analyzing)
    progress_msg = await message.answer(format_generation_progress("analyzing_deploy"))

    asyncio.create_task(
        _analyze_and_send_deploy(
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            project_type=project_type,
            project_description=project_description,
            bot=message.bot,
            or_service=or_service,
            db=db,
            progress_msg_id=progress_msg.message_id,
            state=state,
        )
    )


async def _analyze_and_send_deploy(
    chat_id: int,
    user_id: int,
    project_type: str,
    project_description: str,
    bot,
    or_service: OpenRouterService,
    db: DatabaseService,
    progress_msg_id: int,
    state: FSMContext,
) -> None:
    try:
        prompt = _DEPLOY_PROMPT_TEMPLATE.format(
            project_type=project_type,
            project_description=project_description[:3000],
        )
        rec_text, tokens = await or_service.complete_text(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000,
            temperature=0.5,
        )
        await db.log_generation(user_id, "deploy", or_service.settings.default_text_model, True, tokens)

        await bot.delete_message(chat_id, progress_msg_id)
        formatted = format_deploy_recommendation(rec_text)
        from utils.formatters import split_long_text
        parts = split_long_text(formatted)
        from utils.keyboards import main_menu_keyboard as mk
        for i, part in enumerate(parts):
            kb = mk() if i == len(parts) - 1 else None
            await bot.send_message(chat_id, part, parse_mode="Markdown", reply_markup=kb)

    except OpenRouterError as e:
        logger.error("Deploy analysis failed for user %d: %s", user_id, e)
        await db.log_generation(user_id, "deploy", or_service.settings.default_text_model, False)
        await bot.edit_message_text(
            text="❌ Сервис временно недоступен. Попробуй через минуту.",
            chat_id=chat_id,
            message_id=progress_msg_id,
            reply_markup=main_menu_keyboard(),
        )
    except Exception:
        logger.exception("Unexpected error in deploy analysis for user %d", user_id)
        await bot.edit_message_text(
            text="❌ Что-то пошло не так. Попробуй снова.",
            chat_id=chat_id,
            message_id=progress_msg_id,
        )
    finally:
        await state.clear()


def main_menu_keyboard():
    from utils.keyboards import main_menu_keyboard as _mk
    return _mk()
