from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AnalysisLog
from app.services.auth import UserRecord


async def add_analysis_log(
    session: AsyncSession,
    user: UserRecord,
    analysis_type: str,
    input_text: str,
    result_summary: str,
    config_snapshot: dict[str, object],
    resources_snapshot: list[dict[str, object]],
) -> None:
    session.add(
        AnalysisLog(
            user_id=user.id,
            analysis_type=analysis_type,
            input_summary=input_text[:50],
            result_summary=result_summary,
            config_snapshot=config_snapshot,
            resources_snapshot=resources_snapshot,
            created_at=datetime.now(UTC),
        )
    )
    await session.commit()
