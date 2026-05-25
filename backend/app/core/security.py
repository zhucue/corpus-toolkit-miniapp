import time

import jwt

from app.core.config import settings
from app.core.exceptions import BusinessError, ErrorCode


def create_access_token(openid: str) -> str:
    now = int(time.time())
    payload = {
        "sub": openid,
        "iat": now,
        "exp": now + settings.jwt_expire_seconds,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        subject = payload["sub"]
        if not isinstance(subject, str) or not subject:
            raise KeyError("sub")
        return subject
    except jwt.ExpiredSignatureError:
        raise BusinessError(ErrorCode.TOKEN_EXPIRED, "token expired") from None
    except (jwt.InvalidTokenError, KeyError):
        raise BusinessError(ErrorCode.AUTH_FAILED, "invalid token") from None
