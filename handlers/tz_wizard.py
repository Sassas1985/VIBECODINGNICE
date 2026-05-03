import asyncio
import logging
from datetime import datetime
from pathlib import Path

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from fsm.states import TZWizardStates
from models.tz import TZData, TechnicalSpec
from models.user import UserCreate
from services.db_service import DatabaseService
from services.openrouter_service import OpenRouterService, OpenRouterError
from utils.formatters import format_tz_for_telegram, make_tz_title, format_generation_progress
from utils.keyboards import tz_wizard_keyboard, tz_done_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router()

_STEPS = [
    ("step_1_goal", "Шаг 1/5 ⚡\n\n*Опиши основную цель продукта* — что это такое и зачем нужно?\n\n_Пример: Телеграм-бот, который помогает трекать расходы и строить бюджет_"),
    ("step_2_audience", "Шаг 2/5 👥\n\n*Кто целевая аудитория?* — кто будет использовать продукт?\n\n_Пример: Фрилансеры и самозанятые, которые хотят контролировать личные финансы_"),
    ("step_3_features", "Шаг 3/5 ⚙️\n\n*Перечисли ключевые функции* — что должен уметь продукт?\n\n_Пример: добавление расходов, категории, месячные отчёты, напоминания_"),
    ("step_4_constraints", "Шаг 4/5 🔧\n\n*Технические ограничения* — стек, бюджет, API-ключи, сроки.\n\n_Необязательно — нажми ⏭ Пропустить если не знаешь_"),
    ("step_5_outcome", "Шаг 5/5 🎯\n\n*Желаемый результат* — что ты хочешь получить на выходе?\n\n_Пример: рабочий MVP Telegram-бота, готовый к деплою на Railway_"),
]

_TZ_PROMPT_TEMPLATE = Path("prompts/tz_template.txt").read_text(encoding="utf-8")


@router.message(F.text == "📋 Создать ТЗ")
async def start_tz_wizard(message: Message, state: FSMContext, db: DatabaseService) -> None:
    await db.upsert_user(UserCreate(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    ))
    await state.clear()
    await state.set_state(TZWizardStates.step_1_goal)
    await state.update_data(step=1)
    await message.answer(
        "🧪 <b>Запускаю конструктор ТЗ!</b>\n\nОтвечай на вопросы — в конце получишь готовое техническое задание для Claude Code.\n\nНажми /cancel чтобы выйти в любой момент.",
        parse_mode="HTML",
    )
    await message.answer(_STEPS[0][1], parse_mode="Markdown", reply_markup=tz_wizard_keyboard(1, can_go_back=False))


@router.message(TZWizardStates.step_1_goal)
async def process_step_1(message: Message, state: FSMContext) -> None:
    await state.update_data(goal=message.text, step=2)
    await state.set_state(TZWizardStates.step_2_audience)
    await message.answer(
        f"✅ Принято!\n\n{_STEPS[1][1]}",
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(2),
    )


@router.message(TZWizardStates.step_2_audience)
async def process_step_2(message: Message, state: FSMContext) -> None:
    await state.update_data(audience=message.text, step=3)
    await state.set_state(TZWizardStates.step_3_features)
    await message.answer(
        f"✅ Принято!\n\n{_STEPS[2][1]}",
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(3),
    )


@router.message(TZWizardStates.step_3_features)
async def process_step_3(message: Message, state: FSMContext) -> None:
    await state.update_data(features=message.text, step=4)
    await state.set_state(TZWizardStates.step_4_constraints)
    await message.answer(
        f"✅ Принято!\n\n{_STEPS[3][1]}",
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(4, skippable=True),
    )


@router.message(TZWizardStates.step_4_constraints)
async def process_step_4(message: Message, state: FSMContext) -> None:
    await state.update_data(constraints=message.text, step=5)
    await state.set_state(TZWizardStates.step_5_outcome)
    await message.answer(
        f"✅ Принято!\n\n{_STEPS[4][1]}",
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(5),
    )


@router.message(TZWizardStates.step_5_outcome)
async def process_step_5(
    message: Message,
    state: FSMContext,
    db: DatabaseService,
    or_service: OpenRouterService,
) -> None:
    data = await state.get_data()
    await state.update_data(outcome=message.text)
    await state.set_state(TZWizardStates.generating)

    progress_msg = await message.answer(format_generation_progress("generating_tz"))

    tz_data = TZData(
        goal=data.get("goal", ""),
        audience=data.get("audience", ""),
        features=data.get("features", ""),
        constraints=data.get("constraints"),
        outcome=message.text,
    )

    asyncio.create_task(
        _generate_and_send_tz(
            chat_id=message.chat.id,
            user_id=message.from_user.id,
            tz_data=tz_data,
            bot=message.bot,
            db=db,
            or_service=or_service,
            progress_msg_id=progress_msg.message_id,
            state=state,
        )
    )


