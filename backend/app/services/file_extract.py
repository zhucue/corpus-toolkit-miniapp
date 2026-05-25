from io import BytesIO
from pathlib import Path
from typing import Literal, Protocol, cast

import fitz
import xlrd
from charset_normalizer import from_bytes
from openpyxl import load_workbook

from app.core.exceptions import BusinessError, ErrorCode
from app.schemas.files import FileExtractData, FileExtractWarning

TXT_MAX_BYTES = 2 * 1024 * 1024
PDF_MAX_BYTES = 10 * 1024 * 1024
EXCEL_MAX_BYTES = 5 * 1024 * 1024
MAX_EXTRACTED_CHARS = 50000
MAX_PDF_PAGES = 100
MAX_EXCEL_SHEETS = 20
MAX_EXCEL_ROWS_PER_SHEET = 10000

SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".xlsx", ".xlsm", ".xls"}


class XlsSheet(Protocol):
    name: str
    nrows: int

    def row_values(self, rowx: int) -> list[object]: ...


class XlsBook(Protocol):
    nsheets: int

    def sheet_by_index(self, sheetx: int) -> XlsSheet: ...


def _safe_file_name(file_name: str) -> str:
    name = Path(file_name).name.strip()
    return name or "uploaded-file"


def _file_type(extension: str) -> Literal["txt", "pdf", "excel"]:
    if extension == ".txt":
        return "txt"
    if extension == ".pdf":
        return "pdf"
    if extension in {".xlsx", ".xlsm", ".xls"}:
        return "excel"
    raise BusinessError(ErrorCode.INVALID_INPUT, "不支持的文件类型")


def _max_bytes(file_type: str) -> int:
    if file_type == "txt":
        return TXT_MAX_BYTES
    if file_type == "pdf":
        return PDF_MAX_BYTES
    return EXCEL_MAX_BYTES


def _truncate_if_needed(
    text: str,
    warnings: list[FileExtractWarning],
) -> str:
    if len(text) <= MAX_EXTRACTED_CHARS:
        return text
    warnings.append(
        FileExtractWarning(
            code="TEXT_TRUNCATED",
            message=f"抽取文本超过 {MAX_EXTRACTED_CHARS} 字符，已截断。",
        )
    )
    return text[:MAX_EXTRACTED_CHARS]


def _decode_txt(content: bytes, warnings: list[FileExtractWarning]) -> str:
    encodings = ["utf-8-sig", "utf-8", "gb18030", "gbk"]
    for encoding in encodings:
        try:
            text = content.decode(encoding)
        except UnicodeDecodeError:
            continue
        if encoding not in {"utf-8-sig", "utf-8"}:
            warnings.append(
                FileExtractWarning(
                    code="NON_UTF8_TEXT",
                    message=f"文件使用 {encoding.upper()} 解码。",
                )
            )
        return text

    match = from_bytes(content).best()
    if match is None:
        raise BusinessError(ErrorCode.INVALID_INPUT, "无法识别 TXT 文件编码")
    warnings.append(
        FileExtractWarning(
            code="ENCODING_DETECTED",
            message="已使用自动编码检测解码 TXT 文件。",
        )
    )
    return str(match)


def _extract_pdf(content: bytes, warnings: list[FileExtractWarning]) -> str:
    try:
        document = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise BusinessError(ErrorCode.INVALID_INPUT, "PDF 文件无法打开或已损坏") from exc
    try:
        if document.page_count > MAX_PDF_PAGES:
            warnings.append(
                FileExtractWarning(
                    code="PDF_PAGES_TRUNCATED",
                    message=f"PDF 超过 {MAX_PDF_PAGES} 页，仅抽取前 {MAX_PDF_PAGES} 页。",
                )
            )
        pages: list[str] = []
        for index, page in enumerate(document):
            if index >= MAX_PDF_PAGES:
                break
            page_text = page.get_text("text").strip()
            if page_text:
                pages.append(page_text)
        text = "\n\n".join(pages)
    finally:
        document.close()

    if not text.strip():
        warnings.append(
            FileExtractWarning(
                code="PDF_NO_TEXT",
                message="未抽取到可用文本；该 PDF 可能是扫描版，首期暂不支持 OCR。",
            )
        )
    return text


