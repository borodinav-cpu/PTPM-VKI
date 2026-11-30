"""Класс работы с базой данных (требование «b» ТЗ ЛР3).

SQLite (встроенный модуль ``sqlite3``), без внешних зависимостей.

Одна запись таблицы содержит (проект «Регистрация»):
    логин                 — логин;
    пароль                — пароль;
    подтверждение_пароля  — подтверждение пароля;
    результат_авторизации — результат проверки (True/False), как ``INTEGER`` 1/0;
    сообщение_об_ошибке   — текст ошибки, если она есть (иначе пустая строка).

Каждая запись идентифицируется по тройке
(логин, пароль, подтверждение_пароля): составной первичный ключ.

Методы: добавление (:meth:`add`), получение (:meth:`get`), удаление (:meth:`delete`).

В логи НЕ попадают пароли в открытом виде — только маска
(:func:`src.validator.mask_password`).
"""

from __future__ import annotations

import logging
import os
import sqlite3
from dataclasses import dataclass

from src.validator import mask_password

logger = logging.getLogger(__name__)

TABLE = "registrations"

COL_LOGIN = "логин"
COL_PASSWORD = "пароль"
COL_CONFIRM = "подтверждение_пароля"
COL_RESULT = "результат_авторизации"
COL_ERROR = "сообщение_об_ошибке"

_CREATE_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    {COL_LOGIN}     TEXT NOT NULL,
    {COL_PASSWORD}  TEXT NOT NULL,
    {COL_CONFIRM}   TEXT NOT NULL,
    {COL_RESULT}    INTEGER NOT NULL,
    {COL_ERROR}     TEXT NOT NULL DEFAULT '',
    PRIMARY KEY ({COL_LOGIN}, {COL_PASSWORD}, {COL_CONFIRM})
)
"""

_KEY_WHERE_SQL = (
    f"WHERE {COL_LOGIN} = ? AND {COL_PASSWORD} = ? AND {COL_CONFIRM} = ?"
)


@dataclass(frozen=True)
class RegistrationRecord:
    """Запись из БД (одна строка таблицы)."""

    login: str
    password: str
    confirm_password: str
    result: bool            # результат_авторизации
    error_message: str      # сообщение_об_ошибке ('' если ошибки нет)


class Database:
    """Класс работы с базой данных.

    ``db_path`` — путь к файлу SQLite или ``":memory:"`` (для тестов).
    """

    def __init__(self, db_path: str = "registrations.db"):
        self.db_path = db_path
        if db_path != ":memory:":
            parent = os.path.dirname(os.path.abspath(db_path))
            os.makedirs(parent, exist_ok=True)
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        with self._conn:
            self._conn.execute(_CREATE_TABLE_SQL)
        logger.info("Database: открыта БД %s, таблица '%s' готова", db_path, TABLE)

    # ------------------------------------------------------------------ add
    def add(
        self,
        login: str,
        password: str,
        confirm_password: str,
        result: bool,
        error_message: str = "",
    ) -> RegistrationRecord:
        """Добавить (или заменить запись с тем же ключом) данные в БД."""
        with self._conn:
            self._conn.execute(
                f"""
                INSERT OR REPLACE INTO {TABLE}
                    ({COL_LOGIN}, {COL_PASSWORD}, {COL_CONFIRM},
                     {COL_RESULT}, {COL_ERROR})
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    login,
                    password,
                    confirm_password,
                    1 if result else 0,
                    error_message,
                ),
            )
        logger.info(
            "Database.add: логин=%r пароль=%s подтверждение=%s результат=%s ошибка=%r",
            login,
            mask_password(password),
            mask_password(confirm_password),
            bool(result),
            error_message,
        )
        return RegistrationRecord(
            login=login,
            password=password,
            confirm_password=confirm_password,
            result=bool(result),
            error_message=error_message,
        )

    # ------------------------------------------------------------------ get
    def get(
        self, login: str, password: str, confirm_password: str
    ) -> RegistrationRecord | None:
        """Получить запись по ключу (логин, пароль, подтверждение_пароля).

        Возвращает :class:`RegistrationRecord` или ``None``, если записи нет.
        """
        row = self._conn.execute(
            f"""
            SELECT {COL_LOGIN}, {COL_PASSWORD}, {COL_CONFIRM},
                   {COL_RESULT}, {COL_ERROR}
            FROM {TABLE}
            {_KEY_WHERE_SQL}
            """,
            (login, password, confirm_password),
        ).fetchone()
        if row is None:
            logger.info(
                "Database.get: запись не найдена логин=%r пароль=%s подтверждение=%s",
                login,
                mask_password(password),
                mask_password(confirm_password),
            )
            return None
        logger.info(
            "Database.get: запись найдена логин=%r результат=%s",
            login,
            bool(row[COL_RESULT]),
        )
        return RegistrationRecord(
            login=row[COL_LOGIN],
            password=row[COL_PASSWORD],
            confirm_password=row[COL_CONFIRM],
            result=bool(row[COL_RESULT]),
            error_message=row[COL_ERROR],
        )

    # --------------------------------------------------------------- delete
    def delete(self, login: str, password: str, confirm_password: str) -> bool:
        """Удалить запись по ключу. Возвращает True, если что-то удалено."""
        with self._conn:
            cursor = self._conn.execute(
                f"DELETE FROM {TABLE} {_KEY_WHERE_SQL}",
                (login, password, confirm_password),
            )
        removed = cursor.rowcount > 0
        logger.info(
            "Database.delete: логин=%r пароль=%s подтверждение=%s удалено=%s",
            login,
            mask_password(password),
            mask_password(confirm_password),
            removed,
        )
        return removed

    # ------------------------------------------------------------ lifecycle
    def close(self) -> None:
        self._conn.close()
        logger.info("Database.close: соединение с БД закрыто")

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
