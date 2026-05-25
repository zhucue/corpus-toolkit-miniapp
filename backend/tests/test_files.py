from io import BytesIO

import xlwt
from httpx import AsyncClient
from openpyxl import Workbook
from sqlalchemy import func, select

from app.core.database import AsyncSessionLocal
from app.models.base import AnalysisLog
from app.services.file_extract import extract_text_from_file


def test_extract_gb18030_txt() -> None:
    data = extract_text_from_file("sample.txt", "中文语料内容".encode("gb18030"))

    assert data.file_type == "txt"
    assert data.text == "中文语料内容"
    assert data.warnings[0].code == "NON_UTF8_TEXT"


def test_extract_xlsx_cells() -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sheet A"
    worksheet.append(["token", "count"])
    worksheet.append(["academic", 3])
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()

    data = extract_text_from_file("sample.xlsx", buffer.getvalue())

    assert data.file_type == "excel"
    assert "# Sheet: Sheet A" in data.text
    assert "academic\t3" in data.text


def test_extract_xls_cells() -> None:
    workbook = xlwt.Workbook()
    worksheet = workbook.add_sheet("Sheet A")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    worksheet.write(0, 0, "token")  # pyright: ignore[reportUnknownMemberType]
    worksheet.write(0, 1, "count")  # pyright: ignore[reportUnknownMemberType]
    worksheet.write(1, 0, "academic")  # pyright: ignore[reportUnknownMemberType]
    worksheet.write(1, 1, 3)  # pyright: ignore[reportUnknownMemberType]
    buffer = BytesIO()
    workbook.save(buffer)  # pyright: ignore[reportUnknownMemberType]

    data = extract_text_from_file("sample.xls", buffer.getvalue())

    assert data.file_type == "excel"
    assert "# Sheet: Sheet A" in data.text
    assert "academic\t3" in data.text


async def test_extract_text_api_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/files/extract-text",
        files={"file": ("sample.txt", b"hello world", "text/plain")},
        data={"fileName": "sample.txt"},
    )

    body = response.json()
    assert body["code"] == 2001


async def test_extract_text_api_returns_text_without_analysis_log(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/files/extract-text",
        headers=auth_headers,
        files={"file": ("sample.txt", b"hello world", "text/plain")},
        data={"fileName": "sample.txt"},
    )

    body = response.json()
    assert body["code"] == 0
    assert body["data"]["fileName"] == "sample.txt"
    assert body["data"]["text"] == "hello world"

    async with AsyncSessionLocal() as session:
        count = await session.scalar(select(func.count()).select_from(AnalysisLog))
    assert count == 0


async def test_extract_text_api_rejects_unsupported_file(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/files/extract-text",
        headers=auth_headers,
        files={"file": ("sample.docx", b"hello world", "application/octet-stream")},
        data={"fileName": "sample.docx"},
    )

    body = response.json()
    assert body["code"] == 1003


async def test_export_text_api_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/files/export-text",
        data={"fileName": "cleaned.txt", "text": "hello world"},
    )

    body = response.json()
    assert body["code"] == 2001


async def test_export_text_api_returns_attachment(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/files/export-text",
        headers=auth_headers,
        data={"fileName": "清洗结果.txt", "text": "中文语料内容"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    content_disposition = response.headers["content-disposition"]
    assert "attachment" in content_disposition
    assert "filename*=UTF-8''" in content_disposition
    assert response.content == "\ufeff中文语料内容".encode("utf-8")


async def test_export_text_api_accepts_form_token_and_normalizes_filename(
    client: AsyncClient,
) -> None:
    login_response = await client.post("/api/v1/auth/login", json={"code": "export-user"})
    token = login_response.json()["data"]["token"]

    response = await client.post(
        "/api/v1/files/export-text",
        data={"token": token, "fileName": "../unsafe/name", "text": "cleaned"},
    )

    assert response.status_code == 200
    assert 'filename="name.txt"' in response.headers["content-disposition"]
    assert response.content == b"\xef\xbb\xbfcleaned"
