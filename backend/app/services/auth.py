from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import LoginData, QuotaSummary, UserInfo


@dataclass
class UserRecord:
    id: int
    openid: str
    nickname: str = "微信用户"
    avatar_url: str = ""
    tier: str = "free"
    tier_expiry: datetime | None = None


def _openid_from_code(code: str) -> str:
    if settings.is_testing or settings.wechat_appid == "":
        return f"test_{code}"
    return f"wx_{code}"


def _to_record(user: User) -> UserRecord:
    return UserRecord(
        id=user.id,
        openid=user.openid,
        nickname=user.nickname,
        avatar_url=user.avatar_url,
        tier=user.tier,
        tier_expiry=user.tier_expiry,
    )


async def login_with_code(session: AsyncSession, code: str) -> LoginData:
    openid = _openid_from_code(code)
    existing = await session.execute(select(User).where(User.openid == openid))
    user = existing.scalar_one_or_none()
    is_new = user is None
    if is_new:
        now = datetime.now(UTC)
        user = User(
            openid=openid,
            nickname="微信用户",
            avatar_url="",
            tier="free",
            tier_expiry=None,
            created_at=now,
            updated_at=now,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    token = create_access_token(openid)
    return LoginData(
        token=token,
        expires_in=settings.jwt_expire_seconds,
        is_new_user=is_new,
    )


async def get_user(session: AsyncSession, openid: str) -> UserRecord | None:
    result = await session.execute(select(User).where(User.openid == openid))
    user = result.scalar_one_or_none()
    if user is None:
        return None
    return _to_record(user)


async def get_or_create_user(session: AsyncSession, openid: str) -> UserRecord:
    result = await session.execute(select(User).where(User.openid == openid))
    user = result.scalar_one_or_none()
    if user is None:
        now = datetime.now(UTC)
        user = User(
            openid=openid,
            nickname="微信用户",
            avatar_url="",
            tier="free",
            tier_expiry=None,
            created_at=now,
            updated_at=now,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return _to_record(user)


async def set_paid_tier(
    session: AsyncSession, openid: str, tier: str, tier_expiry: datetime | None
) -> None:
    result = await session.execute(select(User).where(User.openid == openid))
    user = result.scalar_one_or_none()
    if user is None:
        now = datetime.now(UTC)
        user = User(
            openid=openid,
            nickname="微信用户",
            avatar_url="",
            tier=tier,
            tier_expiry=tier_expiry,
            created_at=now,
            updated_at=now,
        )
        session.add(user)
    else:
        user.tier = tier
        user.tier_expiry = tier_expiry
        user.updated_at = datetime.now(UTC)
    await session.commit()


def is_paid_user(user: UserRecord) -> bool:
    if user.tier == "free":
        return False
    if user.tier_expiry is None:
        return True
    tier_expiry = user.tier_expiry
    if tier_expiry.tzinfo is None:
        tier_expiry = tier_expiry.replace(tzinfo=UTC)
    return tier_expiry > datetime.now(UTC)


def to_user_info(user: UserRecord, quota: QuotaSummary) -> UserInfo:
    return UserInfo(
        user_id=user.id,
        openid=user.openid,
        nickname=user.nickname,
        avatar_url=user.avatar_url,
        tier=user.tier,
        tier_expiry=user.tier_expiry.isoformat() if user.tier_expiry else None,
        quota=quota,
    )
