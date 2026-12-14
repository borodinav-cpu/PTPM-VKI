import io
import sys
import unittest
from datetime import datetime
from pathlib import Path

from src.converter import Converter


def _configure_stdout() -> None:
    """Чтобы русский текст корректно отображался в Windows-консоли."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _collect_detailed_cases() -> list[dict]:
    """Собирает подробные данные по каждому проверяемому случаю."""
    cases = [
        # (вход, описание/диапазон, ожидаемый результат)
        (100.7, "Граница: [100.7; +∞)", 1000),
        (150.3, "Диапазон: [100.7; +∞)", 1000),
        (999.9, "Диапазон: [100.7; +∞)", 1000),
        (100.6, "Около границы: (0; 100.7)", 100),
        (65.7, "Диапазон: (0; 100.7)", 65),
        (1.9, "Диапазон: (0; 100.7)", 1),
        (0.1, "Около границы сверху: (0; 100.7)", 0),
        (0.0, "Особый случай: x == 0.0", "ValueError"),
        (-0.1, "Около границы снизу: [-30.4; 0)", -5),
        (-1.0, "Диапазон: [-30.4; 0)", -6),
        (-12.8, "Диапазон: [-30.4; 0)", -17),
        (-29.9, "Диапазон: [-30.4; 0)", -34),
        (-30.4, "Граница: [-30.4; 0)", -35),
        (-30.5, "Граница: (-∞; -30.5]", -2000),
        (-50.0, "Диапазон: (-∞; -30.5]", -2000),
        (-94.5, "Диапазон: (-∞; -30.5]", -2000),
        (-1000.0, "Диапазон: (-∞; -30.5]", -2000),
    ]

    rows: list[dict] = []
    for x, description, expected in cases:
        try:
            actual = Converter.do(x)
            actual_text = str(actual)
            ok = actual == expected
        except Exception as exc:
            actual_text = type(exc).__name__
            ok = type(exc).__name__ == str(expected)

        rows.append(
            {
                "input": x,
                "description": description,
                "expected": str(expected),
                "actual": actual_text,
                "status": "OK" if ok else "FAIL",
            }
        )
    return rows


def run() -> int:
    _configure_stdout()
    project_root = Path(__file__).resolve().parent
    logs_dir = project_root / "Logs"
    logs_dir.mkdir(exist_ok=True)
    log_file = logs_dir / "converter_tests.log"

    # Загружаем тесты конвертера
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(project_root / "tests"), pattern="test_converter.py")

    # Запускаем тесты и перехватываем вывод
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2)
    result = runner.run(suite)

    # Подробные данные по входам/выходам
    detailed_rows = _collect_detailed_cases()

    # Формируем отчёт
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append("ЛОГ ТЕСТИРОВАНИЯ: Converter.do")
    lines.append(f"Дата и время: {timestamp}")
    lines.append("=" * 78)
    lines.append("")
    lines.append("1) РЕЗУЛЬТАТЫ UNITTEST:")
    lines.append(stream.getvalue().rstrip())
    lines.append("")
    lines.append("-" * 78)
    lines.append("2) ПОДРОБНЫЕ ПРОВЕРКИ (входное значение -> ожидаемый/фактический результат):")
    lines.append("-" * 96)
    header = f"{'№':<4}{'Вход x':<12}{'Ожидали':<14}{'Получили':<14}{'Статус':<8}Описание"
    lines.append(header)
    lines.append("-" * 96)
    for i, row in enumerate(detailed_rows, start=1):
        lines.append(
            f"{i:<4}{str(row['input']):<12}{row['expected']:<14}{row['actual']:<14}{row['status']:<8}{row['description']}"
        )
    lines.append("-" * 96)

    passed_cases = sum(1 for row in detailed_rows if row["status"] == "OK")
    failed_cases = sum(1 for row in detailed_rows if row["status"] != "OK")

    lines.append("")
    lines.append("3) ИТОГ:")
    lines.append(f"  Unit-тестов всего : {result.testsRun}")
    lines.append(f"  Unit-тестов OK    : {result.testsRun - len(result.failures) - len(result.errors)}")
    lines.append(f"  Unit-тестов FAIL  : {len(result.failures)}")
    lines.append(f"  Unit-тестов ERROR : {len(result.errors)}")
    lines.append(f"  Подробных проверок: {len(detailed_rows)}")
    lines.append(f"  Подробных OK      : {passed_cases}")
    lines.append(f"  Подробных FAIL    : {failed_cases}")
    lines.append(f"  Общий статус      : {'PASSED' if result.wasSuccessful() and failed_cases == 0 else 'FAILED'}")
    lines.append("=" * 78)

    if result.failures:
        lines.append("")
        lines.append("ПРОВАЛЫ UNITTEST:")
        for test, traceback_text in result.failures:
            lines.append(f"\n--- {test} ---")
            lines.append(traceback_text.rstrip())

    if result.errors:
        lines.append("")
        lines.append("ОШИБКИ UNITTEST:")
        for test, traceback_text in result.errors:
            lines.append(f"\n--- {test} ---")
            lines.append(traceback_text.rstrip())

    report = "\n".join(lines) + "\n"

    # Пишем в файл (перезаписываем актуальным результатом) и дублируем в консоль
    log_file.write_text(report, encoding="utf-8")
    print(report)
    print(f"Лог сохранён в: {log_file}")

    return 0 if (result.wasSuccessful() and failed_cases == 0) else 1


if __name__ == "__main__":
    sys.exit(run())
