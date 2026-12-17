import tempfile
import unittest
from pathlib import Path
from mosstat_api.parsers import clean_number, clean_period, parse_file
from mosstat_api.sources import SOURCES

class ParserTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(clean_number("1\xa0234,50"), 1234.5)
        self.assertEqual(clean_number(0), 0)
        self.assertIsNone(clean_number("—"))
        for value in ("inf", "nan", "не число"):
            with self.assertRaises(ValueError):
                clean_number(value)

    def test_periods(self):
        self.assertEqual(clean_period("2024 г."), "2024")
        self.assertEqual(clean_period("2024-01"), "2024-01")
        for value in ("2024-13", "2024-00", "1800", "январь"):
            with self.assertRaises(ValueError):
                clean_period(value)

    def test_each_dataset_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.csv"
            path.write_text('period,category,unit,value\n2024,Тест,%,"12,5"\n', encoding="utf-8")
            for source in SOURCES:
                with self.subTest(dataset=source.code):
                    result = parse_file(path, source.code)
                    self.assertEqual(result[0].value, 12.5)
                    self.assertEqual(result[0].source_cell, "CSV:2")

    def test_duplicates_and_bounds(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            for text in ('2024,Тест,%,101\n', '2024,Тест,%,5\n2024,Тест,%,5\n'):
                path.write_text('period,category,unit,value\n'+text, encoding="utf-8")
                with self.assertRaises(ValueError):
                    parse_file(path, 'poverty_rate')

if __name__ == '__main__':
    unittest.main()
