from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.api.v1 import v1_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal, create_database_schema
from app.core.exceptions import BusinessError, ErrorCode
from app.core.redis import ping_redis
from app.core.seed import initialize_database
from app.schemas.response import ApiResponse


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    await create_database_schema()
    async with AsyncSessionLocal() as session:
        await initialize_database(session)
    if not await ping_redis():
        logger.warning("Redis unavailable, falling back to database-backed quota state")
    yield


app = FastAPI(title="语言学工具箱", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=ApiResponse[dict[str, str]])
async def health() -> ApiResponse[dict[str, str]]:
    return ApiResponse(data={"status": "ok", "version": "0.1.0"})


@app.exception_handler(BusinessError)
async def business_error_handler(_request: Request, exc: BusinessError) -> JSONResponse:
    return JSONResponse(
        status_code=200,
        content=ApiResponse(code=int(exc.code), message=exc.message).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    detail = str(exc.errors()[0]["msg"]) if exc.errors() else "invalid input"
    return JSONResponse(
        status_code=400,
        content=ApiResponse(code=int(ErrorCode.INVALID_INPUT), message=detail).model_dump(),
    )


@app.exception_handler(Exception)
async def generic_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: {}", str(exc))
    return JSONResponse(
        status_code=500,
        content=ApiResponse(
            code=int(ErrorCode.INTERNAL_ERROR), message="internal error"
        ).model_dump(),
    )


app.include_router(v1_router, prefix="/api/v1")
