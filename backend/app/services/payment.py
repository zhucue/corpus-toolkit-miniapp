from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError, ErrorCode
from app.models import Order
from app.schemas.payment import CreateOrderData, OrderStatusData, WxPayParams
from app.services.auth import UserRecord, set_paid_tier

TIER_PRICES = {"monthly": 1990, "yearly": 9900, "credit": 2000}


async def create_order(session: AsyncSession, user: UserRecord, tier: str) -> CreateOrderData:
    amount = TIER_PRICES[tier]
    now = datetime.now(UTC)
    order = Order(
        user_id=user.id,
        tier=tier,
        amount=amount,
        status="pending",
        wx_transaction_id=None,
        paid_at=None,
        created_at=now,
        updated_at=now,
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)
    return CreateOrderData(
        order_id=order.id,
        wx_pay_params=WxPayParams(
            time_stamp=str(int(now.timestamp())),
            nonce_str=f"nonce-{order.id}",
            package=f"prepay_id=mock-{order.id}",
            sign_type="RSA",
            pay_sign="mock-signature",
        ),
    )


async def mark_order(
    session: AsyncSession,
    user: UserRecord,
    order_id: int,
    transaction_id: str,
    status: str,
) -> None:
    result = await session.execute(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    order = result.scalar_one_or_none()
    if order is None:
        raise BusinessError(ErrorCode.INVALID_INPUT, "order not found")
    if order.status == "paid":
        return
    order.status = status
    order.wx_transaction_id = transaction_id
    order.updated_at = datetime.now(UTC)
    if status == "paid":
        paid_at = datetime.now(UTC)
        order.paid_at = paid_at
        order.updated_at = datetime.now(UTC)
        await session.commit()
        if order.tier != "credit":
            duration = timedelta(days=30 if order.tier == "monthly" else 365)
            await set_paid_tier(session, user.openid, order.tier, paid_at + duration)
        return
    await session.commit()


async def get_order_status(
    session: AsyncSession, user: UserRecord, order_id: int
) -> OrderStatusData:
    result = await session.execute(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    order = result.scalar_one_or_none()
    if order is None:
        raise BusinessError(ErrorCode.INVALID_INPUT, "order not found")
    return OrderStatusData(
        status=order.status,
        tier=order.tier if order.status == "paid" else None,
        paid_at=order.paid_at.isoformat() if order.paid_at else None,
    )


async def consume_credit_order(
    session: AsyncSession, user: UserRecord, order_id: int
) -> None:
    result = await session.execute(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == user.id,
            Order.tier == "credit",
            Order.status == "paid",
        )
    )
    order = result.scalar_one_or_none()
    if order is None:
        raise BusinessError(ErrorCode.CREDIT_REQUIRED, "订单无效或已使用")
    order.status = "consumed"
    order.updated_at = datetime.now(UTC)
    await session.commit()
