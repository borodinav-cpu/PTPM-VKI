"""Модульные тесты класса вычислений/валидации (src.validation.RegistrationValidator).

Класс содержит один метод из ЛР1 и делегирует реализацию
``src.validator.validate_registration`` (ЛР2). Полные проверки правил
валидации уже реализованы в ЛР2 (tests/test_validator.py на ветке Lab_2)
и здесь НЕ дублируются: проверяется сама обёртка и изоляция.
"""

import unittest
from unittest import mock

from src.validation import RegistrationValidator

VALID = ("ivan_ivanov", "Пароль1!", "Пароль1!")


class TestRegistrationValidator(unittest.TestCase):
    def test_exactly_one_public_method(self):
        """Класс содержит ровно один публичный метод."""
        public = [n for n in dir(RegistrationValidator) if not n.startswith("_")]
        self.assertEqual(public, ["validate"])

    def test_valid_registration_returns_true_and_empty_message(self):
        success, message = RegistrationValidator().validate(*VALID)
        self.assertIs(success, True)
        self.assertEqual(message, "")

    def test_invalid_registration_returns_false_and_reason(self):
        success, message = RegistrationValidator().validate("ivan_ivanov", "Пароль1!", "другой!")
        self.assertIs(success, False)
        self.assertTrue(message)

    def test_delegates_to_lab2_validate_registration(self):
        """Изоляция: метод зовёт src.validator.validate_registration; можно замокать."""
        with mock.patch(
            "src.validation._validate_registration", return_value=(False, "причина")
        ) as fn:
            success, message = RegistrationValidator().validate(*VALID)
        fn.assert_called_once_with(*VALID)
        self.assertEqual((success, message), (False, "причина"))


if __name__ == "__main__":
    unittest.main()
