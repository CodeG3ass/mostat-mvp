from pathlib import Path
import pytest
from openpyxl import Workbook
from mosstat_api.parsers import parse_file

@pytest.mark.parametrize('code', ['consumer_price_index','population_income','poverty_rate','disease_incidence','medical_staff'])
def test_year_columns(tmp_path, code):
    path = tmp_path / 'annual.xlsx'
    book = Workbook()
    sheet = book.active
    sheet.append(['Категория', 2023, 2024])
    sheet.append(['Тестовая категория', 10, 12.5])
    book.save(path)
    rows = parse_file(path, code, '%')
    assert [(r.period,r.value) for r in rows] == [('2023',10),('2024',12.5)]
    assert rows[-1].source_cell == 'Sheet!R2C3'

def test_month_rows(tmp_path):
    path = tmp_path / 'monthly.xlsx'
    book = Workbook()
    sheet = book.active
    sheet.append(['Год','январь','февраль'])
    sheet.append([2024,101.2,100.5])
    book.save(path)
    with pytest.raises(ValueError, match='category'):
        parse_file(path,'consumer_price_index','%')
    rows = parse_file(path,'consumer_price_index','%','К предыдущему месяцу')
    assert [(r.period,r.value) for r in rows] == [('2024-01',101.2),('2024-02',100.5)]
