import asyncio
import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from models.user import UserCreate
from services.db_service import DatabaseService
from services.knowledge_base import KnowledgeBaseService
from services.openrouter_service import OpenRouterService, OpenRouterError
from utils.keyboards import claude_base_keyboard, llm_fallback_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router()

_LLM_SYSTEM = (
    "Ты эксперт по Claude Code — CLI-инструменту от Anthropic. "
    "Отвечай кратко, практично, на русском языке. "
    "Используй Markdown-форматирование."
)


@router.message(F.text == "🤖 Claude Code")
@router.message(Command("claude"))
async def start_claude_base(message: Message, db: DatabaseService) -> None:
    await db.upsert_user(UserCreate(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    ))
    await message.answer(
        "🤖 *База знаний Claude Code*\n\n"
        "Задай вопрос про Claude Code или выбери тему:",
        parse_mode="Markdown",
        reply_markup=claude_base_keyboard(),
    )


@router.message(Command("reload_kb"))
async def cmd_reload_kb(message: Message, kb_service: KnowledgeBaseService) -> None:
    count = kb_service.reload()
    await message.answer(f"✅ База знаний перезагружена: {count} записей")


@router.callback_query(F.data == "claude_all_commands")
async def cb_all_commands(callback: CallbackQuery, kb_service: KnowledgeBaseService) -> None:
    commands = kb_service.get_all_commands()
    if not commands:
        await callback.answer("База знаний пуста", show_alert=True)
        return

    lines = ["📖 *Команды Claude Code*\n"]
    for entry in commands:
        lines.append(f"**{entry['title']}**")
        details = entry.get("details", {})
        for cmd, desc in list(details.items())[:5]:
            lines.append(f"  `{cmd}` — {desc}")
        lines.append("")

    text = "\n".join(lines)
    from utils.formatters import split_long_text
    parts = split_long_text(text)
    for part in parts:
        await callback.message.answer(part, parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "claude_tips")
async def cb_tips(callback: CallbackQuery, kb_service: KnowledgeBaseService) -> None:
    tips_entry = kb_service.get_entry_by_id("cost-optimization")
    vibe_entry = kb_service.get_entry_by_id("vibemaster-workflow")

    lines = ["💡 *Советы по работе с Claude Code*\n"]
    for entry in [tips_entry, vibe_entry]:
        if entry:
            lines.append(kb_service.format_entry(entry))
            lines.append("")

    await callback.message.answer("\n".join(lines), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(F.data == "claude_limits")
async def cb_limits(callback: CallbackQuery, kb_service: KnowledgeBaseService) -> None:
    entry = kb_service.get_entry_by_id("context-limits-2026")
    if entry:
        await callback.message.answer(kb_service.format_entry(entry), parse_mode="Markdown")
    else:
        await callback.answer("Данные не найдены", show_alert=True)
    await callback.answer()


@router.callback_query(F.data == "claude_install")
async def cb_install(callback: CallbackQuery, kb_service: KnowledgeBaseService) -> None:
    entry = kb_service.get_entry_by_id("installation-update")
    if entry:
        await callback.message.answer(kb_service.format_entry(entry), parse_mode="Markdown")
    else:
        await callback.answer("Данные не найдены", show_alert=True)
    await callback.answer()


@router.callback_query(F.data == "claude_back")
async def cb_back(callback: CallbackQuery) -> None:
    await callback.message.answer(
        "🤖 *База знаний Claude Code*\n\nЗадай вопрос или выбери тему:",
        parse_mode="Markdown",
        reply_markup=claude_base_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "claude_ask_llm")
async def cb_ask_llm(callback: CallbackQuery, or_service: OpenRouterService, db: DatabaseService) -> None:
    query = callback.message.reply_to_message.text if callback.message.reply_to_message else ""
    if not query:
        await callback.answer("Задай вопрос текстом", show_alert=True)
        return

    progress = await callback.message.answer("✍️ Спрашиваю у AI...")
    try:
        answer, tokens = await or_service.complete_text(
            messages=[{"role": "user", "content": f"Вопрос про Claude Code: {query}"}],
            system_prompt=_LLM_SYSTEM,
            max_tokens=800,
            temperature=0.5,
        )
        await db.log_generation(callback.from_user.id, "claude", or_service.settings.default_text_model, True, tokens)
        await progress.edit_text(f"🤖 *Ответ AI:*\n\n{answer}", parse_mode="Markdown")
    except OpenRouterError:
        await progress.edit_text("❌ AI временно недоступен. Попробуй позже.")
    await callback.answer()


async def handle_claude_question(
    message: Message,
    query: str,
    kb_service: KnowledgeBaseService,
    or_service: OpenRouterService,
    db: DatabaseService,
) -> None:
    """Shared logic: search KB first, fall back to LLM."""
    entry = kb_service.search(query)
    if entry:
        text = kb_service.format_entry(entry)
        await message.answer(text, parse_mode="Markdown", reply_markup=claude_base_keyboard())
        await db.log_generation(message.from_user.id, "claude", "knowledge_base", True)
        return

    await message.answer(
        "🔍 Не нашёл в базе знаний.\n\nМогу уточнить у AI:",
        reply_markup=llm_fallback_keyboard(),
    )


@router.message(F.text.startswith("/") & F.text.contains("compact"))
async def quick_compact(message: Message, kb_service: KnowledgeBaseService, db: DatabaseService) -> None:
    await handle_claude_question(message, "compact", kb_service, None, db)
