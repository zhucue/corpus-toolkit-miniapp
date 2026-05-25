from httpx import AsyncClient


async def test_sentence_query_filters_by_function(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    response = await client.post(
        "/api/v1/sentence-bank/query",
        headers=auth_headers,
        json={"config": en_config, "function": "hedging", "page": 1, "pageSize": 20},
    )
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["total"] >= 1
    assert "hedging" in body["data"]["items"][0]["functions"]
    assert body["data"]["meta"]["resources"][0]["category"] == "sentence_bank"


async def test_sentence_query_quota_limit(
    client: AsyncClient,
    auth_headers: dict[str, str],
    en_config: dict[str, object],
) -> None:
    for _ in range(10):
        response = await client.post(
            "/api/v1/sentence-bank/query",
            headers=auth_headers,
            json={"config": en_config, "keyword": "study", "page": 1, "pageSize": 20},
        )
        assert response.json()["code"] == 0
    over = await client.post(
        "/api/v1/sentence-bank/query",
        headers=auth_headers,
        json={"config": en_config, "keyword": "study", "page": 1, "pageSize": 20},
    )
    assert over.json()["code"] == 1001


async def test_payment_flow_marks_user_paid(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    created = await client.post(
        "/api/v1/payment/create-order",
        headers=auth_headers,
        json={"tier": "monthly"},
    )
    order_id = created.json()["data"]["orderId"]
    assert created.json()["data"]["wxPayParams"]["package"].startswith("prepay_id=")

    notified = await client.post(
        "/api/v1/payment/notify",
        headers=auth_headers,
        json={"orderId": order_id, "transactionId": "wx-1", "status": "paid"},
    )
    assert notified.json()["code"] == 0

    status = await client.get(
        "/api/v1/payment/order-status",
        headers=auth_headers,
        params={"orderId": order_id},
    )
    assert status.json()["data"]["status"] == "paid"

    me = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert me.json()["data"]["tier"] == "monthly"
