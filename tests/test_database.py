"""Модульные тесты класса работы с БД (src.database.Database).

Не дублируют проверки ЛР2: проверяют именно требования ЛР3 к БД —
состав записи, идентификацию по тройке, методы add/get/delete.
"""

import os
import tempfile
import unittest

from src.database import COL_ERROR, COL_LOGIN, COL_RESULT, COL_PASSWORD, COL_CONFIRM, TABLE, Database

LOGIN = "ivan_ivanov"
PASSWORD = "Пароль1!"
CONFIRM = "Пароль1!"


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")

    def tearDown(self):
        self.db.close()

    def test_schema_contains_required_fields(self):
        """Одна запись содержит 5 полей из ТЗ; PK по тройке (логин, пароль, подтверждение)."""
        info = self.db._conn.execute(f"PRAGMA table_info({TABLE})").fetchall()
        names = [row["name"] for row in info]
        self.assertEqual(
            names,
            [COL_LOGIN, COL_PASSWORD, COL_CONFIRM, COL_RESULT, COL_ERROR],
        )
        self.assertEqual(
            COL_LOGIN + COL_PASSWORD + COL_CONFIRM,
            "логинпарольподтверждение_пароля",
        )
        pk_cols = [row["name"] for row in info if row["pk"]]
        self.assertEqual(set(pk_cols), {COL_LOGIN, COL_PASSWORD, COL_CONFIRM})

    def test_add_then_get_roundtrip(self):
        """Добавление данных -> получение той же записи."""
        self.db.add(LOGIN, PASSWORD, CONFIRM, True, "")
        rec = self.db.get(LOGIN, PASSWORD, CONFIRM)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.login, LOGIN)
        self.assertEqual(rec.password, PASSWORD)
        self.assertEqual(rec.confirm_password, CONFIRM)
        self.assertIs(rec.result, True)
        self.assertEqual(rec.error_message, "")

    def test_add_failed_result_with_error_message(self):
        """Неуспешный результат сохраняется с текстом ошибки."""
        self.db.add(LOGIN, PASSWORD, CONFIRM, False, "Пароль и подтверждение не совпадают")
        rec = self.db.get(LOGIN, PASSWORD, CONFIRM)
        self.assertIsNotNone(rec)
        self.assertIs(rec.result, False)
        self.assertEqual(rec.error_message, "Пароль и подтверждение не совпадают")

    def test_get_missing_returns_none(self):
        """Нет записи -> None."""
        self.assertIsNone(self.db.get("nobody", "x", "x"))

    def test_identification_by_full_triple(self):
        """Запись идентифицируется по тройке; отличие в любом поле -> другая запись."""
        self.db.add(LOGIN, PASSWORD, CONFIRM, True, "")
        # тот же ключ
        self.assertIsNotNone(self.db.get(LOGIN, PASSWORD, CONFIRM))
        # отличие в подтверждении
        self.assertIsNone(self.db.get(LOGIN, PASSWORD, "другое"))
        # отличие в пароле
        self.assertIsNone(self.db.get(LOGIN, "другой", CONFIRM))
        # отличие в логине
        self.assertIsNone(self.db.get("petrov_p", PASSWORD, CONFIRM))

    def test_add_with_same_key_replaces_record(self):
        """Повторное добавление с тем же ключом обновляет запись."""
        self.db.add(LOGIN, PASSWORD, CONFIRM, False, "старая ошибка")
        self.db.add(LOGIN, PASSWORD, CONFIRM, True, "")
        rec = self.db.get(LOGIN, PASSWORD, CONFIRM)
        self.assertIs(rec.result, True)
        self.assertEqual(rec.error_message, "")
        count = self.db._conn.execute(f"SELECT COUNT(*) FROM {TABLE}").fetchone()[0]
        self.assertEqual(count, 1)

    def test_delete_removes_record(self):
        """Удаление данных по ключу."""
        self.db.add(LOGIN, PASSWORD, CONFIRM, True, "")
        self.assertTrue(self.db.delete(LOGIN, PASSWORD, CONFIRM))
        self.assertIsNone(self.db.get(LOGIN, PASSWORD, CONFIRM))

    def test_delete_missing_returns_false(self):
        """Удаление несуществующей записи -> False, без ошибок."""
        self.assertFalse(self.db.delete("nobody", "x", "x"))

    def test_context_manager_closes_connection(self):
        """Контекст-менеджер открывает и закрывает соединение."""
        with Database(":memory:") as db:
            db.add(LOGIN, PASSWORD, CONFIRM, True, "")
            self.assertIsNotNone(db.get(LOGIN, PASSWORD, CONFIRM))
        with self.assertRaises(Exception):
            db.get(LOGIN, PASSWORD, CONFIRM)

    def test_file_database_persists(self):
        """Файловая БД (не :memory:) сохраняет данные между соединениями."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sub", "test.db")  # каталог создаётся
            db1 = Database(path)
            db1.add(LOGIN, PASSWORD, CONFIRM, True, "")
            db1.close()
            self.assertTrue(os.path.exists(path))
            db2 = Database(path)
            rec = db2.get(LOGIN, PASSWORD, CONFIRM)
            db2.close()
            self.assertIsNotNone(rec)
            self.assertIs(rec.result, True)


if __name__ == "__main__":
    unittest.main()
