import os
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

os.environ["ENVIRONMENT"] = "testing"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-secret-with-enough-length-for-jwt"

from app.core.database import (  # noqa: E402
    AsyncSessionLocal,
    create_database_schema,
    drop_database_schema,
)
from app.core.seed import initialize_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
async def reset_state() -> AsyncGenerator[None, None]:
    await drop_database_schema()
    await create_database_schema()
    async with AsyncSessionLocal() as session:
        await initialize_database(session)
    yield


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


@pytest.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post("/api/v1/auth/login", json={"code": "user-a"})
    token = response.json()["data"]["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def en_config() -> dict[str, object]:
    return {
        "language": "en",
        "profile": {"id": "profile-en-academic"},
        "resources": {},
        "options": {},
    }


@pytest.fixture
def zh_config() -> dict[str, object]:
    return {
        "language": "zh",
        "profile": {"id": "profile-zh-academic"},
        "resources": {},
        "options": {},
    }
