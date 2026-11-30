"""Модульные тесты класса сторонней зависимости (src.notifier).

Класс реализует абстрактный базовый класс (abc) и только имитирует
передачу данных стороннему процессу (например, email-серверу):
реальной сети нет. В тестах отправка подменяется тестовыми заглушками.
"""

import unittest
from unittest import mock

from src.notifier import MailNotifier, Notifier


class TestNotifier(unittest.TestCase):
    def test_interface_is_abstract_base_class(self):
        """Notifier — абстрактный базовый класс (abc); нельзя инстанцировать."""
        with self.assertRaises(TypeError):
            Notifier()  # type: ignore[abstract]

    def test_abstract_method_body_raises_not_implemented(self):
        stub = MailNotifier()
        with self.assertRaises(NotImplementedError):
            Notifier.send(stub, "x")

    def test_mail_notifier_is_notifier(self):
        self.assertIsInstance(MailNotifier(), Notifier)

    def test_send_is_simulation_no_network(self):
        """send() только имитирует передачу данных: запоминает сообщение, возвращает True."""
        notifier = MailNotifier(address="mail@example.local")
        ok = notifier.send("True; ")
        self.assertIs(ok, True)
        self.assertEqual(notifier.sent, ["True; "])
        notifier.send("False; ошибка")
        self.assertEqual(notifier.sent, ["True; ", "False; ошибка"])

    def test_send_can_be_replaced_by_test_stub(self):
        """Отправка данных на внешний сервер подменяется тестовой заглушкой (mock)."""
        notifier = mock.Mock(spec=Notifier)
        notifier.send.return_value = True
        self.assertTrue(notifier.send("строка-результат"))
        notifier.send.assert_called_once_with("строка-результат")

    def test_default_address(self):
        self.assertTrue(MailNotifier().address)


if __name__ == "__main__":
    unittest.main()
