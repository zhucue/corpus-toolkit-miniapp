from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.schemas.payment import (
    CreateOrderData,
    CreateOrderRequest,
    OrderStatusData,
    PaymentNotifyRequest,
)
from app.schemas.response import ApiResponse
from app.services import payment
from app.services.auth import UserRecord

router = APIRouter(prefix="/payment", tags=["payment"])


@router.post("/create-order", response_model=ApiResponse[CreateOrderData])
async def create_order(
    body: CreateOrderRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[CreateOrderData]:
    return ApiResponse(data=await payment.create_order(db, user, body.tier))


@router.post("/notify", response_model=ApiResponse[dict[str, str]])
async def notify(
    body: PaymentNotifyRequest,
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[dict[str, str]]:
    await payment.mark_order(db, user, body.order_id, body.transaction_id, body.status)
    return ApiResponse(data={"status": "ok"})


@router.get("/order-status", response_model=ApiResponse[OrderStatusData])
async def order_status(
    order_id: int = Query(..., alias="orderId"),
    user: UserRecord = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[OrderStatusData]:
    return ApiResponse(data=await payment.get_order_status(db, user, order_id))
