import re
from datetime import datetime
from typing import Optional

from models.tz import TechnicalSpec

MAX_MSG_LEN = 4096
_MD2_SPECIAL = r"\_*[]()~`>#+-=|{}.!"


def escape_md(text: str) -> str:
    """Escape MarkdownV2 special characters."""
    return re.sub(r"([_*\[\]()~`>#+=|{}.!\\-])", r"\\\1", text)


def split_long_text(text: str, max_len: int = MAX_MSG_LEN) -> list[str]:
    """Split text into chunks of at most max_len characters, breaking at newlines."""
    if len(text) <= max_len:
        return [text]

    parts: list[str] = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > max_len:
            if current:
                parts.append(current)
            current = line
        else:
            current += line
    if current:
        parts.append(current)
    return parts


def format_tz_for_telegram(spec: TechnicalSpec) -> list[str]:
    """Returns list of message parts (each ≤ 4096 chars), plain Markdown."""
    header = f"✅ *Техническое задание готово!*\n📅 {spec.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
    full_text = header + spec.content
    return split_long_text(full_text)


def format_spec_list_item(spec: TechnicalSpec, index: int) -> str:
    date_str = spec.created_at.strftime("%d.%m.%y")
    return f"{index}. *{spec.title[:50]}* — {date_str}"


def truncate_title(text: str, max_length: int = 60) -> str:
    text = text.strip()
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def make_tz_title(goal: str) -> str:
    """Generate a short title from the project goal."""
    first_line = goal.strip().split("\n")[0]
    return truncate_title(first_line, 60)


def format_generation_progress(step: str) -> str:
    messages = {
        "thinking": "✍️ Думаю...",
        "generating_tz": "⚙️ Генерирую ТЗ... Это займёт ~10-20 секунд",
        "generating_image": "🎨 Генерирую изображение... Это займёт ~20-60 секунд",
        "enhancing_prompt": "✨ Улучшаю промпт...",
        "analyzing_deploy": "🔍 Анализирую проект и подбираю платформу...",
    }
    return messages.get(step, "⏳ Обрабатываю запрос...")


def format_deploy_recommendation(rec_text: str) -> str:
    return f"🚀 *Рекомендации по деплою*\n\n{rec_text}"
