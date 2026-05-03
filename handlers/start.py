import logging

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from models.user import UserCreate
from services.db_service import DatabaseService
from utils.keyboards import main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router()

_WELCOME = (
    "⚡ <b>Привет, вайб-кодер!</b>\n\n"
    "Я <b>VibeMaster AI</b> — твой личный ассистент для создания продуктов.\n\n"
    "🧪 Что я умею:\n"
    "📋 <b>Создать ТЗ</b> — пошаговый конструктор технического задания\n"
    "🎨 <b>Визуал</b> — генерация иконок, логотипов и изображений\n"
    "🚀 <b>Деплой</b> — куда и как разместить твой продукт\n"
    "🤖 <b>Claude Code</b> — команды, лимиты, лучшие практики\n\n"
    "Выбирай режим ниже 👇"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: DatabaseService) -> None:
    await state.clear()
    await db.upsert_user(UserCreate(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    ))
    await message.answer(_WELCOME, parse_mode="HTML", reply_markup=main_menu_keyboard())


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    await state.clear()
    if current:
        await message.answer("❌ Операция отменена. Возвращаюсь в главное меню.", reply_markup=main_menu_keyboard())
    else:
        await message.answer("Ты в главном меню.", reply_markup=main_menu_keyboard())


@router.message(Command("help"))
@router.message(F.text == "❓ Помощь")
async def cmd_help(message: Message) -> None:
    text = (
        "📖 *Справка по VibeMaster AI*\n\n"
        "*/start* — главное меню\n"
        "*/cancel* — отменить текущую операцию\n"
        "*/help* — эта справка\n\n"
        "🔘 *Режимы работы:*\n"
        "📋 Создать ТЗ — задай 5 вопросов, получи готовое ТЗ\n"
        "🎨 Визуал — опиши картинку, получи изображение\n"
        "🚀 Деплой — покажи код, получи гайд по размещению\n"
        "🤖 Claude Code — спроси про команды и лимиты\n"
        "📚 История ТЗ — последние 5 твоих технических заданий\n\n"
        "💡 _При проблемах напиши /cancel и начни заново_"
    )
    await message.answer(text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "go_home")
async def cb_go_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.answer("🏠 Главное меню", reply_markup=main_menu_keyboard())
    await callback.answer()


@router.message()
async def fallback_handler(message: Message) -> None:
    await message.answer(
        "Используй кнопки меню или напиши /help",
        reply_markup=main_menu_keyboard(),
    )
