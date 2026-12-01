from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import psycopg
from psycopg.rows import dict_row

from config import DATABASE_PATH, DATABASE_URL, DATA_DIR


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """Small SQLite/PostgreSQL repository. PostgreSQL is recommended on Render."""

    def __init__(self) -> None:
        self.is_postgres = DATABASE_URL.startswith(("postgres://", "postgresql://"))
        if not self.is_postgres:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self) -> Iterator[Any]:
        if self.is_postgres:
            conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        else:
            conn = sqlite3.connect(str(DATABASE_PATH), timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA journal_mode = WAL")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _sql(self, statement: str) -> str:
        return statement.replace("?", "%s") if self.is_postgres else statement

    def initialize(self) -> None:
        if self.is_postgres:
            id_type = "BIGSERIAL PRIMARY KEY"
        else:
            id_type = "INTEGER PRIMARY KEY AUTOINCREMENT"
        with self.connection() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    username TEXT NOT NULL DEFAULT '',
                    first_name TEXT NOT NULL DEFAULT '',
                    last_name TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )"""
            )
            conn.execute(
                f"""CREATE TABLE IF NOT EXISTS orders (
                    id {id_type},
                    user_id BIGINT NOT NULL,
                    username TEXT NOT NULL DEFAULT '',
                    service TEXT NOT NULL,
                    description TEXT NOT NULL,
                    budget TEXT NOT NULL DEFAULT '',
                    deadline TEXT NOT NULL DEFAULT '',
                    customer_name TEXT NOT NULL,
                    contact TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'new',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(user_id)
                )"""
            )
            conn.execute(
                f"""CREATE TABLE IF NOT EXISTS projects (
                    id {id_type},
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    link TEXT NOT NULL DEFAULT '',
                    image TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )"""
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at)")

    def upsert_user(self, user_id: int, username: str, first_name: str, last_name: str) -> None:
        now = utc_now()
        query = self._sql(
            """INSERT INTO users (user_id, username, first_name, last_name, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                   username=excluded.username,
                   first_name=excluded.first_name,
                   last_name=excluded.last_name,
                   updated_at=excluded.updated_at"""
        )
        with self.connection() as conn:
            conn.execute(query, (user_id, username or "", first_name or "", last_name or "", now, now))

    def create_order(
        self,
        user_id: int,
        username: str,
        service: str,
        description: str,
        budget: str,
        deadline: str,
        customer_name: str,
        contact: str,
    ) -> int:
        values = (
            user_id, username or "", service, description, budget, deadline,
            customer_name, contact, "new", utc_now(),
        )
        with self.connection() as conn:
            if self.is_postgres:
                row = conn.execute(
                    self._sql("""INSERT INTO orders
                    (user_id, username, service, description, budget, deadline, customer_name, contact, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id"""),
                    values,
                ).fetchone()
                return int(row["id"])
            cursor = conn.execute(
                """INSERT INTO orders
                (user_id, username, service, description, budget, deadline, customer_name, contact, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                values,
            )
            return int(cursor.lastrowid)

    def get_orders(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                self._sql("SELECT * FROM orders ORDER BY id DESC LIMIT ?"), (max(1, min(limit, 100)),)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_order(self, order_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(self._sql("SELECT * FROM orders WHERE id = ?"), (order_id,)).fetchone()
            return dict(row) if row else None

    def set_order_status(self, order_id: int, status: str) -> bool:
        with self.connection() as conn:
            cursor = conn.execute(
                self._sql("UPDATE orders SET status = ? WHERE id = ?"), (status, order_id)
            )
            return cursor.rowcount > 0

    def order_count(self) -> int:
        with self.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM orders").fetchone()
            return int(row["total"])

    def user_count(self) -> int:
        with self.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()
            return int(row["total"])

    def get_user_ids(self) -> list[int]:
        with self.connection() as conn:
            rows = conn.execute("SELECT user_id FROM users ORDER BY user_id").fetchall()
            return [int(row["user_id"]) for row in rows]

    def add_project(self, title: str, description: str, link: str = "", image: str = "") -> int:
        with self.connection() as conn:
            if self.is_postgres:
                row = conn.execute(
                    self._sql("INSERT INTO projects (title, description, link, image, created_at) VALUES (?, ?, ?, ?, ?) RETURNING id"),
                    (title, description, link, image, utc_now()),
                ).fetchone()
                return int(row["id"])
            cursor = conn.execute(
                "INSERT INTO projects (title, description, link, image, created_at) VALUES (?, ?, ?, ?, ?)",
                (title, description, link, image, utc_now()),
            )
            return int(cursor.lastrowid)

    def get_projects(self) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()
            return [dict(row) for row in rows]

    def get_project(self, project_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(self._sql("SELECT * FROM projects WHERE id = ?"), (project_id,)).fetchone()
            return dict(row) if row else None

    def delete_project(self, project_id: int) -> bool:
        with self.connection() as conn:
            cursor = conn.execute(self._sql("DELETE FROM projects WHERE id = ?"), (project_id,))
            return cursor.rowcount > 0
