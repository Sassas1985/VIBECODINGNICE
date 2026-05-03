from aiogram.types import (
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📋 Создать ТЗ"),
        KeyboardButton(text="🎨 Визуал"),
    )
    builder.row(
        KeyboardButton(text="🚀 Деплой"),
        KeyboardButton(text="🤖 Claude Code"),
    )
    builder.row(
        KeyboardButton(text="📚 История ТЗ"),
        KeyboardButton(text="❓ Помощь"),
    )
    return builder.as_markup(resize_keyboard=True)


def tz_wizard_keyboard(step: int, can_go_back: bool = True, skippable: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if can_go_back and step > 1:
        builder.button(text="↩️ Изменить предыдущий", callback_data="tz_go_back")
    if skippable:
        builder.button(text="⏭ Пропустить", callback_data="tz_skip")
    builder.button(text="❌ Отмена", callback_data="tz_cancel")
    builder.adjust(2 if (can_go_back and step > 1) and skippable else 1)
    return builder.as_markup()


def tz_done_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Скопировать ТЗ", callback_data="tz_copy_hint")
    builder.button(text="🔄 Создать ещё", callback_data="tz_new")
    builder.button(text="📚 История ТЗ", callback_data="tz_history")
    builder.adjust(1)
    return builder.as_markup()


def history_keyboard(specs: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for spec in specs:
        date_str = spec.created_at.strftime("%d.%m.%y")
        label = f"📄 {spec.title[:35]}... — {date_str}" if len(spec.title) > 35 else f"📄 {spec.title} — {date_str}"
        builder.button(text=label, callback_data=f"spec_view_{spec.id}")
    builder.button(text="🔄 Обновить", callback_data="history_refresh")
    builder.adjust(1)
    return builder.as_markup()


def spec_detail_keyboard(spec_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Скопировать", callback_data=f"spec_copy_{spec_id}")
    builder.button(text="🗑 Удалить", callback_data=f"spec_delete_{spec_id}")
    builder.button(text="↩️ К списку", callback_data="history_back")
    builder.adjust(2, 1)
    return builder.as_markup()


def cancel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отмена", callback_data="cancel")
    return builder.as_markup()


def image_done_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Сгенерировать ещё", callback_data="image_new")
    builder.button(text="🏠 В меню", callback_data="go_home")
    builder.adjust(1)
    return builder.as_markup()


def deploy_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🤖 Telegram-бот", callback_data="deploy_type_bot")
    builder.button(text="🌐 Веб-сайт", callback_data="deploy_type_web")
    builder.button(text="⚡ API-сервис", callback_data="deploy_type_api")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(2, 1, 1)
    return builder.as_markup()


def claude_base_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📖 Все команды", callback_data="claude_all_commands")
    builder.button(text="💡 Советы", callback_data="claude_tips")
    builder.button(text="📏 Лимиты 2026", callback_data="claude_limits")
    builder.button(text="🔧 Как установить", callback_data="claude_install")
    builder.button(text="🏠 В меню", callback_data="go_home")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def llm_fallback_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🤖 Уточнить у LLM", callback_data="claude_ask_llm")
    builder.button(text="↩️ Назад", callback_data="claude_back")
    builder.adjust(1)
    return builder.as_markup()
