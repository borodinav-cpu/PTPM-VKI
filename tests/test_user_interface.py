"""Модульные тесты класса взаимодействия с пользователем (src.user_interface).

Проверка изоляции: пользовательский ввод подменяется тестовыми заглушками
(unittest.mock.patch("builtins.input", ...) и собственный класс-заглушка).
"""

import unittest
from unittest import mock

from src.user_interface import ConsoleUserInterface, UserInterface

TRIPLE = ("ivan_ivanov", "Пароль1!", "Пароль1!")


class StubUserInterface(UserInterface):
    """Тестовая заглушка ввода, реализующая интерфейс UserInterface."""

    def __init__(self, triple):
        self.triple = triple
        self.calls = 0

    def get_input(self):
        self.calls += 1
        return self.triple


class TestUserInterface(unittest.TestCase):
    def test_interface_is_abstract_base_class(self):
        """UserInterface — абстрактный базовый класс (abc); нельзя инстанцировать."""
        with self.assertRaises(TypeError):
            UserInterface()  # type: ignore[abstract]

    def test_abstract_method_body_raises_not_implemented(self):
        """Тело абстрактного метода поднимает NotImplementedError при прямом вызове."""
        stub = StubUserInterface(TRIPLE)
        with self.assertRaises(NotImplementedError):
            UserInterface.get_input(stub)

    def test_console_implementation_uses_input(self):
        """ConsoleUserInterface получает данные через input(); ввод подменён заглушкой."""
        ui = ConsoleUserInterface()
        with mock.patch("builtins.input", side_effect=list(TRIPLE)) as fake_input:
            result = ui.get_input()
        self.assertEqual(result, TRIPLE)
        self.assertEqual(fake_input.call_count, 3)

    def test_console_implementation_is_user_interface(self):
        self.assertIsInstance(ConsoleUserInterface(), UserInterface)

    def test_custom_stub_implementation(self):
        """Собственная тестовая заглушка реализует интерфейс и подменяет ввод."""
        stub = StubUserInterface(TRIPLE)
        self.assertIsInstance(stub, UserInterface)
        self.assertEqual(stub.get_input(), TRIPLE)
        self.assertEqual(stub.get_input(), TRIPLE)
        self.assertEqual(stub.calls, 2)


if __name__ == "__main__":
    unittest.main()
