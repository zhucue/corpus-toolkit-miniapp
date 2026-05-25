from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import BusinessError, ErrorCode
from app.core.security import decode_access_token
from app.services.auth import UserRecord, get_user

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> UserRecord:
    if credentials is None:
        raise BusinessError(ErrorCode.AUTH_FAILED, "missing token")
    openid = decode_access_token(credentials.credentials)
    user = await get_user(db, openid)
    if user is None:
        raise BusinessError(ErrorCode.AUTH_FAILED, "user not found")
    return user
