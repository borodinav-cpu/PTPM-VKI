import unittest

from src.converter import Converter


class TestConverterDo(unittest.TestCase):
    """Юнит-тесты для Converter.do()."""

    # --- Диапазон [100.7; +∞) -> 1000 ---

    def test_range_ge_100_7_returns_1000(self):
        self.assertEqual(Converter.do(100.7), 1000)  # нижняя граница диапазона
        self.assertEqual(Converter.do(150.3), 1000)
        self.assertEqual(Converter.do(999.9), 1000)

    # --- Диапазон (0; 100.7) -> целая часть (отбрасывание дробной части) ---

    def test_positive_below_100_7_returns_integer_part(self):
        self.assertEqual(Converter.do(0.1), 0)      # близко к нулю сверху
        self.assertEqual(Converter.do(1.9), 1)
        self.assertEqual(Converter.do(65.7), 65)
        self.assertEqual(Converter.do(100.6), 100)  # близко к границе 100.7

    # --- x == 0.0 -> ValueError ---

    def test_zero_raises_value_error(self):
        with self.assertRaises(ValueError):
            Converter.do(0.0)

    # --- Диапазон [-30.4; 0) -> int(x) - 5 ---

    def test_negative_from_minus_30_4_to_zero_returns_int_part_minus_5(self):
        # int() в Python отбрасывает дробную часть к нулю, что соответствует ТЗ.
        self.assertEqual(Converter.do(-0.1), -5)    # int(-0.1)=0  -> 0 - 5 = -5
        self.assertEqual(Converter.do(-1.0), -6)    # int(-1.0)=-1 -> -1 - 5 = -6
        self.assertEqual(Converter.do(-12.8), -17)  # int(-12.8)=-12 -> -12 - 5 = -17
        self.assertEqual(Converter.do(-29.9), -34)  # int(-29.9)=-29 -> -29 - 5 = -34
        self.assertEqual(Converter.do(-30.4), -35)  # граница: int(-30.4)=-30 -> -30 - 5 = -35

    # --- Диапазон (-∞; -30.5] -> -2000 ---

    def test_range_le_minus_30_5_returns_minus_2000(self):
        self.assertEqual(Converter.do(-30.5), -2000)  # граница диапазона
        self.assertEqual(Converter.do(-50.0), -2000)
        self.assertEqual(Converter.do(-94.5), -2000)
        self.assertEqual(Converter.do(-1000.0), -2000)

    # --- Граничные значения (сводно) ---

    def test_boundary_values(self):
        """Отдельная проверка всех граничных точек из ТЗ."""
        # Верхняя граница: 100.7 входит в [100.7; +∞) -> 1000
        self.assertEqual(Converter.do(100.7), 1000)
        self.assertEqual(Converter.do(100.6), 100)   # чуть ниже границы -> (0; 100.7)

        # Ноль: особый случай -> ValueError
        with self.assertRaises(ValueError):
            Converter.do(0.0)
        self.assertEqual(Converter.do(0.1), 0)       # чуть выше нуля -> (0; 100.7)
        self.assertEqual(Converter.do(-0.1), -5)     # чуть ниже нуля -> [-30.4; 0)

        # Нижние границы: -30.4 и -30.5
        self.assertEqual(Converter.do(-30.4), -35)   # входит в [-30.4; 0)
        self.assertEqual(Converter.do(-30.5), -2000) # входит в (-∞; -30.5]


if __name__ == "__main__":
    unittest.main()