async def _generate_and_send_tz(
    chat_id: int,
    user_id: int,
    tz_data: TZData,
    bot,
    db: DatabaseService,
    or_service: OpenRouterService,
    progress_msg_id: int,
    state: FSMContext,
) -> None:
    try:
        content, tokens = await _call_llm_for_tz(tz_data, or_service)
        title = make_tz_title(tz_data.goal)

        spec = TechnicalSpec(
            user_id=user_id,
            content=content,
            title=title,
            created_at=datetime.utcnow(),
            tz_data=tz_data,
        )
        spec = await db.save_technical_spec(spec)
        await db.log_generation(user_id, "tz", or_service.settings.default_text_model, True, tokens)

        await bot.delete_message(chat_id, progress_msg_id)

        parts = format_tz_for_telegram(spec)
        for i, part in enumerate(parts):
            kb = tz_done_keyboard() if i == len(parts) - 1 else None
            await bot.send_message(chat_id, part, parse_mode="Markdown", reply_markup=kb)

    except OpenRouterError as e:
        logger.error("TZ generation failed for user %d: %s", user_id, e)
        await db.log_generation(user_id, "tz", or_service.settings.default_text_model, False)
        await bot.edit_message_text(
            text="❌ Сервис перегружен, попробуй через минуту. Нажми /cancel и попробуй снова.",
            chat_id=chat_id,
            message_id=progress_msg_id,
        )
    except Exception as e:
        logger.exception("Unexpected error in TZ generation for user %d", user_id)
        await bot.edit_message_text(
            text="❌ Что-то пошло не так. Попробуй ещё раз.",
            chat_id=chat_id,
            message_id=progress_msg_id,
        )
    finally:
        await state.clear()


async def _call_llm_for_tz(tz_data: TZData, or_service: OpenRouterService) -> tuple[str, int]:
    now = datetime.utcnow().strftime("%d.%m.%Y")
    prompt = _TZ_PROMPT_TEMPLATE.format(
        goal=tz_data.goal,
        audience=tz_data.audience,
        features=tz_data.features,
        constraints=tz_data.constraints or "не указаны",
        outcome=tz_data.outcome,
        date=now,
    )
    return await or_service.complete_text(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=3000,
        temperature=0.6,
    )


# --- Callbacks ---

@router.callback_query(F.data == "tz_go_back")
async def cb_go_back(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    step = data.get("step", 1)

    if step <= 1:
        await callback.answer("Уже на первом шаге")
        return

    prev_step = step - 1
    await state.update_data(step=prev_step)

    state_map = {
        1: TZWizardStates.step_1_goal,
        2: TZWizardStates.step_2_audience,
        3: TZWizardStates.step_3_features,
        4: TZWizardStates.step_4_constraints,
        5: TZWizardStates.step_5_outcome,
    }
    await state.set_state(state_map[prev_step])

    _, question = _STEPS[prev_step - 1]
    await callback.message.answer(
        f"↩️ Возвращаюсь к шагу {prev_step}:\n\n{question}",
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(prev_step, can_go_back=prev_step > 1, skippable=prev_step == 4),
    )
    await callback.answer()


@router.callback_query(F.data == "tz_skip")
async def cb_tz_skip(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(constraints=None, step=5)
    await state.set_state(TZWizardStates.step_5_outcome)
    await callback.message.answer(
        f"⏭ Пропущено.\n\n{_STEPS[4][1]}",
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(5),
    )
    await callback.answer()


@router.callback_query(F.data == "tz_cancel")
async def cb_tz_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.answer(
        "❌ Создание ТЗ отменено. Возвращаюсь в меню.",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "tz_new")
async def cb_tz_new(callback: CallbackQuery, state: FSMContext, db: DatabaseService) -> None:
    await state.clear()
    await state.set_state(TZWizardStates.step_1_goal)
    await state.update_data(step=1)
    await callback.message.answer(
        _STEPS[0][1],
        parse_mode="Markdown",
        reply_markup=tz_wizard_keyboard(1, can_go_back=False),
    )
    await callback.answer()


@router.callback_query(F.data == "tz_copy_hint")
async def cb_tz_copy_hint(callback: CallbackQuery) -> None:
    await callback.answer(
        "Зажми на тексте ТЗ → 'Копировать' в Telegram",
        show_alert=True,
    )


@router.callback_query(F.data == "tz_history")
async def cb_tz_to_history(callback: CallbackQuery) -> None:
    from handlers.history import show_history_list
    await show_history_list(callback.message, callback.from_user.id)
    await callback.answer()
