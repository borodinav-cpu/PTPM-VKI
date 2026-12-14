#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Запуск тестов с измерением покрытия кода coverage.

Требуется:
    pip install coverage

Использование:
    python run_coverage.py
    python run_coverage.py --html   # также сгенерировать HTML-отчёт в htmlcov/
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    parser = argparse.ArgumentParser(description="Запуск тестов с покрытием кода")
    parser.add_argument(
        "--html",
        action="store_true",
        help="сгенерировать HTML-отчёт в папку htmlcov/",
    )
    args = parser.parse_args()

    try:
        import coverage  # type: ignore
    except ImportError:
        print("Ошибка: модуль coverage не установлен.")
        print("Установите его командой: pip install coverage")
        return 1

    cov = coverage.Coverage(
        source=["src"],
        omit=[
            "*/tests/*",
            "*/__pycache__/*",
            "*/run_tests.py",
            "*/run_coverage.py",
        ],
    )
    cov.start()

    # Запускаем unittest
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "tests", "-v"],
        cwd=BASE_DIR,
    )

    cov.stop()
    cov.save()

    print("\n" + "=" * 70)
    print("ОТЧЁТ ПОКРЫТИЯ КОДА (coverage)")
    print("=" * 70)
    cov.report(show_missing=True)

    if args.html:
        html_dir = os.path.join(BASE_DIR, "htmlcov")
        cov.html_report(directory=html_dir)
        print(f"\nHTML-отчёт сохранён в: {os.path.join(html_dir, 'index.html')}")

    return 0 if result.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
