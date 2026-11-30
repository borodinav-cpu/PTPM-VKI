"""Класс-контроллер (требование «e» ТЗ ЛР3).

``Controller`` реализует сквозной бизнес-сценарий:

1. У пользователя запрашиваются входные данные (класс взаимодействия).
2. Проверка: если для данных нет записи в БД -> результат вычисляется
   (класс вычислений/валидации) и добавляется запись в БД;
   если запись есть -> результат берётся из БД.
3. Строка-результат отправляется сторонней зависимости (класс сторонней
   зависимости).
4. Метод возвращает результат выполнения операции.

Сквозное логирование ключевых событий (успех/неуспех) включено.
Пароли никогда не попадают в логи в открытом виде.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from src.database import Database
from src.notifier import Notifier
from src.user_interface import UserInterface
from src.validation import RegistrationValidator
from src.validator import mask_password

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OperationResult:
    """Результат выполнения операции, возвращаемый Controller."""

    success: bool          # результат проверки (результат_авторизации)
    message: str           # сообщение об ошибке ('' если ошибки нет)
    source: str            # 'computed' — вычислено и сохранено; 'db' — из БД
    result_string: str     # строка-результат, отправленная сторонней зависимости

    def __str__(self) -> str:
        return self.result_string


class Controller:
    """Объединяющий класс-контроллер, реализующий бизнес-логику."""

    def __init__(
        self,
        user_interface: UserInterface,
        database: Database,
        validator: RegistrationValidator,
        notifier: Notifier,
    ):
        self.user_interface = user_interface
        self.database = database
        self.validator = validator
        self.notifier = notifier

    # ------------------------------------------------------------------ run
    def run(self) -> OperationResult:
        """Выполнить сквозной сценарий. Возвращает результат операции."""
        logger.info("Controller: сценарий запущен")
        try:
            result = self._execute()
        except Exception:
            # Неуспешный запрос: параметры + текст ошибки + traceback.
            logger.exception("Controller: сценарий завершился ошибкой")
            raise

        if result.success:
            logger.info("Controller: успешный запрос, результат=%s", result.result_string)
        else:
            logger.warning(
                "Controller: неуспешный запрос, результат=%s", result.result_string
            )
        logger.info("Controller: сценарий завершён, источник=%s", result.source)
        return result

    # ------------------------------------------------------------- internal
    def _execute(self) -> OperationResult:
        # 1. Запрос входных данных у пользователя.
        login, password, confirm = self.user_interface.get_input()
        logger.info(
            "Controller: входные данные логин=%r пароль=%s подтверждение=%s",
            login,
            mask_password(password),
            mask_password(confirm),
        )

        # 2. Проверка БД; при отсутствии записи — вычисление и добавление.
        record = self.database.get(login, password, confirm)
        if record is not None:
            source = "db"
            success = record.result
            message = record.error_message
            logger.info("Controller: результат взят из БД (кэш)")
        else:
            source = "computed"
            success, message = self.validator.validate(login, password, confirm)
            self.database.add(
                login=login,
                password=password,
                confirm_password=confirm,
                result=success,
                error_message=message,
            )
            logger.info("Controller: результат вычислен и сохранён в БД")

        # 3. Отправка строки-результата сторонней зависимости.
        result_string = format_result_string(success, message)
        sent_ok = self.notifier.send(result_string)
        logger.info(
            "Controller: строка-результат отправлена сторонней зависимости, ok=%s",
            bool(sent_ok),
        )

        # 4. Возврат результата выполнения операции.
        return OperationResult(
            success=success,
            message=message,
            source=source,
            result_string=result_string,
        )


def format_result_string(success: bool, message: str) -> str:
    """Строка-результат, которая отправляется сторонней зависимости."""
    return f"{success}; {message}"
