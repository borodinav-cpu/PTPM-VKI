"""Класс вычислений / валидации (требование «a» ТЗ ЛР3).

Класс содержит один публичный метод — тот самый метод, который был
реализован в Лабораторной работе №1 (проект «Регистрация»):
комплексная проверка данных пользователя при регистрации.

Реализация переиспользует готовую функцию ``src.validator.validate_registration``
из Лабораторной работы №2; этот класс лишь оборачивает её в объектный
интерфейс. Тонкая обёртка намеренно оставлена подменяемой (можно замокать
``src.validator.validate_registration`` или сам метод класса) — это упрощает
изоляцию модулей в тестах.
"""

from __future__ import annotations

import logging

from src.validator import validate_registration as _validate_registration

logger = logging.getLogger(__name__)


class RegistrationValidator:
    """Класс вычислений/валидации. Ровно один публичный метод."""

    def validate(self, login: str, password: str, confirm: str) -> tuple[bool, str]:
        """Проверить данные регистрации.

        Возвращает ``(успех: bool, сообщение: str)``:
        при успехе сообщение пустое, при ошибке — текст причины.
        """
        success, message = _validate_registration(login, password, confirm)
        logger.debug(
            "RegistrationValidator.validate: login=%r -> success=%s",
            login,
            success,
        )
        return success, message
