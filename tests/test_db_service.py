import pytest
from datetime import datetime

from models.user import UserCreate
from models.tz import TechnicalSpec, TZData


@pytest.mark.asyncio
async def test_init_creates_tables(db_service):
    import sqlite3
    conn = sqlite3.connect(db_service.db_path)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    conn.close()
    assert "users" in tables
    assert "technical_specs" in tables
    assert "generation_logs" in tables


@pytest.mark.asyncio
async def test_upsert_user_creates_new(db_service):
    user = await db_service.upsert_user(UserCreate(user_id=123, username="testuser", first_name="Test"))
    assert user.user_id == 123
    assert user.username == "testuser"
    assert user.total_tzs == 0


@pytest.mark.asyncio
async def test_upsert_user_updates_existing(db_service):
    await db_service.upsert_user(UserCreate(user_id=42, username="old"))
    user = await db_service.upsert_user(UserCreate(user_id=42, username="new"))
    assert user.username == "new"


@pytest.mark.asyncio
async def test_save_spec_and_retrieve(db_service):
    await db_service.upsert_user(UserCreate(user_id=1))
    spec = TechnicalSpec(
        user_id=1,
        content="# ТЗ тест",
        title="Тест проект",
        created_at=datetime.utcnow(),
    )
    saved = await db_service.save_technical_spec(spec)
    assert saved.id is not None

    specs = await db_service.get_user_specs(1)
    assert len(specs) == 1
    assert specs[0].title == "Тест проект"


@pytest.mark.asyncio
async def test_save_spec_limit_5(db_service):
    await db_service.upsert_user(UserCreate(user_id=2))
    for i in range(6):
        spec = TechnicalSpec(
            user_id=2,
            content=f"ТЗ {i}",
            title=f"Проект {i}",
            created_at=datetime.utcnow(),
        )
        await db_service.save_technical_spec(spec)

    specs = await db_service.get_user_specs(2)
    assert len(specs) == 5


@pytest.mark.asyncio
async def test_get_spec_by_id_wrong_user_returns_none(db_service):
    await db_service.upsert_user(UserCreate(user_id=10))
    spec = TechnicalSpec(user_id=10, content="тест", title="тест", created_at=datetime.utcnow())
    saved = await db_service.save_technical_spec(spec)

    result = await db_service.get_spec_by_id(saved.id, user_id=999)
    assert result is None


@pytest.mark.asyncio
async def test_delete_spec(db_service):
    await db_service.upsert_user(UserCreate(user_id=5))
    spec = TechnicalSpec(user_id=5, content="тест", title="тест", created_at=datetime.utcnow())
    saved = await db_service.save_technical_spec(spec)

    deleted = await db_service.delete_spec(saved.id, user_id=5)
    assert deleted is True

    result = await db_service.get_spec_by_id(saved.id, user_id=5)
    assert result is None


@pytest.mark.asyncio
async def test_log_generation(db_service):
    await db_service.upsert_user(UserCreate(user_id=7))
    await db_service.log_generation(7, "tz", "claude-3.5-sonnet", True, 500)
    import sqlite3
    conn = sqlite3.connect(db_service.db_path)
    row = conn.execute("SELECT * FROM generation_logs WHERE user_id=7").fetchone()
    conn.close()
    assert row is not None
    assert row[2] == "tz"