def _format_cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _extract_xlsx(content: bytes, warnings: list[FileExtractWarning]) -> str:
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise BusinessError(ErrorCode.INVALID_INPUT, "Excel 文件无法打开或已损坏") from exc
    try:
        if len(workbook.worksheets) > MAX_EXCEL_SHEETS:
            warnings.append(
                FileExtractWarning(
                    code="EXCEL_SHEETS_TRUNCATED",
                    message=f"工作表超过 {MAX_EXCEL_SHEETS} 个，仅抽取前 {MAX_EXCEL_SHEETS} 个。",
                )
            )
        sections: list[str] = []
        for sheet_index, worksheet in enumerate(workbook.worksheets):
            if sheet_index >= MAX_EXCEL_SHEETS:
                break
            rows: list[str] = []
            for row_index, row in enumerate(worksheet.iter_rows(values_only=True)):
                if row_index >= MAX_EXCEL_ROWS_PER_SHEET:
                    warnings.append(
                        FileExtractWarning(
                            code="EXCEL_ROWS_TRUNCATED",
                            message=(
                                f"工作表 {worksheet.title} 超过 "
                                f"{MAX_EXCEL_ROWS_PER_SHEET} 行，已截断。"
                            ),
                        )
                    )
                    break
                cells = [_format_cell(value) for value in row]
                non_empty = [cell for cell in cells if cell]
                if non_empty:
                    rows.append("\t".join(non_empty))
            if rows:
                sections.append(f"# Sheet: {worksheet.title}\n" + "\n".join(rows))
    finally:
        workbook.close()

    text = "\n\n".join(sections)
    if not text.strip():
        warnings.append(
            FileExtractWarning(
                code="EXCEL_NO_TEXT",
                message="未抽取到非空单元格。",
            )
        )
    return text


def _extract_xls(content: bytes, warnings: list[FileExtractWarning]) -> str:
    try:
        workbook = cast("XlsBook", xlrd.open_workbook(file_contents=content))
    except Exception as exc:
        raise BusinessError(ErrorCode.INVALID_INPUT, "Excel 文件无法打开或已损坏") from exc

    if workbook.nsheets > MAX_EXCEL_SHEETS:
        warnings.append(
            FileExtractWarning(
                code="EXCEL_SHEETS_TRUNCATED",
                message=f"工作表超过 {MAX_EXCEL_SHEETS} 个，仅抽取前 {MAX_EXCEL_SHEETS} 个。",
            )
        )
    sections: list[str] = []
    for sheet_index in range(min(workbook.nsheets, MAX_EXCEL_SHEETS)):
        worksheet = workbook.sheet_by_index(sheet_index)
        rows: list[str] = []
        for row_index in range(min(worksheet.nrows, MAX_EXCEL_ROWS_PER_SHEET)):
            cells = [_format_cell(value) for value in worksheet.row_values(row_index)]
            non_empty = [cell for cell in cells if cell]
            if non_empty:
                rows.append("\t".join(non_empty))
        if worksheet.nrows > MAX_EXCEL_ROWS_PER_SHEET:
            warnings.append(
                FileExtractWarning(
                    code="EXCEL_ROWS_TRUNCATED",
                    message=(
                        f"工作表 {worksheet.name} 超过 "
                        f"{MAX_EXCEL_ROWS_PER_SHEET} 行，已截断。"
                    ),
                )
            )
        if rows:
            sections.append(f"# Sheet: {worksheet.name}\n" + "\n".join(rows))

    text = "\n\n".join(sections)
    if not text.strip():
        warnings.append(
            FileExtractWarning(
                code="EXCEL_NO_TEXT",
                message="未抽取到非空单元格。",
            )
        )
    return text


def _extract_excel(
    extension: str,
    content: bytes,
    warnings: list[FileExtractWarning],
) -> str:
    if extension == ".xls":
        return _extract_xls(content, warnings)
    return _extract_xlsx(content, warnings)


def extract_text_from_file(file_name: str, content: bytes) -> FileExtractData:
    safe_name = _safe_file_name(file_name)
    extension = Path(safe_name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise BusinessError(ErrorCode.INVALID_INPUT, "不支持的文件类型")

    file_type = _file_type(extension)
    max_bytes = _max_bytes(file_type)
    if len(content) > max_bytes:
        limit_mb = max_bytes // 1024 // 1024
        raise BusinessError(ErrorCode.INVALID_INPUT, f"文件超过 {limit_mb}MB 限制")

    warnings: list[FileExtractWarning] = []
    if file_type == "txt":
        text = _decode_txt(content, warnings)
    elif file_type == "pdf":
        text = _extract_pdf(content, warnings)
    else:
        text = _extract_excel(extension, content, warnings)
    text = _truncate_if_needed(text, warnings)
    return FileExtractData(
        file_name=safe_name,
        file_type=file_type,
        size=len(content),
        text=text,
        char_count=len(text),
        warnings=warnings,
    )
