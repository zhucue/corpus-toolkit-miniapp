from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.response import ApiResponse
from app.schemas.sentence import SentenceListData, SentenceQuery
from app.services.auth import UserRecord
from app.services.quota import check_query_quota, consume_query_quota
from app.services.sentence_bank import query_sentences

router = APIRouter(prefix="/sentence-bank", tags=["sentence-bank"])


@router.post("/query", response_model=ApiResponse[SentenceListData])
async def query(
    body: SentenceQuery,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[SentenceListData]:
    await check_query_quota(db, user)
    data = await query_sentences(db, body)
    await consume_query_quota(db, user)
    return ApiResponse(data=data)
