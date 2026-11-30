"""Точка входа приложения ЛР3.

Собирает классы: взаимодействие с пользователем, БД, вычисления/валидация,
сторонняя зависимость — и запускает сквозной сценарий класса-контроллера.
Сквозное логирование настраивается здесь, в главной точке входа.
"""

from __future__ import annotations

import logging

from src.controller import Controller, OperationResult
from src.database import Database
from src.logging_setup import setup_logging
from src.notifier import MailNotifier
from src.user_interface import ConsoleUserInterface
from src.validation import RegistrationValidator

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = "registrations.db"


def main(
    db_path: str = DEFAULT_DB_PATH,
    log_dir: str = "Logs",
) -> OperationResult:
    """Настроить логирование, собрать контроллер, выполнить сценарий."""
    log_path = setup_logging(log_dir=log_dir)
    logger.info("Приложение запущено; лог-файл: %s", log_path)
    logger.info("База данных: %s", db_path)

    with Database(db_path) as database:
        controller = Controller(
            user_interface=ConsoleUserInterface(),
            database=database,
            validator=RegistrationValidator(),
            notifier=MailNotifier(),
        )
        result = controller.run()

    logger.info("Приложение завершено; результат: %s", result.result_string)
    print(result.success)
    print(result.message)
    return result


if __name__ == "__main__":
    main()
