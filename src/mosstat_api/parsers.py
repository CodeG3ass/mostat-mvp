"""Conservative adapters for long CSV and Excel with explicit year columns."""
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path
from mosstat_api.sources import SOURCES_BY_CODE

def clean_text(value):
    return " ".join(str(value if value is not None else "").replace("\xa0", " ").split())

def clean_number(value):
    text = clean_text(value).replace(" ", "").replace(",", ".").replace("−", "-")
    if text in {"", "-", "—", "…", "...", "н/д", "x"}:
        return None
    number = float(text.rstrip("%"))
    if not math.isfinite(number):
        raise ValueError("Non-finite observation")
    return number

def clean_period(value):
    text = clean_text(value)
    match = re.fullmatch(r"((?:19|20)\d{2})(?:[-.](0[1-9]|1[0-2]))?(?:\s*г\.?|\.0)?", text)
    if not match:
        raise ValueError(f"Unsupported period: {text}")
    return match[1] + (f"-{match[2]}" if match[2] else "")

@dataclass(frozen=True)
class Record:
    period: str
    category: str
    unit: str
    value: float
    source_cell: str

def validate(records, code):
    if not records:
        raise ValueError("No observations found; check sheet layout and units")
    seen = set()
    for row in records:
        key = row.period, row.category, row.unit
        if key in seen:
            raise ValueError(f"Duplicate observation: {key}")
        seen.add(key)
        if not row.category or not row.unit or not math.isfinite(row.value):
            raise ValueError(f"Invalid observation: {row}")
        if row.value < 0 or (code == "poverty_rate" and row.value > 100):
            raise ValueError(f"Value outside allowed bounds: {row}")
    return records

MONTHS = {name: index for index, name in enumerate(("январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"), 1)}

def parse_file(path: Path, code: str, unit: str | None = None, category: str | None = None):
    if code not in SOURCES_BY_CODE:
        raise ValueError("Unknown dataset")
    records = []
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"period", "category", "unit", "value"} <= set(reader.fieldnames or []):
                raise ValueError("CSV requires period,category,unit,value columns")
            for index, row in enumerate(reader, 2):
                value = clean_number(row["value"])
                if value is not None:
                    records.append(Record(clean_period(row["period"]), clean_text(row["category"]), clean_text(row["unit"]), value, f"CSV:{index}"))
    else:
        if not unit:
            raise ValueError("Excel import requires explicit --unit from source heading")
        if path.suffix.lower() == ".xlsx":
            from openpyxl import load_workbook
            book = load_workbook(path, data_only=True, read_only=True)
            sheets = [(sheet.title, list(sheet.values)) for sheet in book]
            book.close()
        elif path.suffix.lower() == ".xls":
            import xlrd
            book = xlrd.open_workbook(path)
            sheets = [(sheet.name, [sheet.row_values(i) for i in range(sheet.nrows)]) for sheet in book.sheets()]
        else:
            raise ValueError("Supported formats: .csv, .xls, .xlsx")
        for sheet_name, rows in sheets:
            columns = {}
            months = {}
            for row_index, cells in enumerate(rows, 1):
                month_header = {col: MONTHS[clean_text(cell).casefold()] for col, cell in enumerate(cells) if clean_text(cell).casefold() in MONTHS}
                if month_header:
                    if not category:
                        raise ValueError("Monthly layout requires --category specifying the index comparison base")
                    months = month_header
                    continue
                if months:
                    year = next((clean_text(cell).removesuffix('.0') for cell in cells[:min(months)] if re.fullmatch(r'(19|20)\d{2}(\.0)?', clean_text(cell))), None)
                    if year:
                        for col, month in months.items():
                            value = clean_number(cells[col] if col < len(cells) else None)
                            if value is not None:
                                records.append(Record(f"{year}-{month:02d}", category, unit, value, f"{sheet_name}!R{row_index}C{col+1}"))
                    continue
                header = {}
                for col, cell in enumerate(cells):
                    try:
                        header[col] = clean_period(cell)
                    except ValueError:
                        pass
                if header:
                    columns = header
                    continue
                if not columns:
                    continue
                category = clean_text(" / ".join(clean_text(c) for c in cells[:min(columns)] if clean_text(c)))
                if not category:
                    continue
                for col, period in columns.items():
                    if col >= len(cells):
                        continue
                    try:
                        value = clean_number(cells[col])
                    except ValueError as exc:
                        raise ValueError(f"{sheet_name}!R{row_index}C{col+1}: {exc}") from exc
                    if value is not None:
                        records.append(Record(period, category, unit, value, f"{sheet_name}!R{row_index}C{col+1}"))
    return validate(records, code)
