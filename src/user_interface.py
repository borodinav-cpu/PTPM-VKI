"""Класс взаимодействия с пользователем (требование «c» ТЗ ЛР3).

Абстрактный базовый класс (модуль ``abc``) выступает интерфейсом:
обязателен метод получения информации от пользователя.

Консольная реализация использует функцию ввода ``input()``.
В тестах ввод подменяется тестовыми заглушками:
``unittest.mock.patch("builtins.input", ...)`` или собственный класс,
реализующий интерфейс :class:`UserInterface`.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class UserInterface(ABC):
    """Интерфейс взаимодействия с пользователем."""

    @abstractmethod
    def get_input(self) -> tuple[str, str, str]:
        """Получить информацию от пользователя.

        Возвращает ``(логин, пароль, подтверждение_пароля)``.
        """
        raise NotImplementedError


class ConsoleUserInterface(UserInterface):
    """Консольная реализация интерфейса на основе ``input()``."""

    def __init__(
        self,
        login_prompt: str = "Введите логин: ",
        password_prompt: str = "Введите пароль: ",
        confirm_prompt: str = "Повторите пароль: ",
    ):
        self.login_prompt = login_prompt
        self.password_prompt = password_prompt
        self.confirm_prompt = confirm_prompt

    def get_input(self) -> tuple[str, str, str]:
        logger.info("ConsoleUserInterface: запрос данных пользователя")
        login = input(self.login_prompt)
        password = input(self.password_prompt)
        confirm = input(self.confirm_prompt)
        # Пароли в лог НЕ пишем.
        logger.info("ConsoleUserInterface: введён логин=%r", login)
        return login, password, confirm
