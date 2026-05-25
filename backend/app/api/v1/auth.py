from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.auth import LoginData, LoginRequest, UserInfo
from app.schemas.response import ApiResponse
from app.services import auth as auth_service
from app.services.auth import UserRecord
from app.services.quota import get_quota_summary

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=ApiResponse[LoginData])
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> ApiResponse[LoginData]:
    return ApiResponse(data=await auth_service.login_with_code(db, body.code))


@router.get("/me", response_model=ApiResponse[UserInfo])
async def me(
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[UserInfo]:
    quota = await get_quota_summary(db, user)
    return ApiResponse(data=auth_service.to_user_info(user, quota))
