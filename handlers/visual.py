import asyncio
import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, BufferedInputFile

from fsm.states import ImageGenerationStates
from models.user import UserCreate
from services.db_service import DatabaseService
from services.openrouter_service import OpenRouterService, OpenRouterError
from services.prompt_enhancer import PromptEnhancer
from utils.formatters import format_generation_progress
from utils.keyboards import cancel_keyboard, image_done_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router()


@router.message(F.text == "🎨 Визуал")
@router.message(Command("image"))
async def start_image_mode(message: Message, state: FSMContext, db: DatabaseService) -> None:
    await db.upsert_user(UserCreate(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    ))
    await state.clear()
    await state.set_state(ImageGenerationStates.waiting_prompt)
    await message.answer(
        "🎨 <b>Режим генерации визуала</b>\n\n"
        "Опиши что нужно нарисовать — я улучшу твой промпт и сгенерирую изображение.\n\n"
        "<i>Примеры:</i>\n"
        "• иконка финтех приложения\n"
        "• логотип крипто стартапа в стиле Web3\n"
        "• обложка Telegram-канала про AI\n\n"
        "Напиши описание 👇",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )


@router.message(ImageGenerationStates.waiting_prompt)
async def process_image_prompt(
    message: Message,
    state: FSMContext,
    or_service: OpenRouterService,
    enhancer: PromptEnhancer,
    db: DatabaseService,
    semaphore: asyncio.Semaphore,
) -> None:
    # Accept plain text OR photo/document with caption
    prompt_text = message.text or message.caption
    if not prompt_text:
        await message.answer("Пожалуйста, отправь текстовое описание. Для отмены: /cancel")
        return

    await state.set_state(ImageGenerationStates.generating)
    progress_msg = await message.answer(format_generation_progress("enhancing_prompt"))

    asyncio.create_task(
        _do_generate_image(
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            raw_prompt=prompt_text,
            bot=message.bot,
            or_service=or_service,
            enhancer=enhancer,
            db=db,
            semaphore=semaphore,
            progress_msg_id=progress_msg.message_id,
            state=state,
        )
    )


async def _do_generate_image(
    chat_id: int,
    user_id: int,
    raw_prompt: str,
    bot,
    or_service: OpenRouterService,
    enhancer: PromptEnhancer,
    db: DatabaseService,
    semaphore: asyncio.Semaphore,
    progress_msg_id: int,
    state: FSMContext,
) -> None:
    try:
        enhanced = await enhancer.enhance(raw_prompt, or_service)

        await bot.edit_message_text(
            text=f"{format_generation_progress('generating_image')}\n\n✨ <b>Улучшенный промпт:</b>\n<code>{enhanced[:300]}</code>",
            chat_id=chat_id,
            message_id=progress_msg_id,
            parse_mode="HTML",
        )

        async with semaphore:
            image_bytes = await or_service.generate_image(enhanced)

        await db.log_generation(user_id, "image", or_service.settings.default_image_model, True)

        await bot.delete_message(chat_id, progress_msg_id)
        await bot.send_photo(
            chat_id=chat_id,
            photo=BufferedInputFile(image_bytes, filename="vibemaster_image.png"),
            caption=f"🎨 Готово!\n\n✨ <b>Промпт:</b> <i>{enhanced[:200]}</i>",
            parse_mode="HTML",
            reply_markup=image_done_keyboard(),
        )

    except OpenRouterError as e:
        logger.error("Image generation failed for user %d: %s", user_id, e)
        await db.log_generation(user_id, "image", or_service.settings.default_image_model, False)
        await bot.edit_message_text(
            text="❌ Не удалось сгенерировать изображение. Сервис временно недоступен. Попробуй через минуту.",
            chat_id=chat_id,
            message_id=progress_msg_id,
            reply_markup=image_done_keyboard(),
        )
    except Exception:
        logger.exception("Unexpected error in image generation for user %d", user_id)
        await bot.edit_message_text(
            text="❌ Что-то пошло не так. Попробуй снова.",
            chat_id=chat_id,
            message_id=progress_msg_id,
            reply_markup=image_done_keyboard(),
        )
    finally:
        await state.clear()


@router.callback_query(F.data == "image_new")
async def cb_image_new(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ImageGenerationStates.waiting_prompt)
    await callback.message.answer(
        "Отправь новое описание изображения:",
        reply_markup=cancel_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def cb_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.answer(
        "❌ Отменено. Главное меню:",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()
