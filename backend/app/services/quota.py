from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError, ErrorCode
from app.models import Quota
from app.schemas.auth import QuotaSummary
from app.services.auth import UserRecord, is_paid_user

FREE_ANALYSIS_LIMIT = 3
FREE_QUERY_LIMIT = 10


@dataclass
class QuotaRecord:
    analysis_used: int = 0
    query_used: int = 0
    share_bonus_used: int = 0


def today_beijing() -> date:
    return (datetime.now(UTC) + timedelta(hours=8)).date()


async def _get_quota(session: AsyncSession, user: UserRecord) -> Quota:
    quota_date = today_beijing()
    result = await session.execute(
        select(Quota).where(Quota.user_id == user.id, Quota.quota_date == quota_date)
    )
    quota = result.scalar_one_or_none()
    if quota is None:
        quota = Quota(
            user_id=user.id,
            quota_date=quota_date,
            analysis_used=0,
            query_used=0,
            share_bonus_used=0,
            updated_at=datetime.now(UTC),
        )
        session.add(quota)
        await session.commit()
        await session.refresh(quota)
    return quota


async def get_quota_summary(session: AsyncSession, user: UserRecord) -> QuotaSummary:
    quota = await _get_quota(session, user)
    if is_paid_user(user):
        return QuotaSummary(
            analysis_used=quota.analysis_used,
            analysis_limit=None,
            query_used=quota.query_used,
            query_limit=None,
        )
    return QuotaSummary(
        analysis_used=quota.analysis_used,
        analysis_limit=FREE_ANALYSIS_LIMIT,
        query_used=quota.query_used,
        query_limit=FREE_QUERY_LIMIT,
    )


async def check_analysis_quota(session: AsyncSession, user: UserRecord) -> None:
    if is_paid_user(user):
        return
    quota = await _get_quota(session, user)
    if quota.analysis_used >= FREE_ANALYSIS_LIMIT:
        raise BusinessError(ErrorCode.QUOTA_EXCEEDED, "今日分析次数已用完")


async def consume_analysis_quota(session: AsyncSession, user: UserRecord) -> None:
    if is_paid_user(user):
        return
    quota = await _get_quota(session, user)
    quota.analysis_used += 1
    quota.updated_at = datetime.now(UTC)
    await session.commit()


async def check_query_quota(session: AsyncSession, user: UserRecord) -> None:
    if is_paid_user(user):
        return
    quota = await _get_quota(session, user)
    if quota.query_used >= FREE_QUERY_LIMIT:
        raise BusinessError(ErrorCode.QUOTA_EXCEEDED, "今日查询次数已用完")


async def consume_query_quota(session: AsyncSession, user: UserRecord) -> None:
    if is_paid_user(user):
        return
    quota = await _get_quota(session, user)
    quota.query_used += 1
    quota.updated_at = datetime.now(UTC)
    await session.commit()
