from typing import Literal

from pydantic import BaseModel, Field


class CreateOrderRequest(BaseModel):
    tier: Literal["monthly", "yearly", "credit"]


class WxPayParams(BaseModel):
    time_stamp: str = Field(serialization_alias="timeStamp")
    nonce_str: str = Field(serialization_alias="nonceStr")
    package: str
    sign_type: str = Field("RSA", serialization_alias="signType")
    pay_sign: str = Field(serialization_alias="paySign")

    model_config = {"populate_by_name": True}


class CreateOrderData(BaseModel):
    order_id: int = Field(serialization_alias="orderId")
    wx_pay_params: WxPayParams = Field(serialization_alias="wxPayParams")

    model_config = {"populate_by_name": True}


class PaymentNotifyRequest(BaseModel):
    order_id: int = Field(alias="orderId")
    transaction_id: str = Field(alias="transactionId")
    status: Literal["paid", "failed"]

    model_config = {"populate_by_name": True}


class OrderStatusData(BaseModel):
    status: str
    tier: str | None = None
    paid_at: str | None = Field(None, serialization_alias="paidAt")

    model_config = {"populate_by_name": True}
