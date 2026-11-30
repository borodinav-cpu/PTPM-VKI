"""Интеграционные тесты ЛР3 (>=3).

Проверяют сквозной сценарий Controller: взаимодействие классов
UserInterface -> Controller -> (Database, RegistrationValidator) -> Notifier.

Изоляция внешних границ обеспечивается тестовыми заглушками:
- пользовательский ввод: unittest.mock.patch("builtins.input", ...) и stub UI;
- отправка данных на внешний сервер: unittest.mock.Mock(spec=Notifier) и stub.

Проверки не дублируют юнит-тесты правил валидации из ЛР2.
"""

import logging
import os
import tempfile
import unittest
from unittest import mock

from src.controller import Controller, OperationResult, format_result_string
from src.database import Database
from src.logging_setup import setup_logging
from src.main import main as app_main
from src.notifier import MailNotifier, Notifier
from src.user_interface import ConsoleUserInterface, UserInterface
from src.validation import RegistrationValidator
from src.validator import mask_password

VALID_LOGIN = "ivan_ivanov"
VALID_PASSWORD = "Пароль1!"
VALID_CONFIRM = "Пароль1!"


class StubUserInterface(UserInterface):
    """Заглушка ввода: возвращает заранее заданную тройку."""

    def __init__(self, login, password, confirm):
        self._triple = (login, password, confirm)
        self.calls = 0

    def get_input(self):
        self.calls += 1
        return self._triple


class StubNotifier(Notifier):
    """Заглушка внешней зависимости: имитирует отправку, записывает сообщения."""

    def __init__(self):
        self.sent = []

    def send(self, message: str) -> bool:
        self.sent.append(message)
        return True


class TestIntegrationControllerFlow(unittest.TestCase):
    """Интеграционные тесты сквозного сценария Controller."""

    def setUp(self):
        self.db = Database(":memory:")
        self.validator = RegistrationValidator()
        self.notifier = mock.Mock(spec=Notifier)
        self.notifier.send.return_value = True
        self.ui = StubUserInterface(VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM)
        self.controller = Controller(
            user_interface=self.ui,
            database=self.db,
            validator=self.validator,
            notifier=self.notifier,
        )

    def tearDown(self):
        self.db.close()

    # --- Integration test 1 ---
    def test_new_valid_data_computed_saved_and_sent(self):
        """Интеграция: нет записи в БД -> вычисление, сохранение в БД, отправка во внешний сервис."""
        result = self.controller.run()

        self.assertIsInstance(result, OperationResult)
        self.assertTrue(result.success)
        self.assertEqual(result.message, "")
        self.assertEqual(result.source, "computed")
        self.assertEqual(result.result_string, "True; ")

        # запись реально сохранена в БД
        rec = self.db.get(VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM)
        self.assertIsNotNone(rec)
        self.assertTrue(rec.result)
        self.assertEqual(rec.error_message, "")

        # строка-результат отправлена сторонней зависимости (заглушка)
        self.notifier.send.assert_called_once_with("True; ")
        self.ui.calls = self.ui.calls  # sanity
        self.assertEqual(self.ui.calls, 1)

    # --- Integration test 2 ---
    def test_existing_data_taken_from_db_validator_not_called(self):
        """Интеграция: запись есть в БД -> результат берётся из БД, валидатор не вызывается."""
        # первый запуск — вычисляет и сохраняет
        first = self.controller.run()
        self.assertEqual(first.source, "computed")

        # второй запуск — тот же контроллер, та же БД, но валидатор замокан
        validator_spy = mock.Mock(spec=RegistrationValidator)
        notifier2 = mock.Mock(spec=Notifier)
        notifier2.send.return_value = True
        controller2 = Controller(
            user_interface=StubUserInterface(VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM),
            database=self.db,
            validator=validator_spy,
            notifier=notifier2,
        )
        second = controller2.run()

        self.assertEqual(second.source, "db")
        self.assertTrue(second.success)
        self.assertEqual(second.message, "")
        validator_spy.validate.assert_not_called()
        notifier2.send.assert_called_once_with("True; ")

    # --- Integration test 3 ---
    def test_invalid_data_computed_stored_and_error_sent(self):
        """Интеграция: невалидные данные -> ошибка вычислена, сохранена в БД, отправлена заглушке."""
        ui = StubUserInterface(VALID_LOGIN, VALID_PASSWORD, "Другое1!")
        notifier = mock.Mock(spec=Notifier)
        notifier.send.return_value = True
        controller = Controller(
            user_interface=ui,
            database=self.db,
            validator=RegistrationValidator(),
            notifier=notifier,
        )

        result = controller.run()

        self.assertFalse(result.success)
        self.assertEqual(result.source, "computed")
        self.assertTrue(result.message)  # текст причины есть
        self.assertEqual(result.result_string, format_result_string(False, result.message))

        rec = self.db.get(VALID_LOGIN, VALID_PASSWORD, "Другое1!")
        self.assertIsNotNone(rec)
        self.assertFalse(rec.result)
        self.assertEqual(rec.error_message, result.message)

        notifier.send.assert_called_once_with(result.result_string)


