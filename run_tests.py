# -*- coding: utf-8 -*-
"""Суммарный прогон всех тестов проекта с сохранением протоколов в Logs/.

Использование:
    python run_tests.py

Создаёт папку Logs/ и два файла:
    * Logs/unittest_results.log — протокол unittest (verbose: список тестов,
      статусы ok/FAIL/ERROR, итоговая сводка);
    * Logs/test_logging.log     — события модуля logging, зафиксированные во
      время прогона тестов (сквозное логирование, маскирование паролей и т.п.).

Код возврата: 0 — все тесты пройдены, 1 — есть провалы/ошибки.
"""

from __future__ import annotations

import datetime
import io
import logging
import os
import sys
import unittest

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "Logs")
RESULTS_LOG = os.path.join(LOG_DIR, "unittest_results.log")
TEST_LOGGING_LOG = os.path.join(LOG_DIR, "test_logging.log")

sys.path.insert(0, BASE_DIR)


class _TeeStream(io.TextIOBase):
    """Дублирует запись одновременно в несколько потоков."""

    def __init__(self, *streams):
        self._streams = streams

    def write(self, s):
        for stream in self._streams:
            stream.write(s)
        return len(s)

    def flush(self):
        for stream in self._streams:
            stream.flush()


def _install_logging_capture():
    """Настроить логирование в консоль + Logs/test_logging.log.

    Интеграционные тесты вызывают src.logging_setup.setup_logging(), который
    по умолчанию удаляет root-handlers. Патчим его так, чтобы наш файл-логгер
    тестов сохранялся на протяжении всего суммарного прогона.
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    test_log_handler = logging.FileHandler(TEST_LOGGING_LOG, encoding="utf-8")
    test_log_handler.setLevel(logging.DEBUG)
    test_log_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | [%(levelname)-7s] | %(name)s | %(message)s",
            "%Y-%m-%d %H:%M:%S",
        )
    )
    # Помечаем handler, чтобы setup_logging() и тесты не закрывали его.
    test_log_handler._run_tests_keep = True  # type: ignore[attr-defined]

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | [%(levelname)-7s] | %(message)s",
            "%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()
    root.addHandler(console_handler)
    root.addHandler(test_log_handler)

    # Сохраняем наш handler при вызовах setup_logging() из тестируемого кода.
    try:
        import src.logging_setup as logging_setup

        original_setup = logging_setup.setup_logging

        def patched_setup_logging(*args, **kwargs):
            root_logger = logging.getLogger()
            kept = [
                h
                for h in root_logger.handlers
                if getattr(h, "_run_tests_keep", False)
            ]
            for h in kept:
                root_logger.removeHandler(h)
            try:
                path = original_setup(*args, **kwargs)
            finally:
                current_root = logging.getLogger()
                for h in kept:
                    if h not in current_root.handlers:
                        current_root.addHandler(h)
            return path

        logging_setup.setup_logging = patched_setup_logging
    except Exception:
        logging.exception("Не удалось пропатчить src.logging_setup.setup_logging")

    return test_log_handler


def main() -> int:
    test_log_handler = _install_logging_capture()
    logging.info("Запуск суммарного прогона тестов ЛР3")

    buffer = io.StringIO()
    # Пишем verbose-протокол unittest и в буфер (для файла), и в stdout.
    runner_stream = _TeeStream(sys.stdout, buffer)
    loader = unittest.TestLoader()
    suite = loader.discover(os.path.join(BASE_DIR, "tests"), top_level_dir=BASE_DIR)

    started_at = datetime.datetime.now()
    runner = unittest.TextTestRunner(stream=runner_stream, verbosity=2)
    result = runner.run(suite)
    finished_at = datetime.datetime.now()

    protocol = buffer.getvalue()
    header = (
        f"Протокол суммарного прогона unittest (ЛР3)\n"
        f"Дата: {started_at.isoformat(sep=' ', timespec='seconds')}\n"
        f"Длительность: {(finished_at - started_at).total_seconds():.3f}s\n"
        f"Всего: {result.testsRun} | Успешно: {result.testsRun - len(result.failures) - len(result.errors) - len(getattr(result, 'skipped', []))} | "
        f"Провалено: {len(result.failures)} | Ошибок: {len(result.errors)} | "
        f"Пропущено: {len(getattr(result, 'skipped', []))}\n"
        + "=" * 78
        + "\n"
    )

    os.makedirs(LOG_DIR, exist_ok=True)
    with open(RESULTS_LOG, "w", encoding="utf-8") as f:
        f.write(header)
        f.write(protocol)

    logging.info(
        "Итог: всего=%s, провалено=%s, ошибок=%s, пропущено=%s, успешность=%s",
        result.testsRun,
        len(result.failures),
        len(result.errors),
        len(getattr(result, "skipped", [])),
        result.wasSuccessful(),
    )

    # Закрываем наш handler, чтобы файл освободился на Windows.
    root = logging.getLogger()
    root.removeHandler(test_log_handler)
    test_log_handler.close()

    print("\nПротокол тестов: " + os.path.relpath(RESULTS_LOG, BASE_DIR))
    print("Лог событий:     " + os.path.relpath(TEST_LOGGING_LOG, BASE_DIR))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
