"""Сквозное логирование (требование ЛР1 / ЛР3).

Параллельный вывод в консоль и в файл, уровень DEBUG,
формат ``время | [LEVEL  ] | сообщение``.
Конфиденциальные данные (пароли) в логи НЕ попадают
(маскирование ``src.validator.mask_password``).
"""

from __future__ import annotations

import logging
import os
import sys

LOG_FORMAT = "%(asctime)s | [%(levelname)-7s] | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

DEFAULT_LOG_DIR = "Logs"
DEFAULT_LOG_FILE = "app.log"


def setup_logging(
    log_dir: str = DEFAULT_LOG_DIR,
    log_file: str = DEFAULT_LOG_FILE,
    level: int = logging.DEBUG,
) -> str:
    """Настроить корневой логгер. Возвращает путь к лог-файлу."""
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, log_file)

    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

    root.addHandler(console)
    root.addHandler(file_handler)

    logging.info("Логгер успешно сконфигурирован (консоль + файл %s)", log_path)
    return log_path