class TestIntegrationWithInputPatchAndStubNotifier(unittest.TestCase):
    """Интеграция с явными заглушками: patch builtins.input + stub Notifier."""

    # --- Integration test 4 ---
    def test_console_input_patched_and_external_notifier_stubbed(self):
        """Заглушки: ввод пользователя через patch('builtins.input'), отправка — stub Notifier."""
        stub_notifier = StubNotifier()
        with Database(":memory:") as db:
            controller = Controller(
                user_interface=ConsoleUserInterface(),
                database=db,
                validator=RegistrationValidator(),
                notifier=stub_notifier,
            )
            with mock.patch(
                "builtins.input",
                side_effect=[VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM],
            ) as fake_input:
                result = controller.run()

        self.assertTrue(result.success)
        self.assertEqual(result.source, "computed")
        self.assertEqual(fake_input.call_count, 3)
        # внешняя зависимость получила строку-результат (имитация email-сервера)
        self.assertEqual(stub_notifier.sent, ["True; "])

    # --- Integration test 5 ---
    def test_db_cache_with_patched_input_second_call_hits_db(self):
        """Повторный запрос с теми же данными: второй раз из БД, input вызывается снова."""
        stub_notifier = StubNotifier()
        with Database(":memory:") as db:
            controller = Controller(
                user_interface=ConsoleUserInterface(),
                database=db,
                validator=RegistrationValidator(),
                notifier=stub_notifier,
            )
            inputs = [VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM] * 2
            with mock.patch("builtins.input", side_effect=inputs):
                r1 = controller.run()
                r2 = controller.run()

        self.assertEqual(r1.source, "computed")
        self.assertEqual(r2.source, "db")
        self.assertEqual(r1.result_string, r2.result_string)
        self.assertEqual(len(stub_notifier.sent), 2)
        self.assertEqual(stub_notifier.sent[0], stub_notifier.sent[1])


class TestIntegrationLoggingAndMain(unittest.TestCase):
    """Интеграция: логирование, main, безопасность логов (маскирование паролей)."""

    def _close_root_handlers(self):
        """Закрыть handlers корневого логгера (Windows держит файлы открытыми).

        Handlers, помеченные _run_tests_keep (используются run_tests.py для
        суммарного лога), не трогаем.
        """
        root = logging.getLogger()
        for handler in list(root.handlers):
            if getattr(handler, "_run_tests_keep", False):
                continue
            root.removeHandler(handler)
            handler.close()

    def test_controller_exception_is_logged_and_reraised(self):
        """Неуспешный сценарий: исключение логируется и пробрасывается дальше."""
        broken_ui = mock.Mock(spec=UserInterface)
        broken_ui.get_input.side_effect = RuntimeError("boom")
        db = Database(":memory:")
        self.addCleanup(db.close)
        controller = Controller(
            user_interface=broken_ui,
            database=db,
            validator=RegistrationValidator(),
            notifier=mock.Mock(spec=Notifier),
        )
        with self.assertLogs(level=logging.ERROR) as captured:
            with self.assertRaises(RuntimeError):
                controller.run()
        self.assertTrue(any("завершился ошибкой" in m for m in captured.output))

    def test_logging_setup_writes_file_and_masks_passwords(self):
        """Сквозное логирование: файл создаётся; пароли в логах замаскированы."""
        with tempfile.TemporaryDirectory() as tmp:
            try:
                log_path = setup_logging(log_dir=tmp, log_file="app.log")
                self.assertTrue(os.path.exists(log_path))

                # прогоняем сценарий, чтобы в лог попали события
                stub_notifier = StubNotifier()
                with Database(os.path.join(tmp, "t.db")) as db:
                    controller = Controller(
                        user_interface=StubUserInterface(
                            VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM
                        ),
                        database=db,
                        validator=RegistrationValidator(),
                        notifier=stub_notifier,
                    )
                    with self.assertLogs(level=logging.INFO) as captured:
                        controller.run()

                all_logs = "\n".join(captured.output)
                self.assertIn(VALID_LOGIN, all_logs)
                self.assertNotIn(VALID_PASSWORD, all_logs)
                # маска одинаковая для совпадающих паролей
                masked = mask_password(VALID_PASSWORD)
                self.assertIn(masked, all_logs)
                self.assertEqual(mask_password(VALID_PASSWORD), masked)
                self.assertNotEqual(
                    mask_password(VALID_PASSWORD), mask_password("Другой1!")
                )

                with open(log_path, encoding="utf-8") as f:
                    file_content = f.read()
                self.assertIn("Логгер успешно сконфигурирован", file_content)
            finally:
                self._close_root_handlers()

    def test_main_wires_components_and_runs_end_to_end(self):
        """Интеграция main(): собирает зависимости, запускает сценарий, возвращает результат."""
        with tempfile.TemporaryDirectory() as tmp:
            try:
                db_path = os.path.join(tmp, "regs.db")
                log_dir = os.path.join(tmp, "logs")
                with mock.patch(
                    "builtins.input",
                    side_effect=[VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM],
                ), mock.patch("builtins.print"):
                    result = app_main(db_path=db_path, log_dir=log_dir)

                self.assertTrue(result.success)
                self.assertEqual(result.source, "computed")
                self.assertTrue(os.path.exists(db_path))
                self.assertTrue(os.path.isdir(log_dir))

                # повторный запуск main с той же БД должен взять результат из БД
                with mock.patch(
                    "builtins.input",
                    side_effect=[VALID_LOGIN, VALID_PASSWORD, VALID_CONFIRM],
                ), mock.patch("builtins.print"):
                    result2 = app_main(db_path=db_path, log_dir=log_dir)
                self.assertEqual(result2.source, "db")
            finally:
                self._close_root_handlers()


if __name__ == "__main__":
    unittest.main()
