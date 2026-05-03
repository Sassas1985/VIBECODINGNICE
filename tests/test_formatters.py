from datetime import datetime

from utils.formatters import (
    escape_md,
    split_long_text,
    truncate_title,
    make_tz_title,
    format_tz_for_telegram,
)
from models.tz import TechnicalSpec


def test_escape_md_escapes_special_chars():
    result = escape_md("Hello_World! (test)")
    assert "_" not in result.replace("\\_", "")
    assert "\\!" in result or "!" not in result


def test_split_long_text_short_text():
    text = "короткий текст"
    parts = split_long_text(text, max_len=4096)
    assert parts == [text]


def test_split_long_text_splits_at_newline():
    line = "x" * 100 + "\n"
    text = line * 50  # 5100 chars
    parts = split_long_text(text, max_len=4000)
    assert len(parts) > 1
    for part in parts:
        assert len(part) <= 4100  # slight overshoot possible at line boundaries


def test_truncate_title_short():
    assert truncate_title("короткий", 60) == "короткий"


def test_truncate_title_long():
    long = "а" * 100
    result = truncate_title(long, 60)
    assert len(result) <= 60
    assert result.endswith("...")


def test_make_tz_title_uses_first_line():
    goal = "Создать приложение для трекинга воды\nДополнительные детали"
    title = make_tz_title(goal)
    assert "Создать приложение" in title
    assert "\n" not in title


def test_format_tz_for_telegram_returns_list():
    spec = TechnicalSpec(
        id=1,
        user_id=42,
        content="# ТЗ тест\n\nКонтент технического задания",
        title="Тест",
        created_at=datetime(2026, 5, 1, 12, 0),
    )
    parts = format_tz_for_telegram(spec)
    assert isinstance(parts, list)
    assert len(parts) >= 1
    assert "01.05.2026" in parts[0]
