import logging
import re
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import bearer_scheme, get_current_user
from app.core.database import get_db
from app.core.exceptions import BusinessError, ErrorCode
from app.core.security import decode_access_token
from app.schemas.files import FileExtractData, TextExportRequest
from app.schemas.response import ApiResponse
from app.services.auth import UserRecord, get_user
from app.services.file_extract import PDF_MAX_BYTES, extract_text_from_file

router = APIRouter(prefix="/files", tags=["files"])
logger = logging.getLogger("uvicorn.error")
DEFAULT_EXPORT_FILE_NAME = "cleaned-corpus.txt"


def _normalize_text_file_name(file_name: str) -> str:
    candidate = re.split(r"[\\/]+", file_name.strip())[-1]
    candidate = re.sub(r"[\x00-\x1f\x7f]+", "", candidate).strip()
    if not candidate:
        candidate = DEFAULT_EXPORT_FILE_NAME
    if not candidate.lower().endswith(".txt"):
        candidate = f"{candidate}.txt"
    if len(candidate) > 120:
        candidate = f"{candidate[:116]}.txt"
    return candidate


def _ascii_download_file_name(file_name: str) -> str:
    fallback = re.sub(r"[^A-Za-z0-9._-]+", "_", file_name).strip("._")
    return fallback if fallback else DEFAULT_EXPORT_FILE_NAME


async def get_export_user(
    token: str | None = Form(None),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> UserRecord:
    raw_token = credentials.credentials if credentials is not None else token
    if raw_token is None or raw_token == "":
        raise BusinessError(ErrorCode.AUTH_FAILED, "missing token")
    openid = decode_access_token(raw_token)
    user = await get_user(db, openid)
    if user is None:
        raise BusinessError(ErrorCode.AUTH_FAILED, "user not found")
    return user


@router.post("/extract-text", response_model=ApiResponse[FileExtractData])
async def extract_text(
    file: UploadFile = File(...),
    file_name: str | None = Form(None, alias="fileName"),
    user: UserRecord = Depends(get_current_user),
) -> ApiResponse[FileExtractData]:
    _ = user
    try:
        content = await file.read(PDF_MAX_BYTES + 1)
        source_name = file_name or file.filename or "uploaded-file"
        logger.info(
            "file extract received: name=%s, content_type=%s, bytes=%s",
            source_name,
            file.content_type,
            len(content),
        )
        try:
            data = extract_text_from_file(source_name, content)
        except BusinessError as exc:
            logger.warning(
                "file extract failed: name=%s, code=%s, message=%s, bytes=%s",
                source_name,
                int(exc.code),
                exc.message,
                len(content),
            )
            raise
        logger.info(
            "file extract succeeded: name=%s, type=%s, chars=%s, warnings=%s",
            data.file_name,
            data.file_type,
            data.char_count,
            [warning.code for warning in data.warnings],
        )
        return ApiResponse(data=data)
    finally:
        await file.close()


@router.post("/export-text")
async def export_text(
    text: str = Form(..., min_length=1, max_length=20000),
    file_name: str = Form(
        DEFAULT_EXPORT_FILE_NAME,
        alias="fileName",
        min_length=1,
        max_length=120,
    ),
    user: UserRecord = Depends(get_export_user),
) -> Response:
    _ = user
    payload = TextExportRequest(fileName=file_name, text=text)
    safe_file_name = _normalize_text_file_name(payload.file_name)
    ascii_file_name = _ascii_download_file_name(safe_file_name)
    encoded_file_name = quote(safe_file_name)
    headers = {
        "Content-Disposition": (
            f"attachment; filename=\"{ascii_file_name}\"; "
            f"filename*=UTF-8''{encoded_file_name}"
        )
    }
    return Response(
        content=f"\ufeff{payload.text}".encode(),
        media_type="text/plain; charset=utf-8",
        headers=headers,
    )
