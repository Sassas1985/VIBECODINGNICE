import sqlite3
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional

from models.user import User, UserCreate
from models.tz import TechnicalSpec


class DatabaseService:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._lock = asyncio.Lock()

    def _get_conn(self) -> sqlite3.Connection:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    async def init_db(self) -> None:
        async with self._lock:
            await asyncio.get_event_loop().run_in_executor(None, self._init_db_sync)

    def _init_db_sync(self) -> None:
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_activity DATETIME,
                    total_tzs INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS technical_specs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    content TEXT NOT NULL,
                    title TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(user_id)
                );

                CREATE TABLE IF NOT EXISTS generation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    type TEXT CHECK(type IN ('tz','image','deploy','claude')),
                    model_used TEXT,
                    success BOOLEAN,
                    tokens_used INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)
            conn.commit()
        finally:
            conn.close()

    async def upsert_user(self, user: UserCreate) -> User:
        async with self._lock:
            return await asyncio.get_event_loop().run_in_executor(None, self._upsert_user_sync, user)

    def _upsert_user_sync(self, user: UserCreate) -> User:
        conn = self._get_conn()
        try:
            now = datetime.utcnow().isoformat()
            conn.execute("""
                INSERT INTO users (user_id, username, first_name, first_seen, last_activity)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name,
                    last_activity = excluded.last_activity
            """, (user.user_id, user.username, user.first_name, now, now))
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user.user_id,)).fetchone()
            return User(
                user_id=row["user_id"],
                username=row["username"],
                first_name=row["first_name"],
                first_seen=datetime.fromisoformat(row["first_seen"]),
                last_activity=datetime.fromisoformat(row["last_activity"]),
                total_tzs=row["total_tzs"],
            )
        finally:
            conn.close()

    async def update_last_activity(self, user_id: int) -> None:
        async with self._lock:
            await asyncio.get_event_loop().run_in_executor(None, self._update_activity_sync, user_id)

    def _update_activity_sync(self, user_id: int) -> None:
        conn = self._get_conn()
        try:
            conn.execute(
                "UPDATE users SET last_activity = ? WHERE user_id = ?",
                (datetime.utcnow().isoformat(), user_id),
            )
            conn.commit()
        finally:
            conn.close()

    async def save_technical_spec(self, spec: TechnicalSpec) -> TechnicalSpec:
        async with self._lock:
            return await asyncio.get_event_loop().run_in_executor(None, self._save_spec_sync, spec)

    def _save_spec_sync(self, spec: TechnicalSpec) -> TechnicalSpec:
        conn = self._get_conn()
        try:
            now = datetime.utcnow().isoformat()
            cur = conn.execute(
                "INSERT INTO technical_specs (user_id, content, title, created_at) VALUES (?, ?, ?, ?)",
                (spec.user_id, spec.content, spec.title, now),
            )
            spec_id = cur.lastrowid

            # Keep only last 5 specs per user
            rows = conn.execute(
                "SELECT id FROM technical_specs WHERE user_id = ? ORDER BY created_at DESC",
                (spec.user_id,),
            ).fetchall()
            if len(rows) > 5:
                ids_to_delete = [r["id"] for r in rows[5:]]
                conn.execute(
                    f"DELETE FROM technical_specs WHERE id IN ({','.join('?' * len(ids_to_delete))})",
                    ids_to_delete,
                )

            conn.execute(
                "UPDATE users SET total_tzs = total_tzs + 1 WHERE user_id = ?",
                (spec.user_id,),
            )
            conn.commit()

            spec.id = spec_id
            spec.created_at = datetime.fromisoformat(now)
            return spec
        finally:
            conn.close()

    async def get_user_specs(self, user_id: int, limit: int = 5) -> list[TechnicalSpec]:
        async with self._lock:
            return await asyncio.get_event_loop().run_in_executor(None, self._get_specs_sync, user_id, limit)

    def _get_specs_sync(self, user_id: int, limit: int) -> list[TechnicalSpec]:
        conn = self._get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM technical_specs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
            return [
                TechnicalSpec(
                    id=r["id"],
                    user_id=r["user_id"],
                    content=r["content"],
                    title=r["title"] or "Без названия",
                    created_at=datetime.fromisoformat(r["created_at"]),
                )
                for r in rows
            ]
        finally:
            conn.close()

    async def get_spec_by_id(self, spec_id: int, user_id: int) -> Optional[TechnicalSpec]:
        async with self._lock:
            return await asyncio.get_event_loop().run_in_executor(None, self._get_spec_by_id_sync, spec_id, user_id)

    def _get_spec_by_id_sync(self, spec_id: int, user_id: int) -> Optional[TechnicalSpec]:
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM technical_specs WHERE id = ? AND user_id = ?",
                (spec_id, user_id),
            ).fetchone()
            if not row:
                return None
            return TechnicalSpec(
                id=row["id"],
                user_id=row["user_id"],
                content=row["content"],
                title=row["title"] or "Без названия",
                created_at=datetime.fromisoformat(row["created_at"]),
            )
        finally:
            conn.close()

    async def delete_spec(self, spec_id: int, user_id: int) -> bool:
        async with self._lock:
            return await asyncio.get_event_loop().run_in_executor(None, self._delete_spec_sync, spec_id, user_id)

    def _delete_spec_sync(self, spec_id: int, user_id: int) -> bool:
        conn = self._get_conn()
        try:
            cur = conn.execute(
                "DELETE FROM technical_specs WHERE id = ? AND user_id = ?",
                (spec_id, user_id),
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    async def log_generation(
        self,
        user_id: int,
        gen_type: str,
        model_used: str,
        success: bool,
        tokens_used: int = 0,
    ) -> None:
        async with self._lock:
            await asyncio.get_event_loop().run_in_executor(
                None, self._log_gen_sync, user_id, gen_type, model_used, success, tokens_used
            )

    def _log_gen_sync(self, user_id: int, gen_type: str, model_used: str, success: bool, tokens_used: int) -> None:
        conn = self._get_conn()
        try:
            conn.execute(
                "INSERT INTO generation_logs (user_id, type, model_used, success, tokens_used) VALUES (?, ?, ?, ?, ?)",
                (user_id, gen_type, model_used, success, tokens_used),
            )
            conn.commit()
        finally:
            conn.close()
