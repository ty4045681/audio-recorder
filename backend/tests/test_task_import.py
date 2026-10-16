"""The spreadsheet import: the parse, its problem codes and its refusals."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.core.settings import get_app_settings

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
XLS_TYPE = "application/vnd.ms-excel"
CSV_TYPE = "text/csv"


def _auth(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/admin/login", json={"password": get_app_settings().admin_password}
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _book(rows: list[list[object]], title: str = "Tasks") -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = title
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _import(
    client: TestClient,
    headers: dict[str, str],
    filename: str,
    data: bytes,
    content_type: str = XLSX_TYPE,
):
    return client.post(
        "/api/v1/admin/tasks/import",
        headers=headers,
        files={"file": (filename, data, content_type)},
    )


def test_import_happy_path(client):
    headers = _auth(client)
    data = _book(
        [
            ["positive", "Hey Eva", 2],
            ["正样本（完整唤醒词）", "مرحبا بالعالم", 1],
            ["near_negative", "Hey Ava", 3],
        ]
    )
    res = _import(client, headers, "tasks.xlsx", data)
    assert res.status_code == 200, res.text
    assert res.json() == {
        "sheet": "Tasks",
        "header_skipped": False,
        "total": 3,
        "rows": [
            {"row": 1, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
            {
                "row": 2,
                "category": "正样本（完整唤醒词）",
                "text": "مرحبا بالعالم",
                "repeats": 1,
                "problems": [],
            },
            {
                "row": 3,
                "category": "near_negative",
                "text": "Hey Ava",
                "repeats": 3,
                "problems": [],
            },
        ],
    }


def test_import_skips_a_header_row_in_either_language(client):
    headers = _auth(client)
    english = _import(
        client,
        headers,
        "en.xlsx",
        _book([["Category", "Text", "Quantity"], ["positive", "Hey Eva", 2]]),
    )
    assert english.status_code == 200, english.text
    assert english.json()["header_skipped"] is True
    assert english.json()["total"] == 1
    assert english.json()["rows"] == [
        {"row": 2, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []}
    ]

    chinese = _import(
        client,
        headers,
        "zh.xlsx",
        _book([[" 类别 ", "文本", "数量"], ["positive", "Hey Eva", 2]]),
    )
    assert chinese.status_code == 200, chinese.text
    assert chinese.json()["header_skipped"] is True
    assert chinese.json()["rows"] == [
        {"row": 2, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []}
    ]


def test_import_treats_a_near_miss_header_as_data(client):
    headers = _auth(client)
    res = _import(
        client,
        headers,
        "tasks.xlsx",
        _book([["Category", "Text", "Repeat"], ["positive", "Hey Eva", 2]]),
    )
    assert res.status_code == 200, res.text
    assert res.json() == {
        "sheet": "Tasks",
        "header_skipped": False,
        "total": 2,
        "rows": [
            {
                "row": 1,
                "category": "Category",
                "text": "Text",
                "repeats": None,
                "problems": ["invalid_repeats"],
            },
            {"row": 2, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
        ],
    }


def test_import_drops_blank_rows_and_keeps_sheet_row_numbers(client):
    headers = _auth(client)
    data = _book(
        [
            ["positive", "Hey Eva", 2],
            [None, None, None],
            ["near_negative", "Hey Ava", 1],
            ["", "   ", ""],
        ]
    )
    res = _import(client, headers, "tasks.xlsx", data)
    assert res.status_code == 200, res.text
    assert res.json() == {
        "sheet": "Tasks",
        "header_skipped": False,
        "total": 2,
        "rows": [
            {"row": 1, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
            {
                "row": 3,
                "category": "near_negative",
                "text": "Hey Ava",
                "repeats": 1,
                "problems": [],
            },
        ],
    }


def test_import_reports_a_row_that_stops_before_the_third_column(client):
    headers = _auth(client)
    data = _book([["positive", "Hey Eva", 2], ["incomplete", "Hey"], ["free_speech"]])
    res = _import(client, headers, "tasks.xlsx", data)
    assert res.status_code == 200, res.text
    assert res.json() == {
        "sheet": "Tasks",
        "header_skipped": False,
        "total": 3,
        "rows": [
            {"row": 1, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
            {
                "row": 2,
                "category": "incomplete",
                "text": "Hey",
                "repeats": None,
                "problems": ["too_few_columns"],
            },
            {
                "row": 3,
                "category": "free_speech",
                "text": "",
                "repeats": None,
                "problems": ["too_few_columns"],
            },
        ],
    }


def test_import_reports_a_non_numeric_quantity(client):
    headers = _auth(client)
    data = _book(
        [
            ["positive", "Hey Eva", 2.0],
            ["near_negative", "Hey Ava", "many"],
            ["incomplete", "Hey Eve", "2.5"],
            ["free_speech", "Hey Ivy", 0],
            ["near_negative", "Hey Owl", "=1+2"],
        ]
    )
    res = _import(client, headers, "tasks.xlsx", data)
    assert res.status_code == 200, res.text
    assert res.json()["rows"] == [
        {"row": 1, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
        {
            "row": 2,
            "category": "near_negative",
            "text": "Hey Ava",
            "repeats": None,
            "problems": ["invalid_repeats"],
        },
        {
            "row": 3,
            "category": "incomplete",
            "text": "Hey Eve",
            "repeats": None,
            "problems": ["invalid_repeats"],
        },
        {
            "row": 4,
            "category": "free_speech",
            "text": "Hey Ivy",
            "repeats": None,
            "problems": ["invalid_repeats"],
        },
        {
            "row": 5,
            "category": "near_negative",
            "text": "Hey Owl",
            "repeats": None,
            "problems": ["invalid_repeats"],
        },
    ]


def test_import_reports_empty_cells_and_a_blank_quantity(client):
    headers = _auth(client)
    data = _book(
        [
            ["positive", "Hey Eva", 2],
            [None, "Hey Ava", 1],
            ["near_negative", None, 1],
            ["incomplete", "Hey Eve", ""],
        ]
    )
    res = _import(client, headers, "tasks.xlsx", data)
    assert res.status_code == 200, res.text
    assert res.json()["rows"] == [
        {"row": 1, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
        {
            "row": 2,
            "category": "",
            "text": "Hey Ava",
            "repeats": 1,
            "problems": ["empty_category"],
        },
        {
            "row": 3,
            "category": "near_negative",
            "text": "",
            "repeats": 1,
            "problems": ["empty_text"],
        },
        {
            "row": 4,
            "category": "incomplete",
            "text": "Hey Eve",
            "repeats": None,
            "problems": ["invalid_repeats"],
        },
    ]


def test_import_refuses_a_legacy_xls(client):
    headers = _auth(client)
    res = _import(client, headers, "tasks.xls", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", XLS_TYPE)
    assert res.status_code == 400
    assert res.json() == {"detail": "import_legacy_xls"}


def test_import_refuses_a_file_that_is_not_a_spreadsheet(client):
    headers = _auth(client)
    broken = _import(client, headers, "tasks.xlsx", b"this is not a zip archive")
    assert broken.status_code == 400
    assert broken.json() == {"detail": "import_unreadable"}

    foreign = _import(client, headers, "notes.txt", b"positive,Hey Eva,2", "text/plain")
    assert foreign.status_code == 400
    assert foreign.json() == {"detail": "import_unsupported_type"}


def test_import_refuses_a_request_without_a_file(client):
    headers = _auth(client)
    res = client.post("/api/v1/admin/tasks/import", headers=headers)
    assert res.status_code == 400
    assert res.json() == {"detail": "import_no_file"}


def test_import_refuses_a_sheet_with_no_data_rows(client):
    headers = _auth(client)
    empty = _import(client, headers, "empty.xlsx", _book([]))
    assert empty.status_code == 400
    assert empty.json() == {"detail": "import_empty"}

    header_only = _import(
        client, headers, "header.xlsx", _book([["Category", "Text", "Quantity"]])
    )
    assert header_only.status_code == 400
    assert header_only.json() == {"detail": "import_empty"}


def test_import_reads_a_csv(client):
    headers = _auth(client)
    data = b"category,text,quantity\npositive,Hey Eva,2\nnear_negative,Hey Ava,1\n"
    res = _import(client, headers, "tasks.csv", data, CSV_TYPE)
    assert res.status_code == 200, res.text
    assert res.json() == {
        "sheet": "tasks.csv",
        "header_skipped": True,
        "total": 2,
        "rows": [
            {"row": 2, "category": "positive", "text": "Hey Eva", "repeats": 2, "problems": []},
            {
                "row": 3,
                "category": "near_negative",
                "text": "Hey Ava",
                "repeats": 1,
                "problems": [],
            },
        ],
    }


def test_import_is_repeatable_and_writes_nothing(client):
    headers = _auth(client)
    data = _book([["positive", "Hey Eva", 2], ["near_negative", "Hey Ava", "many"]])
    before = client.get("/api/v1/admin/tasks", headers=headers).json()
    first = _import(client, headers, "tasks.xlsx", data)
    second = _import(client, headers, "tasks.xlsx", data)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json() == second.json()
    assert client.get("/api/v1/admin/tasks", headers=headers).json() == before
