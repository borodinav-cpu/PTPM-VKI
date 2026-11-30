"""Класс сторонней зависимости (требование «d» ТЗ ЛР3).

Абстрактный базовый класс (модуль ``abc``) выступает интерфейсом:
обязателен метод передачи данных стороннему процессу.

Конкретная реализация :class:`MailNotifier` — ЗАГЛУШКА (stub):
внутри она *исключительно имитирует* передачу данных (например,
строки-результата на email-сервер). Реальная сеть/почтовый сервер
НЕ используются, никакие данные никуда не отправляются.

В интеграционных тестах класс подменяется тестовой заглушкой:
``unittest.mock.Mock(spec=Notifier)`` или собственный класс,
реализующий интерфейс :class:`Notifier`, — чтобы проверять изоляцию
модулей и фиксировать отправленные данные.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class Notifier(ABC):
    """Интерфейс сторонней зависимости: отправка строки-результата."""

    @abstractmethod
    def send(self, message: str) -> bool:
        """Передать строку-результат стороннему процессу. Успех -> True."""
        raise NotImplementedError


class MailNotifier(Notifier):
    """Имитация email-сервера (тестовая заглушка).

    ``send`` не выполняет сетевых вызовов: сообщение запоминается
    в ``sent`` (имитация передачи данных стороннему процессу) и
    протоколируется в лог. Возвращает ``True``.
    """

    def __init__(self, address: str = "notifier@example.local"):
        self.address = address
        self.sent: list[str] = []

    def send(self, message: str) -> bool:
        self.sent.append(message)
        logger.info(
            "MailNotifier.send: имитация передачи данных на %s: %r",
            self.address,
            message,
        )
        return True
