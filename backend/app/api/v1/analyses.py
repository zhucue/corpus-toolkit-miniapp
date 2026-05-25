from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import BusinessError, ErrorCode
from app.schemas.analysis import (
    CleanData,
    CleanRequest,
    DirectLLInput,
    LexicalDiversityData,
    LexicalDiversityRequest,
    LogLikelihoodData,
    LogLikelihoodRequest,
    NgramData,
    NgramRequest,
    TextLLInput,
    WordFrequencyData,
    WordFrequencyRequest,
)
from app.schemas.response import ApiResponse
from app.services import analysis
from app.services.analysis_logs import add_analysis_log
from app.services.auth import UserRecord, is_paid_user
from app.services.payment import consume_credit_order
from app.services.quota import check_analysis_quota, consume_analysis_quota

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post("/word-frequency", response_model=ApiResponse[WordFrequencyData])
async def word_frequency(
    body: WordFrequencyRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[WordFrequencyData]:
    await check_analysis_quota(db, user)
    data = analysis.compute_word_frequency(body.text, body.config, body.top_n)
    await consume_analysis_quota(db, user)
    await add_analysis_log(
        db,
        user,
        "word-frequency",
        body.text,
        f"{data.summary.total_tokens} tokens, {len(data.items)} items",
        body.config.model_dump(mode="json", by_alias=True),
        [item.model_dump(mode="json") for item in data.meta.resources],
    )
    return ApiResponse(data=data)


@router.post("/ngram", response_model=ApiResponse[NgramData])
async def ngram(
    body: NgramRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[NgramData]:
    await check_analysis_quota(db, user)
    data = analysis.compute_ngrams(body.text, body.config, body.n, body.top_n, body.sort_by)
    await consume_analysis_quota(db, user)
    return ApiResponse(data=data)


@router.post("/lexical-diversity", response_model=ApiResponse[LexicalDiversityData])
async def lexical_diversity(
    body: LexicalDiversityRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[LexicalDiversityData]:
    await check_analysis_quota(db, user)
    data = analysis.compute_lexical_diversity(
        body.text, body.config, body.metrics, body.compare_text
    )
    await consume_analysis_quota(db, user)
    return ApiResponse(data=data)


@router.post("/log-likelihood", response_model=ApiResponse[LogLikelihoodData])
async def log_likelihood(
    body: LogLikelihoodRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[LogLikelihoodData]:
    if body.mode == "direct":
        direct = body.input
        assert isinstance(direct, DirectLLInput)
        item = analysis.compute_ll_single(
            direct.freq_corpus1,
            direct.size_corpus1,
            direct.freq_corpus2,
            direct.size_corpus2,
        )
        return ApiResponse(data=LogLikelihoodData(items=[item]))
    await check_analysis_quota(db, user)
    text_input = body.input
    assert isinstance(text_input, TextLLInput)
    data = analysis.compute_ll_from_texts(
        text_input.text_corpus1,
        text_input.text_corpus2,
        text_input.config,
        body.top_n,
    )
    await consume_analysis_quota(db, user)
    return ApiResponse(data=data)


@router.post("/clean-preview", response_model=ApiResponse[CleanData])
async def clean_preview(
    body: CleanRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[CleanData]:
    _ = user
    _ = db
    return ApiResponse(data=analysis.clean_text(body.text, body.config, body.rules))


@router.post("/clean", response_model=ApiResponse[CleanData])
async def clean(
    body: CleanRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[CleanData]:
    if is_paid_user(user):
        data = analysis.clean_text(body.text, body.config, body.rules)
        return ApiResponse(data=data)
    if body.order_id is None:
        raise BusinessError(ErrorCode.CREDIT_REQUIRED, "请购买后使用确认清洗")
    await consume_credit_order(db, user, body.order_id)
    data = analysis.clean_text(body.text, body.config, body.rules)
    return ApiResponse(data=data)
