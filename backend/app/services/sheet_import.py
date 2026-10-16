"""Parse a task spreadsheet into editor rows.

The server knows the file format and nothing about the domain vocabulary: a category
cell leaves here exactly as the sheet holds it, id or label alike.

A row is three slots. A slot the sheet never wrote is absent, so a row that stops
before the quantity column is short; a slot that was written but holds nothing is a
blank cell, which is the repeats problem, not a short row.

The template is written here too, so the columns a person fills in are the ones this parse reads.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unicodedata import east_asian_width

from openpyxl import Workbook, load_workbook
from openpyxl.cell.read_only import EmptyCell
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from app.schemas.api import TaskImportResponse, TaskImportRow

XLSX_SUFFIX = ".xlsx"
CSV_SUFFIX = ".csv"
LEGACY_XLS_SUFFIX = ".xls"
COLUMN_COUNT = 3

TEMPLATE_SHEET = "Tasks"
CATEGORY_SHEET = "Categories"
VALIDATION_LAST_ROW = 500
COLUMN_WIDTH_MIN = 12
COLUMN_WIDTH_MAX = 40

NO_FILE = "import_no_file"
UNSUPPORTED_TYPE = "import_unsupported_type"
LEGACY_XLS = "import_legacy_xls"
EMPTY = "import_empty"
UNREADABLE = "import_unreadable"

TOO_FEW_COLUMNS = "too_few_columns"
EMPTY_CATEGORY = "empty_category"
EMPTY_TEXT = "empty_text"
INVALID_REPEATS = "invalid_repeats"

_HEADER_WORDS = (
    {"category", "类别", "分类"},
    {"text", "文本", "内容"},
    {"quantity", "repeats", "数量", "重复次数"},
)


class SheetImportError(Exception):
    """A file the admin cannot import, named by a stable code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Slot:
    """One column of one row: what the sheet holds, or that it holds nothing there."""

    present: bool
    value: Any


def parse_task_sheet(filename: str | None, data: bytes) -> TaskImportResponse:
    if not filename:
        raise SheetImportError(NO_FILE)
    suffix = Path(filename).suffix.lower()
    if suffix == LEGACY_XLS_SUFFIX:
        raise SheetImportError(LEGACY_XLS)
    if suffix == XLSX_SUFFIX:
        rows, sheet = _xlsx_rows(data)
    elif suffix == CSV_SUFFIX:
        rows, sheet = _csv_rows(filename, data)
    else:
        raise SheetImportError(UNSUPPORTED_TYPE)
    return _walk(rows, sheet)


def build_task_template(headers: Sequence[str], categories: Sequence[str]) -> bytes:
    """The workbook this parse accepts, written from the caller's own words."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = TEMPLATE_SHEET
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(row=1, column=column, value=header)
        cell.font = Font(bold=True)
        samples = categories if column == 1 else ()
        sheet.column_dimensions[get_column_letter(column)].width = _column_width([header, *samples])

    source = workbook.create_sheet(CATEGORY_SHEET)
    for row, category in enumerate(categories, start=1):
        source.cell(row=row, column=1, value=category)
    source.sheet_state = "hidden"

    validation = DataValidation(
        type="list",
        formula1=f"{CATEGORY_SHEET}!$A$1:$A${len(categories)}",
        allow_blank=True,
        showErrorMessage=True,
    )
    validation.sqref = f"A2:A{VALIDATION_LAST_ROW}"
    sheet.add_data_validation(validation)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _column_width(samples: Sequence[str]) -> int:
    """A CJK glyph takes two units, so a short Chinese label does not clip."""
    widest = max(
        (sum(2 if east_asian_width(char) in "WF" else 1 for char in text) for text in samples),
        default=0,
    )
    return min(max(widest + 2, COLUMN_WIDTH_MIN), COLUMN_WIDTH_MAX)


def _xlsx_rows(data: bytes) -> tuple[list[list[Slot]], str]:
    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            worksheet = workbook.active
            rows = [
                [Slot(not isinstance(cell, EmptyCell), cell.value) for cell in row]
                for row in worksheet.iter_rows()
            ]
            return rows, worksheet.title
        finally:
            workbook.close()
    except Exception as exc:
        raise SheetImportError(UNREADABLE) from exc


def _csv_rows(filename: str, data: bytes) -> tuple[list[list[Slot]], str]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SheetImportError(UNREADABLE) from exc
    fields = [[Slot(True, value) for value in row] for row in csv.reader(io.StringIO(text))]
    return fields, Path(filename).name


def _walk(rows: list[list[Slot]], sheet: str) -> TaskImportResponse:
    data_rows = [
        (number, _slots(columns))
        for number, columns in enumerate(rows, start=1)
        if not _blank(columns)
    ]
    header_skipped = bool(data_rows) and _header(data_rows[0][1])
    if header_skipped:
        data_rows = data_rows[1:]
    if not data_rows:
        raise SheetImportError(EMPTY)
    parsed = [_row(number, row_slots) for number, row_slots in data_rows]
    return TaskImportResponse(
        sheet=sheet,
        header_skipped=header_skipped,
        total=len(parsed),
        rows=parsed,
    )


def _slots(columns: Sequence[Slot]) -> list[Slot]:
    return list(columns[:COLUMN_COUNT]) + [Slot(False, None)] * (COLUMN_COUNT - len(columns))


def _blank(columns: Sequence[Slot]) -> bool:
    return all(_text(cell.value) == "" for cell in columns)


def _header(row_slots: Sequence[Slot]) -> bool:
    return all(
        _text(cell.value).lower() in words for cell, words in zip(row_slots, _HEADER_WORDS)
    )


def _row(number: int, row_slots: Sequence[Slot]) -> TaskImportRow:
    category = _text(row_slots[0].value)
    text = _text(row_slots[1].value)
    if not row_slots[2].present:
        return TaskImportRow(
            row=number,
            category=category,
            text=text,
            repeats=None,
            problems=[TOO_FEW_COLUMNS],
        )
    repeats = _repeats(row_slots[2].value)
    problems: list[str] = []
    if not category:
        problems.append(EMPTY_CATEGORY)
    if not text:
        problems.append(EMPTY_TEXT)
    if repeats is None:
        problems.append(INVALID_REPEATS)
    return TaskImportRow(
        row=number,
        category=category,
        text=text,
        repeats=repeats,
        problems=problems,
    )


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _repeats(value: Any) -> int | None:
    """A blank, a formula without a cached result and prose all read as invalid, never a raise."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
    else:
        return None
    if not number.is_integer() or number < 1:
        return None
    return int(number)
