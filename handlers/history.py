import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from services.db_service import DatabaseService
from utils.formatters import format_tz_for_telegram
from utils.keyboards import history_keyboard, spec_detail_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router()


async def show_history_list(message: Message, user_id: int, db: DatabaseService = None) -> None:
    if db is None:
        return
    specs = await db.get_user_specs(user_id)
    if not specs:
        await message.answer(
            "📚 *История ТЗ пуста*\n\nСоздай первое ТЗ через кнопку 📋 Создать ТЗ",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(),
        )
        return

    text = f"📚 *Твои технические задания* ({len(specs)})\n\nВыбери ТЗ для просмотра:"
    await message.answer(text, parse_mode="Markdown", reply_markup=history_keyboard(specs))


@router.message(F.text == "📚 История ТЗ")
@router.message(Command("history"))
async def cmd_history(message: Message, db: DatabaseService) -> None:
    await show_history_list(message, message.from_user.id, db)


@router.callback_query(F.data == "history_refresh")
async def cb_history_refresh(callback: CallbackQuery, db: DatabaseService) -> None:
    specs = await db.get_user_specs(callback.from_user.id)
    if not specs:
        await callback.message.edit_text("📚 История ТЗ пуста")
        await callback.answer()
        return
    text = f"📚 *Твои технические задания* ({len(specs)})\n\nВыбери ТЗ для просмотра:"
    await callback.message.edit_text(
        text, parse_mode="Markdown", reply_markup=history_keyboard(specs)
    )
    await callback.answer("Обновлено")


@router.callback_query(F.data == "history_back")
async def cb_history_back(callback: CallbackQuery, db: DatabaseService) -> None:
    specs = await db.get_user_specs(callback.from_user.id)
    if not specs:
        await callback.message.edit_text("📚 История ТЗ пуста")
        await callback.answer()
        return
    text = f"📚 *Твои технические задания* ({len(specs)})\n\nВыбери ТЗ для просмотра:"
    await callback.message.edit_text(
        text, parse_mode="Markdown", reply_markup=history_keyboard(specs)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("spec_view_"))
async def cb_spec_view(callback: CallbackQuery, db: DatabaseService) -> None:
    spec_id = int(callback.data.split("_")[-1])
    spec = await db.get_spec_by_id(spec_id, callback.from_user.id)

    if not spec:
        await callback.answer("ТЗ не найдено или было удалено", show_alert=True)
        return

    parts = format_tz_for_telegram(spec)
    for i, part in enumerate(parts):
        kb = spec_detail_keyboard(spec_id) if i == len(parts) - 1 else None
        await callback.message.answer(part, parse_mode="Markdown", reply_markup=kb)

    await callback.answer()


@router.callback_query(F.data.startswith("spec_copy_"))
async def cb_spec_copy(callback: CallbackQuery) -> None:
    await callback.answer(
        "Зажми на тексте ТЗ → 'Копировать' в Telegram",
        show_alert=True,
    )


@router.callback_query(F.data.startswith("spec_delete_"))
async def cb_spec_delete(callback: CallbackQuery, db: DatabaseService) -> None:
    spec_id = int(callback.data.split("_")[-1])
    deleted = await db.delete_spec(spec_id, callback.from_user.id)

    if deleted:
        await callback.message.edit_text("🗑 ТЗ удалено")
        await callback.answer("Удалено")
    else:
        await callback.answer("Не удалось удалить", show_alert=True)
