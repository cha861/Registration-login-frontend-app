"""Repository layer: all SQL queries for users and auth sessions."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.database import Database


class UserRepository:
    """Persists and queries users and sessions in the SQLite database."""

    def __init__(self, db: Database):
        self.db = db

    @staticmethod
    def _row_to_user(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "gmail": row["gmail"],
            "phone": row["phone"],
            "password_hash": row["password_hash"],
            "created_at": row["created_at"],
        }

    def find_by_username(self, username: str) -> dict[str, Any] | None:
        with self.db.session() as conn:
            row = conn.execute(
                """
                SELECT id, username, gmail, phone, password_hash, created_at
                FROM users
                WHERE username = ?
                """,
                (username,),
            ).fetchone()
        return self._row_to_user(row)

    def find_by_gmail(self, gmail: str) -> dict[str, Any] | None:
        with self.db.session() as conn:
            row = conn.execute(
                """
                SELECT id, username, gmail, phone, password_hash, created_at
                FROM users
                WHERE gmail = ?
                """,
                (gmail,),
            ).fetchone()
        return self._row_to_user(row)

    def create_user(
        self,
        *,
        username: str,
        gmail: str,
        phone: str,
        password_hash: str,
        created_at: str,
    ) -> dict[str, Any]:
        with self.db.session() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (username, gmail, phone, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username, gmail, phone, password_hash, created_at),
            )
            user_id = cursor.lastrowid
        return {
            "id": user_id,
            "username": username,
            "gmail": gmail,
            "phone": phone,
            "created_at": created_at,
        }

    def create_session(
        self,
        *,
        token_hash: str,
        user_id: int,
        created_at: str,
        expires_at: str,
    ) -> None:
        with self.db.session() as conn:
            conn.execute(
                """
                INSERT INTO sessions (token_hash, user_id, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (token_hash, user_id, created_at, expires_at),
            )

    def find_user_by_session_token_hash(
        self, token_hash: str, now_iso: str
    ) -> dict[str, Any] | None:
        with self.db.session() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.username, u.gmail, u.phone, u.created_at
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = ? AND s.expires_at > ?
                """,
                (token_hash, now_iso),
            ).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "gmail": row["gmail"],
            "phone": row["phone"],
            "created_at": row["created_at"],
        }

    def delete_session(self, token_hash: str) -> None:
        with self.db.session() as conn:
            conn.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash,),
            )

    def delete_expired_sessions(self, now_iso: str) -> int:
        with self.db.session() as conn:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE expires_at <= ?",
                (now_iso,),
            )
            return cursor.rowcount
