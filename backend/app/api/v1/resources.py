from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.resource import ProfileListData, ResourceDetailData, ResourceListData
from app.schemas.response import ApiResponse
from app.services import resource_catalog

router = APIRouter(tags=["resources"])


@router.get("/analysis-profiles", response_model=ApiResponse[ProfileListData])
async def analysis_profiles(
    language: str | None = Query(None),
    domain: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[ProfileListData]:
    items = await resource_catalog.list_profiles_from_db(db, language, domain)
    return ApiResponse(data=ProfileListData(items=items, total=len(items)))


@router.get("/resources", response_model=ApiResponse[ResourceListData])
async def resources(
    category: str | None = Query(None),
    language: str | None = Query(None),
    domain: str | None = Query(None),
    status: str = Query("active"),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[ResourceListData]:
    items = await resource_catalog.list_resources_from_db(db, category, language, domain, status)
    return ApiResponse(data=ResourceListData(items=items, total=len(items)))


@router.get("/resources/{resource_id}", response_model=ApiResponse[ResourceDetailData])
async def resource_detail(
    resource_id: str, db: AsyncSession = Depends(get_db)
) -> ApiResponse[ResourceDetailData]:
    return ApiResponse(data=await resource_catalog.get_resource_detail_from_db(db, resource_id))
